// The page: the Talk button, the student's lines, and talking to the server.
// The notebook lives here in the browser. The server gets it with each turn and keeps nothing.

const LONGEST_CLIP = 28_000; // milliseconds. Saaras accepts 30 seconds
const PHOTO_SIZE = 2000; // pixels on the longer side. Enough for a page of a book, and quick to send
const SHORTEST_CLIP = 400; // anything shorter is a slip of the finger, not speech
// Hands-free
const LINE_ENDS = 3000; // this much quiet ends a line. In our test clips, people paused up to 2.5 seconds inside a line
const SPEECH = 0.05; // louder than this is somebody talking. sound.level() goes from 0 to 1
const ABOVE_ROOM = 3; // and this many times louder than the room, because a ceiling fan is not talking
const QUIET = 0.15; // softer than this part of the loudest moment is quiet
const CHECK_EVERY = 50; // milliseconds
const FRESH = 7000; // while nobody talks, record from the start again. Or a student who thinks first would run out of time
const ROUNDS = 4; // after this many times, it stops listening
const MISSES = 3; // after this many turns that we can't understand, it stops. It may be hearing a TV
const MOST_REMEMBERED = 50; // questions, and slips in one question. The same as in progress.py
const POINTS_TO_A_LINE = ["add", "edit", "check", "undo", "no", "repeat", "read_line", "read_all"]; // the replies that can say "check line 2". After any other reply, such as "I can't give the answer", "Why?" would be about something else
const MOST_WORK = 20; // finished questions in one day. The same as in homework.py
const TAMIL = "ta-IN";
const ENGLISH = "en-IN";
const webName = (name) => name.replace("od-", "or-"); // Sarvam and browsers have different names for Odia
const LANGUAGES = [TAMIL, ENGLISH, ...Object.keys(MORE_WORDS)];

const $ = (id) => document.getElementById(id);
const smallScreen = matchMedia("(max-width: 60rem)");
// spoken: how each equation is read out, for screen readers. reply: the last thing Kannakku said
// progress: the kinds of slip in each question, oldest first
// action: what the last reply was about, as the server names it
// homework: the lines of each question they finished today, for the teacher
let { notebook, spoken, reply, action, language, voice, look, handsFree, slow, progress, homework } = readSaved();
let state = "ready"; // ready, starting, listening, thinking or speaking
let recorder;
let micRequest = null;
let pendingPost = null; // only its owner may apply a response or finish a turn
let limit; // the timer that ends a recording before it is too long
let choices = []; // the questions in the last photo, or from a teacher
const heardTips = new Set(); // tips that Kannakku has said in this visit. The same tip after every line is tiring
const tipName = ({ hint, text }) => (hint === true ? text : hint); // the story after the answer is one tip, whichever story it is
let stopsByItself = false; // this line ends when the student goes quiet, also without hands-free
let introduced = false; // it has told a new student what to say, before the first tone
// Ephemeral semantic dialogue only. Never persist, send raw past speech or store audio.
let recentTurns = [];
let topic = null; // what Kannakku explained last, so "say it another way" works. Never saved
let choosing = false; // true until the student starts one of them
let slippedNow = false; // the last turn had a slip in it
let going = false; // hands-free is running: after this reply, the microphone opens by itself
let spoke = false; // hands-free: somebody has talked in this recording
let misses = 0; // hands-free: turns in a row that we could not understand
let room = 1; // hands-free: how loud the room is while nobody talks
let watching; // hands-free: the timer that checks how loud it is
let awake; // hands-free: keeps the phone from going to sleep between two touches

// ---------------------------------------------------------------- saving

function emptyNotebook() {
  return { lines: [], pending: null, history: [] };
}

function readSaved() {
  const start = {
    notebook: emptyNotebook(),
    spoken: {},
    reply: [],
    action: "",
    // the first Indian language that we have, even when the phone is set to English first
    language: navigator.languages.map((name) => `${name.slice(0, 2).replace("or", "od")}-IN`).find((name) => name !== ENGLISH && LANGUAGES.includes(name)) ?? ENGLISH,
    voice: "kannakku",
    look: matchMedia("(prefers-contrast: more)").matches ? "plain" : "3d",
    handsFree: false,
    slow: false,
    progress: [],
    homework: { day: "", work: [] },
  };
  try {
    return { ...start, ...JSON.parse(localStorage.getItem("kannakku")) };
  } catch {
    return start; // storage is blocked or damaged
  }
}

function save() {
  try {
    localStorage.setItem("kannakku", JSON.stringify({ notebook, spoken, reply, action, language, voice, look, handsFree, slow, progress, homework }));
  } catch {
    // Storage is blocked or full. The notebook still works until the page is closed.
  }
}

// ---------------------------------------------------------------- showing

const words = (name) => MORE_WORDS[language]?.[name] ?? WORDS[name][language === TAMIL ? 1 : 0];
const ours = (name) => ({ text: words(name), language, side: "centre" }); // one of our own sentences, to say
const nameOf = ({ left, right, sign = "=" }) => `${left}${sign}${right}`;
const lineWith = (id) => notebook.lines.find((line) => line.id === Number(id));

function element(tag, className, ...children) {
  const made = document.createElement(tag);
  made.className = className;
  made.append(...children);
  return made;
}

function showPage() {
  document.documentElement.lang = webName(language);
  document.documentElement.dataset.look = look;
  $("contrast").setAttribute("aria-pressed", look === "plain");
  for (const item of document.querySelectorAll("[data-words]")) {
    const text = words(item.dataset.words);
    if (item.textContent !== text) item.textContent = text;
  }
  for (const item of document.querySelectorAll("[data-name]")) {
    const label = words(item.dataset.name);
    const visible = item.querySelector("[data-words]")?.textContent.replace(/\u200b/g, "").trim();
    const name = visible && !label.includes(visible) ? visible + ". " + label : label;
    if (item.getAttribute("aria-label") !== name) item.setAttribute("aria-label", name);
  }
  for (const button of document.querySelectorAll("button[data-words]:not([data-name])")) {
    const name = button.textContent.trim();
    if (button.getAttribute("aria-label") !== name) button.setAttribute("aria-label", name);
  }
  $("hands-free").setAttribute("aria-pressed", handsFree);
  $("hands-free").classList.toggle("strong", handsFree);
  $("hands-free").hidden = voice !== "kannakku"; // we can't know when a screen reader has finished talking
  $("no-hands-free").hidden = voice === "kannakku";
  $("ask-questions").hidden = language !== ENGLISH;
  $("teacher-guide").hidden = language !== ENGLISH;
  $("voice-note").hidden = language !== ENGLISH;
  $("help-desk").hidden = language !== ENGLISH || !$("help-desk").dataset.ready;
  document.querySelector("[name=slow]").checked = slow;
  $("help").replaceChildren(...(MORE_WORDS[language]?.help ?? HELP.map((pair) => pair[language === TAMIL ? 1 : 0])).map((text) => element("li", "", text)));
  window.pilot?.translate();
  setState(state);
  showNotebook();
  showReply(reply);
}

const wordProblem = element("p", "word-problem"); // it stays above the lines, because the reply changes
$("lines").before(wordProblem);

const isWaiting = () => notebook.lines.length === 0 && Boolean(notebook.story || notebook.example); // a word problem or a lesson, and no line yet

// Opens every folded part around a control, so a link or a voice command never points at something that is hidden.
function openFolds(control) {
  const inside = control.matches("summary") ? control.parentElement.parentElement : control;
  for (let fold = inside.closest("details"); fold; fold = fold.parentElement.closest("details")) fold.open = true;
}

// One place shows at a time: "home", "notebook", "teachers" or "tools". landing.css hides the others.
function showPlace(place) {
  if (document.body.dataset.place === place) return;
  // Never leave a call, a recording or a player going on a page that is out of sight.
  window.helpDesk?.end();
  window.voiceNote?.cancel();
  for (const player of document.querySelectorAll("audio")) player.pause();
  document.body.dataset.place = place;
  delete document.body.dataset.reply;
  scrollTo({ top: 0, behavior: "instant" });
}

// The reply is at the top of the notebook.
const goToReply = () => scrollTo({ top: 0, behavior: "instant" });

function showNotebook() {
  const isEmpty = notebook.lines.length === 0 && !isWaiting();
  if (isWaiting()) field.show([]); // the floor shows "2x + 5" on the first page, and that could be the answer
  document.body.dataset.mode = isEmpty ? "story" : "notebook";
  if (isEmpty && $("notebook").contains(document.activeElement)) $("talk").focus({ preventScroll: true }); // that button is about to go away
  $("example").hidden = $("example-note").hidden = $("dark-demo").hidden = !isEmpty; // the example would write in the student's own notebook
  $("open-notebook").classList.toggle("strong", !isEmpty); // one main button: the example for a new person, their own notebook for the others
  $("notebook").hidden = isEmpty;
  $("lines").replaceChildren(...notebook.lines.map(showLine));
  wordProblem.textContent = notebook.story ?? "";
  wordProblem.lang = /[\u0B80-\u0BFF]/.test(notebook.story ?? "") ? TAMIL : ENGLISH;
  wordProblem.hidden = !notebook.story;
  $("typed").placeholder = notebook.story ? "" : "2x + 5 = 15"; // an example must not be the answer to the story
  const options = notebook.pending?.options ?? [];
  const isSure = notebook.pending && !options.length && (notebook.pending.confirm || notebook.pending.replace_id === null); // "start a new question?"
  const slipped = !notebook.pending && notebook.lines.at(-1)?.status === "check" && POINTS_TO_A_LINE.includes(action); // "Why?" is right there when they need it
  const buttons = notebook.explain ? [choice("no", words("no"))]
    : notebook.example ? ["next", "no"].map((name) => choice(name, words(name)))
    : isSure ? ["yes", "no"].map((name) => choice(name, words(name)))
    : options.length ? ["first", "second", "no"].map((name, index) => choice(name, words(name), options[index]))
    : choosing ? choices.map((text, index) => choice(`question ${index + 1}`, `${words("photoQuestion")} ${index + 1}:`, text))
    : slipped ? [choice("why", words("why"))]
    : [];
  $("options").hidden = buttons.length === 0;
  $("options").replaceChildren(...buttons);
}

// maths: an equation, or the text in a photo. We show that text as it is, because its fractions may have two meanings.
function choice(say, name, maths) {
  const button = element("button", "", name);
  button.type = "button";
  button.dataset.say = say;
  if (maths && typeof maths !== "string") {
    button.setAttribute("aria-label", name + ". " + (spoken[nameOf(maths)] ?? `${sayMaths(maths.left)} equals ${sayMaths(maths.right)}`));
  }
  if (maths) button.append(" ", typeof maths === "string" ? maths : equation(maths));
  if (!button.hasAttribute("aria-label")) button.setAttribute("aria-label", button.textContent.trim());
  return button;
}

function equation({ left, right, sign }) {
  const shown = element("span", "equation", drawMaths(left), ` ${drawSign(sign)} `, drawMaths(right));
  shown.setAttribute("aria-hidden", "true"); // the reply has just said both meanings in words
  return shown;
}

// Each line is a button: press it to hear that line again.
// It holds the line twice: words for a screen reader, and maths for the eyes.
function showLine({ id, meaning, status, depends_on }) {
  if (depends_on) status = "unverified";
  const result = depends_on ? `${words("check")} ${words("line")} ${depends_on}` : words(status === "ok" && !/[a-z]/.test(nameOf(meaning)) ? "equal" : status);
  const said = element("span", "", `${spoken[nameOf(meaning)] ?? nameOf(meaning)} `);
  said.lang = ENGLISH;
  const forEars = element("span", "hidden", `${words("line")} ${id}. `, said, `${result}.`);
  const sides = [drawMaths(meaning.left), drawMaths(meaning.right)];
  const letters = Math.max(...sides.map((side) => side.style.getPropertyValue("--letters")));
  for (const side of sides) side.style.setProperty("--letters", letters); // both sides get the same size
  const forEyes = element("span", "sum",
    element("span", "number", `${words("line")} ${id}`),
    element("span", "left", sides[0]),
    element("span", meaning.sign ? "equals other" : "equals", drawSign(meaning.sign)),
    element("span", "right", sides[1]),
    element("span", "status", result));
  forEyes.setAttribute("aria-hidden", "true");
  const button = element("button", "line", forEars, forEyes);
  button.type = "button";
  button.dataset.say = `read line ${id}`;
  const row = element("li", status, button);
  row.dataset.id = id;
  return row;
}

function showReply(parts) {
  $("reply").classList.toggle("many-graphs", parts.filter((part) => part.graph).length > 1);
  $("stage").hidden = parts.length === 0 && notebook.lines.length === 0;
  $("reply").replaceChildren(...replyWords(parts));
  // It goes away with the next reply, not when they leave the box. Or a button would move while they press it.
  const typing = $("typing").contains(document.activeElement);
  $("reply-here").replaceChildren(...(typing ? replyWords(parts.map(({ graph, ...part }) => part)) : [])); // the picture stays in the real reply
  aimCamera();
}

function replyWords(parts) {
  return parts.flatMap((part) => {
    const span = element("span", part.side, part.text);
    if (part.graph) span.append(drawGraph(part.graph));
    span.lang = webName(part.language);
    return [span, " "];
  });
}

// The same picture that they hear, for a student who sees a little. The words around it say what is important.
function drawGraph({ curves, zero }) {
  const make = (name, values) => {
    const made = document.createElementNS("http://www.w3.org/2000/svg", name);
    for (const [key, value] of Object.entries(values)) made.setAttribute(key, value);
    return made;
  };
  const picture = make("svg", { class: "graph", viewBox: "0 0 200 120", "aria-hidden": "true" });
  picture.append(make("path", { class: "axes", d: `M0 60H200M${200 * zero} 0V120` }));
  for (const points of curves) {
    picture.append(make("polyline", { points: points.map((height, at) => `${(200 * at / (points.length - 1)).toFixed(1)},${(60 - 56 * height).toFixed(1)}`).join(" ") }));
  }
  picture.append(make("path", { class: "playhead", d: "M0 0V120" }));
  return picture;
}

function setState(next) {
  state = next;
  if (state !== "ready") { // never two sounds at once, and our microphone must not hear them
    $("demo-tamil").pause();
    window.helpDesk?.end();
    window.voiceNote?.cancel();
    $("note-sound").pause();
  }
  document.body.dataset.state = state;
  const waiting = state === "thinking" || state === "starting";
  const word = words(state === "listening" ? "stop" : waiting ? "wait" : "talk");
  for (const item of document.querySelectorAll(".talk-text")) item.textContent = word;
}

// ---------------------------------------------------------------- talking back

// Says the parts in order. Returns false if the student stopped it.
async function tell(parts) {
  showReply(parts);
  // Outside the notebook the words still show, on a card at the top.
  if (document.body.dataset.place === "home" || window.pilot?.active) document.body.dataset.reply = "here";
  $("announcer").replaceChildren();
  if (voice === "kannakku") {
    setState("speaking");
    let result = await sound.play(parts, notebook.pending !== null || !!notebook.explain, (index) => follow(parts, index));
    stopFollowing();
    if (result === "done") {
      setState("ready");
      sound.prepare(["noInternet", "service", "noVoice", "stopped"].map(ours));
      return true;
    }
    if (result === "failed") {
      $("dark").close(); // no live voice, so the words must be seen
      result = await sound.play([ours("noVoice")], false, () => {});
    }
    if (result === "stopped") return false; // whoever stopped it has set the new state
    endHandsFree(); // without our voice, the student can't know that the microphone is open
  }
  const graphs = parts.filter((part) => part.graph); // a screen reader can say the words, but not play the graph
  if (graphs.length && voice !== "kannakku") {
    setState("speaking");
    if (await sound.play(graphs, false, () => {}) === "stopped") return false;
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
  form.append("progress", JSON.stringify(progress.map(({ slips }) => slips)));
  form.append("topic", JSON.stringify(topic));
  form.append("homework", JSON.stringify(todaysWork()));
  form.append("recent", JSON.stringify(recentTurns));
  const controls = filename && window.pilot?.active ? pilot.attach(form) : [];
  if (filename) form.append(name, value, filename);
  else form.append(name, value);
  const answer = await post("/api/turn", form);
  if (!answer) return false;
  if (answer.action === "navigate") {
    setState("ready");
    return pilot.act(answer.intent, controls);
  }
  if (controls.length && !pilot.active) return false;
  if ($("typed").value === value) $("typed").value = ""; // until now, so nothing typed is lost
  if (["add", "ask", "practice"].includes(answer.action)) choosing = false;
  if (["slower", "faster"].includes(answer.action)) document.querySelector("[name=slow]").checked = slow = answer.action === "slower";
  answer.say = answer.say.filter((part) => !part.hint || !heardTips.has(tipName(part)));
  useNotebook(answer);
  misses = answer.action === "unclear" ? misses + 1 : 0;
  const isLost = going && misses >= MISSES;
  if (isLost || answer.action === "stop") endHandsFree();
  const parts = window.pilot?.active ? pilot.mathReply(answer) : answer.say;
  const finished = await tell(isLost ? [...parts, ours("stopped")] : parts);
  if (finished) for (const part of answer.say) if (part.hint) heardTips.add(tipName(part)); // if they stopped it, they may not have heard it
  return finished;
}

// Invalidate before aborting. A response already being decoded can still arrive.
function cancelPost() {
  const pending = pendingPost;
  if (!pending) return;
  pendingPost = null;
  pending.abort();
  if (state === "thinking") setState("ready");
}

// Returns the server's answer. If something went wrong, it says so and returns nothing.
async function post(path, form) {
  setState("thinking");
  const session = window.pilot?.session;
  const request = new AbortController();
  pendingPost = request;
  const timeout = setTimeout(() => request.abort(), 60_000);
  const waiting = setInterval(() => {
    if (pendingPost === request) sound.working();
  }, 1500); // a soft tick, so silence never means "is it broken?"
  form.append("language", language);
  let answer;
  let problem;
  try {
    const response = await fetch(path, { method: "POST", body: form, signal: request.signal });
    answer = await response.json();
  } catch (error) {
    problem = [ours(error instanceof TypeError ? "noInternet" : "service")];
  } finally {
    clearInterval(waiting);
    clearTimeout(timeout);
  }
  if (pendingPost !== request) return undefined;
  pendingPost = null;
  if (session && session !== pilot.session) return undefined;
  if (!problem && answer.error !== null) {
    // Online, the server speaks only good replies, so say a sentence that has a recording.
    const recorded = answer.say?.every(sound.recorded);
    problem = recorded ? answer.say : [ours("service")];
  }
  if (!problem) return answer;
  // After a problem, never listen again by itself. Say so, because the student can't see that the microphone is closed.
  if (going) problem = [...problem, ours("stopped")];
  endHandsFree();
  await tell(problem);
  return undefined;
}

function useNotebook(answer) {
  const wasEmpty = notebook.lines.length === 0;
  const before = new Map(notebook.lines.map((line) => [line.id, nameOf(line.meaning)]));
  notebook = answer.notebook;
  topic = answer.topic ?? null;
  if (["new", "practice", "undo"].includes(answer.action) || notebook.lines.length <= 1 && ["add", "edit"].includes(answer.action)) {
    recentTurns = [];
  }
  action = answer.action;
  recentTurns = [...recentTurns, {action: answer.action, lesson: topic}].slice(-4);
  reply = answer.say;
  const allChanged = notebook.lines.filter((line) => before.get(line.id) !== nameOf(line.meaning)); // more than one when they said all their steps
  const [changed] = allChanged;
  rememberWords(allChanged, answer.say);
  rememberSlip(answer);
  rememberWork(answer);
  save();
  showPlace("notebook");
  showNotebook();
  // A typing student keeps their place; the reply is also announced. Voice turns
  // can still return to the reply, as before, without moving keyboard focus.
  const typing = $("typing").contains(document.activeElement);
  if (!typing && (wasEmpty || !notebook.lines.length || smallScreen.matches)) goToReply();
  else if (!typing) $("reply-title").scrollIntoView({ block: "nearest", behavior: "instant" });
  if (!changed) return;
  const row = $("lines").querySelector(`[data-id="${changed.id}"]`);
  row.classList.add("new");
  if (!typing && !smallScreen.matches) row.scrollIntoView({ block: "nearest" });
}

// The server says a new line as a left part and a right part. Keep those words for the list of lines.
function rememberWords(lines, parts) {
  const side = (name) => parts.filter((part) => part.side === name).map((part) => part.text);
  const [left, right] = [side("left"), side("right")];
  lines.forEach((line, i) => {
    if (left[i] && right[i]) spoken[nameOf(line.meaning)] ??= `${left[i]} ${SAID_SIGN[line.meaning.sign] ?? "equals"} ${right[i]}`;
  });
}

// For "my progress". A line that is taken back at once was often only misheard, so it does not count.
function rememberSlip({ action, slip }) {
  if (notebook.lines.length > 1 || slip) { // a sum without x can be wrong on line 1
    const question = nameOf(notebook.lines[0].meaning);
    if (progress.at(-1)?.question !== question) {
      const earlier = action === "edit" ? progress.slice(0, -1) : progress; // line 1 was wrong, so the slips after it do not count
      progress = [...earlier, { question, slips: [] }].slice(-MOST_REMEMBERED);
    }
  }
  const last = progress.at(-1);
  if (slip) last.slips = [...last.slips, slip].slice(-MOST_REMEMBERED);
  else if (slippedNow && (action === "no" || action === "undo")) last.slips.pop();
  slippedNow = Boolean(slip) || (slippedNow && action === "repeat"); // "repeat", then "no", is still at once
}

const todaysWork = () => (homework.day === new Date().toDateString() ? homework.work : []);

// A finished question goes on the homework page. Mending it there changes it, and does not add it twice.
function rememberWork({ finished }) {
  if (!finished || window.pilot?.demo) return;
  const question = ([first]) => nameOf(first.meaning);
  const lines = notebook.lines.map(({ heard, meaning }) => ({ heard, meaning }));
  const others = todaysWork().filter((one) => question(one) !== question(lines));
  homework = { day: new Date().toDateString(), work: [...others, lines].slice(-MOST_WORK) };
}

const isBusy = () => state === "starting" || state === "listening" || state === "thinking";

// listenAfter: when hands-free is on, open the microphone after the reply. Not for somebody who is typing
async function sendText(text, listenAfter = false) {
  if (isBusy() || !text.trim()) return false;
  if (listenAfter || window.pilot?.active) startHandsFree();
  else endHandsFree();
  setState("starting");
  sound.stop();
  await sound.wake();
  const finished = await send("text", text);
  if (finished && !window.pilot?.demo) listenAgain();
  return finished;
}

// ---------------------------------------------------------------- the microphone

function pressTalk(event) {
  if (!window.pilot?.active) showPlace("notebook");
  if (state === "thinking" && pendingPost) cancelPost();
  if (micRequest && state === "speaking") {
    const resume = window.pilot?.active;
    stopVoice();
    micRequest.stream?.getTracks().forEach(track => track.stop());
    micRequest = null;
    if (resume) return openMicrophone();
  }
  if (state === "listening") {
    endLine();
    return;
  }
  if (isBusy()) return;
  stopsByItself = event?.pointerType === "mouse"; // not with a phone or keys: there, a screen reader may talk, and it would count as the student
  startHandsFree();
  openMicrophone(isNew() ? introduce : undefined);
}

// A tone and then silence says nothing to a new student. So the first time, say what to do. In English only for now (words.js).
function isNew() {
  return !introduced && language === ENGLISH && voice === "kannakku" && !window.pilot?.active &&
    !notebook.lines.length && !notebook.pending && !choices.length && !progress.length;
}

function introduce() {
  introduced = true; // now, so a second press goes straight to the microphone
  return tell([{ text: FIRST_TALK, language: ENGLISH, side: "centre" }]);
}

async function openMicrophone(intro) {
  const request = {};
  micRequest = request;
  const isHandsFree = going;
  setState("starting");
  sound.stop();
  try {
    await sound.wake();
  } catch {
    if (request !== micRequest) return;
    micRequest = null;
    endHandsFree();
    setState("ready");
    showReply([ours("noVoice")]);
    $("announcer").textContent = words("noVoice");
    return;
  }
  if (request !== micRequest) return;
  let microphone;
  try {
    microphone = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true, autoGainControl: true },
    });
  } catch {
    if (request !== micRequest) return;
    micRequest = null;
    endHandsFree();
    await tellWords("noMic");
    return;
  }
  if (request !== micRequest) {
    microphone.getTracks().forEach(track => track.stop());
    return;
  }
  if (intro) {
    // Permission came from a real gesture. Disable every track until playback ends.
    for (const track of microphone.getTracks()) track.enabled = false;
    request.stream = microphone;
    const done = await intro();
    if (!done || request !== micRequest || (isHandsFree && !going)) {
      microphone.getTracks().forEach(track => track.stop());
      if (request === micRequest) micRequest = null;
      return;
    }
    setState("starting");
    for (const track of microphone.getTracks()) track.enabled = true;
  }
  navigator.vibrate?.(40);
  await sound.listening(); // finish the tone first, so it is not in the recording
  if (request !== micRequest) {
    microphone.getTracks().forEach(track => track.stop());
    return;
  }
  micRequest = null;
  const canMeasure = sound.measure(microphone);
  if (isHandsFree && !going) { // Escape was pressed while it was opening
    closeMicrophone(microphone);
    setState("ready");
    return;
  }
  if (isHandsFree && !canMeasure) {
    closeMicrophone(microphone);
    endHandsFree();
    handsFree = false;
    save();
    showPage();
    tellWords("cantHandsFree");
    return;
  }
  field.show([]); // clear the floor, so the student's own voice moves it
  setState("listening");
  record(microphone);
}

function record(microphone, round = 1) {
  const chunks = [];
  const started = Date.now();
  function failed() {
    if (recorder?.stream === microphone) dropRecording();
    closeMicrophone(microphone);
    endHandsFree();
    tellWords("noMic");
  }
  try {
    recorder = new MediaRecorder(microphone);
  } catch {
    failed();
    return;
  }
  recorder.onerror = failed;
  recorder.ondataavailable = ({ data }) => chunks.push(data);
  recorder.onstop = async () => {
    const isTooShort = Date.now() - started < SHORTEST_CLIP;
    closeMicrophone(microphone);
    const finished = isTooShort || !chunks.some(chunk => chunk.size) ? await tellWords("heardNothing")
      : await send("audio", new Blob(chunks, { type: recorder.mimeType }), "line");
    if (finished) listenAgain();
  };
  try { recorder.start(); } catch { failed(); return; }
  limit = setTimeout(endLine, LONGEST_CLIP);
  if (going || stopsByItself) waitForQuiet(microphone, round);
}

function dropRecording() {
  recorder.onerror = null;
  recorder.onstop = null;
  if (recorder.state !== "inactive") recorder.stop();
  clearTimeout(limit);
  clearInterval(watching);
}

// In hands-free, silence is never sent, because every clip costs money. Then this ends hands-free.
function endLine() {
  if (going && !spoke) {
    stopHandsFree();
    tellWords("stopped");
  } else if (recorder.state !== "inactive") {
    recorder.stop();
  }
}

function closeMicrophone(microphone) {
  clearTimeout(limit);
  clearInterval(watching);
  sound.stopMeasuring();
  for (const track of microphone.getTracks()) track.stop(); // an open microphone turns many earphones to mono
  navigator.vibrate?.([30, 60, 30]);
  sound.recordingStopped();
}

// ---------------------------------------------------------------- hands-free
// After each reply there is a tone, and the microphone opens by itself. The student talks, stops, and Kannakku answers.
// The microphone is never open while Kannakku talks.

// Only a press starts it, even when the setting is on.
function startHandsFree() {
  endHandsFree(true);
  if ((!handsFree && !window.pilot?.active) || voice !== "kannakku") return;
  going = true;
  misses = 0;
  room = 1;
  awake = navigator.wakeLock?.request("screen").catch(() => undefined);
}

function endHandsFree(restarting = false) {
  if (!restarting) window.pilot?.end();
  going = false;
  awake?.then((lock) => lock?.release());
  awake = undefined;
}

function listenAgain() {
  if (going && state === "ready" && !document.hidden && !micRequest) openMicrophone();
}

// Ends it at once. A recording that is still open is thrown away.
function stopHandsFree() {
  if (!going) return;
  cancelRecording();
}

function cancelRecording() {
  window.helpDesk?.end();
  window.voiceNote?.cancel();
  cancelPost();
  if (micRequest) {
    stopVoice();
    micRequest.stream?.getTracks().forEach(track => track.stop());
    micRequest = null;
    setState("ready");
  }
  endHandsFree();
  if (state !== "listening") return;
  dropRecording();
  closeMicrophone(recorder.stream);
  setState("ready");
  restFloor();
}

// Ends the line when the student has talked, and then been quiet for a while.
// Without hands-free, only that: people did not know that they had to press again.
function waitForQuiet(microphone, round) {
  if (!going) room = 1;
  const started = performance.now();
  let inARow = 0;
  let loudest = 0;
  let lastHeard = 0;
  spoke = false;
  watching = setInterval(() => {
    const now = performance.now();
    const level = sound.level();
    room = Math.min(level, room * 1.02 + 0.0005); // falls at once and rises slowly, so a voice does not count as the room
    const limit = Math.max(SPEECH, room * ABOVE_ROOM);
    inARow = level > limit ? inARow + 1 : 0;
    if (inARow === 3) spoke = true; // a click is shorter than this
    if (spoke) {
      loudest = Math.max(loudest, level);
      if (level > Math.max(limit, loudest * QUIET)) lastHeard = now;
      else if (now - lastHeard > LINE_ENDS) endLine();
    } else if (going && now - started > FRESH && !inARow) {
      if (round === ROUNDS) {
        endLine();
      } else {
        dropRecording();
        record(microphone, round + 1);
      }
    }
  }, CHECK_EVERY);
}

$("hands-free").addEventListener("click", async () => {
  if (isBusy()) return;
  handsFree = !handsFree;
  save();
  showPage();
  setState("starting");
  sound.stop();
  await sound.wake();
  startHandsFree();
  if (await tell([ours(handsFree ? "handsFreeOn" : "handsFreeOff")])) listenAgain();
});

// The microphone is open between two lines. If nobody is talking, every other button and field must still work.
for (const event of ["focusin", "click"]) {
  document.addEventListener(event, ({ target }) => {
    const isOther = target.closest("button, a, input, textarea, label, summary") && !target.closest("#talk, #dark-talk");
    if (state === "listening" && !spoke && isOther && !target.closest("#voice-nav, #begin")) stopHandsFree();
  }, true); // before the button does its own work
}

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) return;
  cancelRecording();
  stopGuide();
  stopVoice();
});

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
  if (answer) usePhoto(answer);
});

async function usePhoto(answer) {
  choices = answer.questions;
  choosing = choices.length > 0;
  reply = answer.say;
  action = "";
  showNotebook();
  goToReply();
  $("talk").focus({ preventScroll: true });
  startHandsFree();
  if (await tell(window.pilot?.active ? pilot.mathReply(answer) : answer.say)) listenAgain();
}

// A phone photo can be 10 MB. This also turns it the right way up, and leaves out the place where it was taken.
async function smaller(source) {
  const picture = await createImageBitmap(source, { imageOrientation: "from-image" });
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
// First the questions that they finished today, and then the open one.
$("share").addEventListener("click", async () => {
  if (isBusy()) return;
  stopVoice();
  const work = todaysWork();
  const isOpen = notebook.lines.length && !work.some((lines) => lines.map(({ meaning }) => nameOf(meaning)).join() === notebook.lines.map(({ meaning }) => nameOf(meaning)).join());
  const pages = [...work, ...(isOpen ? [notebook.lines] : [])].map((lines) => lines.map(({ meaning }, i) => `${i + 1}.  ${writeMaths(meaning)}`).join("\n"));
  const text = pages.length > 1 ? pages.map((page, i) => `Question ${i + 1}\n${page}`).join("\n\n") : pages.join();
  const result = await sendOn({ text });
  if (result === "copied") tellWords("copied");
  if (result === "failed") tellWords("service");
});

// Opens WhatsApp, mail and so on. If the browser can't do that, it copies. Returns what happened.
async function sendOn({ text, url }) {
  try {
    if (navigator.share) {
      await navigator.share(url ? { url } : { text });
      return "shared";
    }
  } catch (error) {
    if (error.name === "AbortError") return "closed";
  }
  try {
    await navigator.clipboard.writeText(url ?? text);
    return "copied";
  } catch {
    return "failed";
  }
}

// ---------------------------------------------------------------- buttons and keys

$("talk").addEventListener("click", pressTalk);

document.addEventListener("click", ({ target }) => {
  const button = target.closest("[data-say]");
  if (!button || isBusy()) return;
  if ($("options").contains(button)) $("talk").focus({ preventScroll: true }); // these buttons are about to go away
  sendText(button.dataset.say, true);
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    $("demo-tamil").pause();
    cancelRecording();
    stopGuide();
    stopVoice();
  }
  const isTyping = document.activeElement.matches("#typed, #questions, #wanted") && document.activeElement.value; // then the browser undoes the letters
  if (event.key === "z" && (event.ctrlKey || event.metaKey) && !isTyping && notebook.lines.length) {
    event.preventDefault();
    sendText("undo");
  }
  if (event.key === " " && !event.ctrlKey && !event.altKey && !event.metaKey && document.activeElement === document.body) {
    event.preventDefault(); // do not scroll
    if (!event.repeat) pressTalk();
  }
});

$("demo-tamil").addEventListener("play", () => {
  cancelRecording();
  stopGuide();
  stopVoice();
});

// The same recording from the home page. The button turns into "Stop" while it plays.
$("hear-tamil").addEventListener("click", () => {
  if (!$("demo-tamil").paused) return $("demo-tamil").pause();
  $("demo-tamil").play().catch((error) => error.name !== "AbortError" && tellWords("service"));
});
for (const change of ["play", "pause", "ended"]) {
  $("demo-tamil").addEventListener(change, () => {
    const button = $("hear-tamil");
    button.dataset.words = $("demo-tamil").paused ? "hearTamil" : "stop";
    button.textContent = words(button.dataset.words);
    button.setAttribute("aria-label", button.textContent);
  });
}

$("typing").addEventListener("submit", (event) => {
  event.preventDefault();
  sendText($("typed").value);
});

document.addEventListener("change", ({ target }) => {
  if (!["language", "voice", "slow"].includes(target.name)) return;
  cancelRecording();
  stopGuide();
  stopVoice();
  if (target.name === "language") language = target.value;
  if (target.name === "voice") voice = target.value;
  if (target.name === "slow") slow = target.checked;
  save();
  showPage();
  if (target === $("language")) $("announcer").textContent = window.pilot.selection();
});

$("contrast").addEventListener("click", () => {
  look = look === "plain" ? "3d" : "plain";
  save();
  showPage();
});

$("language").value = language;
document.querySelector(`[name="voice"][value="${voice}"]`).checked = true;
showPage();
startStage();
