// A teacher says something in English. Sarvam dubs it into the student's language, and the teacher sends the sound on.
// It never plays by itself, and it never touches the notebook.
window.voiceNote = (() => {
  const LONGEST = 59_000; // the server takes 60 seconds
  const RATE = 16000;
  const LOOK_EVERY = 12_000;
  const PATIENCE = 30 * 60_000;
  const TICKET = "voice-note"; // in sessionStorage, so a reload does not lose a note that is already paid
  const recordButton = $("record-note");
  const makeButton = $("make-note");
  let recording; // { recorder, stream, timer } while the microphone is open
  let samples; // the last recording, ready to send
  let busy = false;

  const show = (text) => { $("note-status").textContent = text; };

  function close(mine) {
    clearTimeout(mine.timer);
    mine.stream?.getTracks().forEach((track) => track.stop());
    if (recording === mine) recording = undefined;
    recordButton.classList.remove("strong");
  }

  function cancel() {
    if (!recording) return;
    const mine = recording;
    mine.dropped = true;
    close(mine);
    show("The recording was stopped, and it is not kept.");
  }

  async function record() {
    window.pilot?.end();
    cancelRecording();
    stopGuide();
    stopVoice();
    $("demo-tamil").pause();
    $("note-sound").pause();
    const mine = {};
    recording = mine;
    samples = undefined;
    makeButton.hidden = true;
    show(""); // nothing may talk while the microphone is open
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 } });
      mine.stream = stream;
      if (mine.dropped) return close(mine);
      const chunks = [];
      mine.recorder = new MediaRecorder(stream);
      mine.recorder.ondataavailable = ({ data }) => chunks.push(data);
      mine.recorder.onstop = () => {
        close(mine);
        sound.stopped();
        if (!mine.dropped) keep(new Blob(chunks));
      };
      await sound.wake();
      if (mine.dropped) return close(mine);
      sound.listening();
      mine.recorder.start();
      recordButton.classList.add("strong");
      mine.timer = setTimeout(() => mine.recorder.stop(), LONGEST);
    } catch {
      close(mine);
      if (!mine.dropped) show(words("noMic"));
    }
  }

  async function keep(blob) {
    try {
      const heard = await new OfflineAudioContext(1, 1, RATE).decodeAudioData(await blob.arrayBuffer());
      samples = Int16Array.from(heard.getChannelData(0), (value) => Math.max(-1, Math.min(1, value)) * 32767);
      makeButton.hidden = false;
      show(`I have ${Math.round(heard.duration)} seconds. Press “Make the voice note”, or record again.`);
    } catch {
      show(words("heardNothing"));
    }
  }

  async function ask(path, options) {
    const response = await fetch(path, { method: "POST", signal: AbortSignal.timeout(120_000), ...options });
    const answer = await response.json();
    if (!response.ok) throw Object.assign(new Error(answer.error), { status: response.status });
    return answer;
  }

  const problem = (error) => (error.status ? error.message : words(error instanceof TypeError ? "noInternet" : "service"));

  async function make() {
    if (busy || !samples) return;
    busy = true; // each one costs money
    makeButton.setAttribute("aria-disabled", "true");
    $("note").hidden = true;
    show("Sending your recording.");
    const form = new FormData();
    form.append("language", $("note-language").value);
    form.append("sound", new Blob([samples]), "note");
    try {
      const { note } = await ask("/api/voice-note", { body: form });
      sessionStorage.setItem(TICKET, note);
      samples = undefined;
      makeButton.hidden = true;
      await wait(note);
    } catch (error) {
      show(problem(error));
    } finally {
      busy = false;
      makeButton.removeAttribute("aria-disabled");
    }
  }

  async function wait(note) {
    show("Sarvam is dubbing your voice note. It can take some minutes. You can go on using the page.");
    const until = Date.now() + PATIENCE;
    while (Date.now() < until) {
      await new Promise((resolve) => setTimeout(resolve, LOOK_EVERY));
      let found;
      try {
        found = await ask("/api/voice-note/look", { headers: { "Content-Type": "application/json" }, body: JSON.stringify({ note }) });
      } catch (error) {
        if (error.status !== 404) continue; // it is paid, so one bad answer must not lose it
        found = { state: "failed" };
      }
      if (found.state === "working") continue;
      sessionStorage.removeItem(TICKET);
      if (found.state === "done") return ready(found);
      return show("This voice note could not be made. Please try again later.");
    }
    show("It takes longer than it should. Reload this page later to look again.");
  }

  function ready({ sound: mp3, language: code, words: lines }) {
    const bytes = Uint8Array.from(atob(mp3), (letter) => letter.charCodeAt(0));
    URL.revokeObjectURL($("note-sound").src);
    $("note-sound").src = $("save-note").href = URL.createObjectURL(new Blob([bytes], { type: "audio/mpeg" }));
    $("note-words").lang = code;
    $("note-words").replaceChildren(...lines.map((line) => element("li", "", line)));
    $("note").hidden = false;
    show("Your voice note is ready. Listen to it before you send it.");
  }

  recordButton.addEventListener("click", () => (recording?.recorder?.state === "recording" ? recording.recorder.stop() : recording ? cancel() : record()));
  makeButton.addEventListener("click", make);
  $("note-sound").addEventListener("play", () => {
    cancelRecording();
    stopVoice();
    $("demo-tamil").pause();
  });

  const unfinished = sessionStorage.getItem(TICKET);
  if (unfinished) {
    busy = true;
    wait(unfinished).finally(() => { busy = false; });
  }
  return { cancel };
})();
