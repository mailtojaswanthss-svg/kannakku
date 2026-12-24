"use strict";
const get = id => document.getElementById(id);
const mic = get("mic"), state = get("state"), error = get("error");
const output = get("output"), language = get("language"), field = get("text");
let book = {lines: [], pending: null, history: []};
let busy = false, recorder, timer, audio, playing, controller;

function controls() {
  const locked = busy || !!recorder;
  for (const id of ["send", "language", "output", "read", "undo"]) get(id).disabled = locked;
  for (const button of get("lines").querySelectorAll("button")) button.disabled = locked;
  if (book.pending) {
    get("read").disabled = true;
    for (const button of get("lines").querySelectorAll("button")) button.disabled = true;
  }
  get("undo").textContent = book.pending ? "Cancel question" : "Undo";
  field.readOnly = locked;
  mic.disabled = busy;
  mic.classList.toggle("active", !!recorder);
  mic.querySelector("span").textContent = recorder ? "Stop and send" : "Start talking";
}

function display(parts) {
  const nodes = parts.map(part => {
    const span = document.createElement("span");
    span.lang = part.language;
    span.textContent = part.text + " ";
    return span;
  });
  get("reply").replaceChildren(...nodes);
}

function render() {
  get("empty").hidden = !!book.lines.length;
  const labels = {start: "Question", ok: "Matches", check: "Check this line", unverified: "Unverified"};
  const lines = get("lines");
  const focused = lines.contains(document.activeElement);
  lines.replaceChildren();
  for (const line of book.lines) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    const status = document.createElement("span");
    item.className = line.status;
    button.textContent = line.meaning.left + " = " + line.meaning.right;
    button.setAttribute("aria-label", "Read line " + line.id + ", " + button.textContent);
    button.onclick = () => turn("read line " + line.id);
    status.textContent = labels[line.status];
    item.append(button, status);
    lines.append(item);
  }
  if (focused) mic.focus();
  get("title").textContent = book.pending ? "Answer the question" : "Say an equation";
  get("guide").textContent = book.pending
    ? (book.pending.options.length ? "Choose first or second, or say no to cancel." : "Say the replacement line or cancel with no.")
    : "Speak one line at a time. Listen to the read-back and say “no” to remove it.";
}

function unlock() {
  if (output.value !== "voice" || !window.AudioContext) return;
  try {
    audio ??= new AudioContext();
    if (audio.state === "suspended") audio.resume().catch(() => {});
  } catch { audio = null; }
}

function stopSpeech() {
  controller?.abort();
  playing?.stop();
}

async function speak(parts) {
  if (!audio || audio.state !== "running") throw Error("Audio unavailable. Use screen reader mode.");
  get("stop").hidden = false;
  state.textContent = "Preparing speech…";
  if (document.activeElement === document.body) get("stop").focus();
  controller = new AbortController();
  // Limit in-flight requests for long notebooks. Preserve the order of every reply.
  for (let i = 0; i < parts.length; i += 5) {
    const batch = parts.slice(i, i + 5);
    const clips = await Promise.all(batch.map(async part => {
      const response = await fetch("/api/speak", {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({text:part.text, language:part.language}),
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(75000)])
      });
      if (!response.ok) throw Error((await response.json()).error || "Speech unavailable.");
      return audio.decodeAudioData(await response.arrayBuffer());
    }));
    for (const [j, clip] of clips.entries()) {
      if (controller.signal.aborted) return;
      state.textContent = "Speaking…";
      playing = audio.createBufferSource();
      playing.buffer = clip;
      if (audio.createStereoPanner) {
        const pan = audio.createStereoPanner();
        pan.pan.value = {left:-.45, right:.45, centre:0}[batch[j].side] || 0;
        playing.connect(pan).connect(audio.destination);
      } else playing.connect(audio.destination);
      await new Promise(resolve => {
        playing.onended = resolve;
        playing.start();
      });
      playing = null;
    }
    if (controller.signal.aborted) return;
  }
}

async function turn(value, typed = false) {
  if (busy || recorder) return;
  unlock();
  busy = true;
  controls();
  error.lang = "en";
  error.textContent = "";
  state.textContent = "Processing…";
  const data = new FormData();
  data.set("language", language.value);
  data.set("notebook", JSON.stringify(book));
  if (typeof value === "string") data.set("text", value);
  else data.set("audio", value, "clip");
  let received = false;
  try {
    const response = await fetch("/api/turn", {method:"POST", body:data, signal:AbortSignal.timeout(150000)});
    const result = await response.json();
    if (!response.ok) {
      error.lang = result.say?.[0]?.language || "en";
      error.textContent = result.error || "Please try again.";
      return;
    }
    received = true;
    book = result.notebook;
    if (typed) field.value = "";
    render();
    controls();
    state.textContent = "";
    display(result.say);
    if (output.value === "voice") await speak(result.say);
  } catch (e) {
    if (e.name !== "AbortError") {
      error.textContent = received
        ? "Reply available as text. " + (e.constructor === Error ? e.message : "Could not play speech. Check your connection.")
        : "Could not reach the notebook. Check your connection and try again.";
    }
  } finally {
    controller?.abort();
    controller = null;
    get("stop").hidden = true;
    busy = false;
    controls();
    state.textContent = "";
    if (document.activeElement === document.body) mic.focus();
  }
}

function release(stream) {
  stream?.getTracks().forEach(track => track.stop());
  clearTimeout(timer);
  recorder = null;
  busy = false;
  controls();
  state.textContent = "";
}

function finish() {
  if (recorder?.state === "recording") {
    clearTimeout(timer);
    recorder.stop();
    navigator.vibrate?.(60);
  }
}

async function toggle() {
  if (recorder) return finish();
  if (busy) return;
  error.lang = "en";
  error.textContent = "";
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    error.textContent = "Microphone unavailable. Use HTTPS and a supported browser, or type a line.";
    return;
  }
  unlock();
  busy = true;
  controls();
  state.textContent = "Waiting for microphone permission…";
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio:{noiseSuppression:true}});
    const chunks = [];
    const current = new MediaRecorder(stream);
    recorder = current;
    current.ondataavailable = event => chunks.push(event.data);
    current.onerror = () => {
      current.onstop = null;
      release(stream);
      error.textContent = "Recording failed. Please try again or type a line.";
    };
    current.onstop = () => {
      release(stream);
      const clip = new Blob(chunks, {type:current.mimeType});
      if (!clip.size) error.textContent = "No speech captured. Try again.";
      else if (clip.size > 4900000) error.textContent = "Please record a shorter line.";
      else turn(clip);
    };
    current.start();
    timer = setTimeout(finish, 28000);
    busy = false;
    controls();
    mic.focus();
    state.textContent = "Listening. Press again to stop.";
    navigator.vibrate?.(30);
  } catch (e) {
    release(stream);
    error.textContent = e.name === "NotAllowedError"
      ? "Microphone permission denied. Allow it in browser settings or type a line."
      : "No working microphone. Check your device or type a line.";
  }
}

function mode() {
  get("reply").setAttribute("aria-live", output.value === "reader" ? "polite" : "off");
  get("reply").setAttribute("aria-atomic", "true");
}
output.onchange = mode;
mode();
mic.onclick = toggle;
get("stop").onclick = stopSpeech;
get("read").onclick = () => turn("read all");
get("undo").onclick = () => turn("undo");
get("entry").onsubmit = event => {
  event.preventDefault();
  if (field.value.trim()) turn(field.value.trim(), true);
  else error.textContent = "Enter an equation or command.";
};
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && controller) stopSpeech();
  if (event.code !== "Space" || event.target !== document.body || event.altKey || event.ctrlKey || event.metaKey) return;
  event.preventDefault();
  if (!event.repeat) toggle();
});
window.addEventListener("pagehide", () => {
  stopSpeech();
  if (recorder) {
    recorder.onstop = null;
    release(recorder.stream);
  }
});
