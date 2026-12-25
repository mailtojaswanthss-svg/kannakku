// The page: the Talk button, the student's lines, and talking to the server.
// The notebook lives here in the browser. The server gets it with each turn and keeps nothing.

const LONGEST_CLIP = 28_000; // milliseconds. Saaras accepts 30 seconds
const PHOTO_SIZE = 2000; // pixels on the longer side. Enough for a page of a book, and quick to send
const SHORTEST_CLIP = 400; // anything shorter is a slip of the finger, not speech
const TAMIL = "ta-IN";
const ENGLISH = "en-IN";

const $ = (id) => document.getElementById(id);
const smallScreen = matchMedia("(max-width: 60rem)");
// spoken: how each equation is read out, for screen readers. reply: the last thing Kannakku said
let { notebook, spoken, reply, language, voice, look } = readSaved();
let state = "ready"; // ready, starting, listening, thinking or speaking
let recorder;
let choices = []; // the questions in the last photo
let choosing = false; // true until the student starts one of them

// ---------------------------------------------------------------- saving

function emptyNotebook() {
  return { lines: [], pending: null, history: [] };
}

function readSaved() {
  const start = {
    notebook: emptyNotebook(),
    spoken: {},
    reply: [],
    language: navigator.languages.some((name) => name.startsWith("ta")) ? TAMIL : ENGLISH,
    voice: "kannakku",
    look: matchMedia("(prefers-contrast: more)").matches ? "plain" : "3d",
  };
  try {
    return { ...start, ...JSON.parse(localStorage.getItem("kannakku")) };
  } catch {
    return start; // storage is blocked or damaged
  }
}

function save() {
  try {
    localStorage.setItem("kannakku", JSON.stringify({ notebook, spoken, reply, language, voice, look }));
  } catch {
    // Storage is blocked or full. The notebook still works until the page is closed.
  }
}

// ---------------------------------------------------------------- showing

const words = (name) => WORDS[name][language === TAMIL ? 1 : 0];
const ours = (name) => ({ text: words(name), language, side: "centre" }); // one of our own sentences, to say
const nameOf = ({ left, right }) => `${left}=${right}`;
const lineWith = (id) => notebook.lines.find((line) => line.id === Number(id));

function element(tag, className, ...children) {
  const made = document.createElement(tag);
  made.className = className;
  made.append(...children);
  return made;
}

function showPage() {
  document.documentElement.lang = language;
  document.documentElement.dataset.look = look;
  $("contrast").setAttribute("aria-pressed", look === "plain");
  for (const item of document.querySelectorAll("[data-words]")) item.textContent = words(item.dataset.words);
  for (const item of document.querySelectorAll("[data-name]")) item.setAttribute("aria-label", words(item.dataset.name));
  $("help").replaceChildren(...HELP.map((pair) => element("li", "", pair[language === TAMIL ? 1 : 0])));
  setState(state);
  showNotebook();
  showReply(reply);
}

function showNotebook() {
  const isEmpty = notebook.lines.length === 0;
  document.body.dataset.mode = isEmpty ? "story" : "notebook";
  $("story").hidden = !isEmpty;
  $("notebook").hidden = isEmpty;
  $("lines").replaceChildren(...notebook.lines.map(showLine));
  const options = notebook.pending?.options ?? [];
  const buttons = options.length ? ["first", "second", "no"].map((name, index) => choice(name, words(name), options[index]))
    : choosing ? choices.map((text, index) => choice(`question ${index + 1}`, `${words("photoQuestion")} ${index + 1}:`, text))
    : [];
  $("options").hidden = buttons.length === 0;
  $("options").replaceChildren(...buttons);
}

// maths: an equation, or the text in a photo. We show that text as it is, because its fractions may have two meanings.
function choice(say, name, maths) {
  const button = element("button", "", name);
  button.type = "button";
  button.dataset.say = say;
  if (maths) button.append(" ", typeof maths === "string" ? maths : equation(maths));
  return button;
}

function equation({ left, right }) {
  const shown = element("span", "equation", drawMaths(left), " = ", drawMaths(right));
  shown.setAttribute("aria-hidden", "true"); // the reply has just said both meanings in words
  return shown;
}

// Each line is a button: press it to hear that line again.
// It holds the line twice: words for a screen reader, and maths for the eyes.
function showLine({ id, meaning, status }) {
  const said = element("span", "", `${spoken[nameOf(meaning)] ?? nameOf(meaning)} `);
  said.lang = ENGLISH;
  const forEars = element("span", "hidden", `${words("line")} ${id}. `, said, `${words(status)}.`);
  const sides = [drawMaths(meaning.left), drawMaths(meaning.right)];
  const letters = Math.max(...sides.map((side) => side.style.getPropertyValue("--letters")));
  for (const side of sides) side.style.setProperty("--letters", letters); // both sides get the same size
  const forEyes = element("span", "sum",
    element("span", "number", `${words("line")} ${id}`),
    element("span", "left", sides[0]),
    element("span", "equals", "="),
    element("span", "right", sides[1]),
    element("span", "status", words(status)));
  forEyes.setAttribute("aria-hidden", "true");
  const button = element("button", "line", forEars, forEyes);
  button.type = "button";
  button.dataset.say = `read line ${id}`;
  const row = element("li", status, button);
  row.dataset.id = id;
  return row;
}

function showReply(parts) {
  $("stage").hidden = parts.length === 0 && notebook.lines.length === 0;
  $("reply").replaceChildren(...replyWords(parts));
  aimCamera();
}

function replyWords(parts) {
  return parts.flatMap((part) => {
    const span = element("span", part.side, `${part.text} `);
    span.lang = part.language;
    return [span];
  });
}

function setState(next) {
  state = next;
  document.body.dataset.state = state;
  const waiting = state === "thinking" || state === "starting";
  const word = words(state === "listening" ? "stop" : waiting ? "wait" : "talk");
  for (const item of document.querySelectorAll(".talk-text")) item.textContent = word;
}

// ---------------------------------------------------------------- talking back

// Says the parts in order. Returns false if the student stopped it.
async function tell(parts) {
  showReply(parts);
  $("announcer").replaceChildren();
  if (voice === "kannakku") {
    setState("speaking");
    let result = await sound.play(parts, notebook.pending !== null, (index) => follow(parts, index));
    stopFollowing();
    if (result === "done") {
      setState("ready");
      sound.prepare(["noInternet", "service", "noVoice"].map(ours));
      return true;
    }
    if (result === "failed") {
      $("dark").close(); // no live voice, so the words must be seen
      result = await sound.play([ours("noVoice")], false, () => {});
    }
    if (result === "stopped") return false; // whoever stopped it has set the new state
  }
  setState("ready");
  restFloor();
  $("announcer").replaceChildren(...replyWords(parts));
  return true;
}

const tellWords = (name) => tell([ours(name)]);

function stopVoice() {
  if (state !== "speaking") return;
  sound.stop();
  setState("ready");
}

// ---------------------------------------------------------------- one turn

// Returns true if the server understood and Kannakku could finish its reply.
async function send(name, value, filename) {
  const form = new FormData();
  form.append("notebook", JSON.stringify(notebook));
  form.append("choices", JSON.stringify(choices));
  if (filename) form.append(name, value, filename);
  else form.append(name, value);
  const answer = await post("/api/turn", form);
  if (!answer) return false;
  if ($("typed").value === value) $("typed").value = ""; // until now, so nothing typed is lost
  if (["add", "ask", "practice"].includes(answer.action)) choosing = false;
  useNotebook(answer);
  return tell(answer.say);
}

// Returns the server's answer. If something went wrong, it says so and returns nothing.
async function post(path, form) {
  setState("thinking");
  const waiting = setInterval(sound.working, 1500); // a soft tick, so silence never means "is it broken?"
  form.append("language", language);
  let answer;
  try {
    const response = await fetch(path, { method: "POST", body: form, signal: AbortSignal.timeout(60_000) });
    answer = await response.json();
  } catch (error) {
    await tellWords(error instanceof TypeError ? "noInternet" : "service");
    return undefined;
  } finally {
    clearInterval(waiting);
  }
  if (answer.error !== null) {
    // Something went wrong. Online, the server speaks only good replies, so say a sentence that has a recording.
    const recorded = answer.say?.every((part) => RECORDED[part.language][part.text]);
    await (recorded ? tell(answer.say) : tellWords("service"));
    return undefined;
  }
  return answer;
}

function useNotebook(answer) {
  const wasEmpty = notebook.lines.length === 0;
  const before = new Map(notebook.lines.map((line) => [line.id, nameOf(line.meaning)]));
  notebook = answer.notebook;
  reply = answer.say;
  const changed = notebook.lines.find((line) => before.get(line.id) !== nameOf(line.meaning));
  if (changed) rememberWords(changed, answer.say);
  save();
  showNotebook();
  if (wasEmpty || smallScreen.matches) scrollTo({ top: 0, behavior: "instant" }); // the reply is at the top
  if (!changed) return;
  const row = $("lines").querySelector(`[data-id="${changed.id}"]`);
  row.classList.add("new");
  if (!smallScreen.matches) row.scrollIntoView({ block: "nearest" });
}

// The server says a new line as a left part and a right part. Keep those words for the list of lines.
function rememberWords(line, parts) {
  const side = (name) => parts.find((part) => part.side === name)?.text;
  if (side("left") && side("right")) {
    spoken[nameOf(line.meaning)] ??= `${side("left")} equals ${side("right")}`;
  }
}

const isBusy = () => state === "starting" || state === "listening" || state === "thinking";

async function sendText(text) {
  if (isBusy() || !text.trim()) return false;
  setState("starting");
  sound.stop();
  await sound.wake();
  return send("text", text);
}

// ---------------------------------------------------------------- the microphone

async function pressTalk() {
  if (state === "listening") {
    recorder.stop();
    return;
  }
  if (isBusy()) return;
  setState("starting");
  sound.stop();
  await sound.wake();
  let microphone;
  try {
    microphone = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true, autoGainControl: true },
    });
  } catch {
    await tellWords("noMic");
    return;
  }
  navigator.vibrate?.(40);
  await sound.listening(); // finish the tone first, so it is not in the recording
  record(microphone);
}

function record(microphone) {
  const chunks = [];
  const started = Date.now();
  recorder = new MediaRecorder(microphone);
  const limit = setTimeout(() => recorder.stop(), LONGEST_CLIP);
  recorder.ondataavailable = ({ data }) => chunks.push(data);
  recorder.onstop = () => {
    clearTimeout(limit);
    sound.stopMeasuring();
    for (const track of microphone.getTracks()) track.stop(); // an open microphone turns many earphones to mono
    navigator.vibrate?.([30, 60, 30]);
    sound.stopped();
    if (Date.now() - started < SHORTEST_CLIP) tellWords("heardNothing");
    else send("audio", new Blob(chunks, { type: recorder.mimeType }), "line");
  };
  recorder.start();
  sound.measure(microphone);
  field.show([]); // clear the floor, so the student's own voice moves it
  setState("listening");
}

// ---------------------------------------------------------------- a photo of a textbook, and sending the lines

$("take-photo").addEventListener("click", () => {
  if (isBusy()) return;
  stopVoice();
  sound.wake(); // browsers allow sound only right after a tap
  $("photo").click();
});

$("photo").addEventListener("change", async () => {
  const [file] = $("photo").files;
  $("photo").value = ""; // so the same photo can be chosen again
  if (!file || isBusy()) return;
  const form = new FormData();
  try {
    form.append("photo", await smaller(file), "page.jpg");
  } catch {
    tellWords("badPhoto"); // not a picture, or a kind this browser can't open
    return;
  }
  const answer = await post("/api/photo", form);
  if (!answer) return;
  choices = answer.questions;
  choosing = choices.length > 0;
  reply = answer.say;
  showNotebook();
  scrollTo({ top: 0, behavior: "instant" }); // the reply is at the top
  $("talk").focus({ preventScroll: true });
  tell(answer.say);
});

// A phone photo can be 10 MB. This also turns it the right way up, and leaves out the place where it was taken.
async function smaller(file) {
  const picture = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scale = Math.min(1, PHOTO_SIZE / Math.max(picture.width, picture.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(picture.width * scale);
  canvas.height = Math.round(picture.height * scale);
  canvas.getContext("2d").drawImage(picture, 0, 0, canvas.width, canvas.height);
  return new Promise((done, failed) => {
    canvas.toBlob((blob) => (blob ? done(blob) : failed(new Error("no picture"))), "image/jpeg", 0.85);
  });
}

// The lines as a sighted teacher would write them. Only what the student said: no marks, and nothing added.
$("share").addEventListener("click", async () => {
  if (isBusy()) return;
  stopVoice();
  const text = notebook.lines.map(({ id, meaning }) => `${id}.  ${meaning.left} = ${meaning.right}`).join("\n");
  try {
    if (navigator.share) {
      await navigator.share({ text }); // WhatsApp, mail and so on
      return;
    }
  } catch (error) {
    if (error.name === "AbortError") return; // the student closed it
  }
  try {
    await navigator.clipboard.writeText(text);
    tellWords("copied");
  } catch {
    tellWords("service");
  }
});

// ---------------------------------------------------------------- buttons and keys

$("talk").addEventListener("click", pressTalk);

document.addEventListener("click", ({ target }) => {
  const button = target.closest("[data-say]");
  if (!button) return;
  if ($("options").contains(button)) $("talk").focus({ preventScroll: true }); // these buttons are about to go away
  sendText(button.dataset.say);
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") stopVoice();
  const isTyping = document.activeElement === $("typed") && $("typed").value !== ""; // then the browser undoes the letters
  if (event.key === "z" && (event.ctrlKey || event.metaKey) && !isTyping && notebook.lines.length) {
    event.preventDefault();
    sendText("undo");
  }
  if (event.key === " " && document.activeElement === document.body) {
    event.preventDefault(); // do not scroll
    if (!event.repeat) pressTalk();
  }
});

$("typing").addEventListener("submit", (event) => {
  event.preventDefault();
  sendText($("typed").value);
});

document.addEventListener("change", ({ target }) => {
  if (target.type !== "radio") return;
  stopVoice();
  if (target.name === "language") language = target.value;
  if (target.name === "voice") voice = target.value;
  save();
  showPage();
});

$("contrast").addEventListener("click", () => {
  look = look === "plain" ? "3d" : "plain";
  save();
  showPage();
});

$("new").addEventListener("click", () => {
  if (isBusy() || !confirm(words("sureNew"))) return;
  stopVoice();
  notebook = emptyNotebook();
  spoken = {};
  reply = [];
  save();
  showPage();
  restFloor();
  scrollTo({ top: 0, behavior: "instant" });
  $("talk").focus({ preventScroll: true });
});

for (const [name, value] of Object.entries({ language, voice })) {
  document.querySelector(`[name="${name}"][value="${value}"]`).checked = true;
}
showPage();
startStage();
