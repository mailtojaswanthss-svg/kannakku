// A teacher types questions and sends them as a link. The student opens it and works on them here. No login is needed.
// The questions are in the part of the link after "#". A browser never sends that part to a server.

const MOST_IN_A_LINK = 8; // the same as MAX_QUESTIONS in photo.py
// Only the signs of an equation, so a link can't put other words on our page. Short enough for MAX_TEXT in notebook.py
const EQUATION = /^[\dxX+\-*/() ]{1,99}=[\dxX+\-*/() ]{1,99}$/;

let link; // the last one we made

// ---- the student's side

function readLink() {
  const sent = new URLSearchParams(location.hash.slice(1)).get("q") ?? "";
  const questions = sent.split("\n").filter((text) => EQUATION.test(text)).slice(0, MOST_IN_A_LINK);
  if (questions.length === 0 || isBusy()) return;
  stopVoice();
  choices = questions;
  choosing = true;
  reply = [{ text: words("fromTeacher"), language, side: "centre" }];
  showPage();
  // Browsers allow our voice only after a tap, so here a screen reader says it, whatever the setting is.
  setTimeout(() => { if (choosing && state === "ready") $("announcer").replaceChildren(...replyWords(reply)); }, 1000);
}

addEventListener("hashchange", readLink);
readLink();

// ---- the teacher's side

$("make-link").addEventListener("submit", async (event) => {
  event.preventDefault();
  const typed = $("questions").value;
  if (!typed.trim()) return;
  const session = window.pilot?.session;
  if (session) {
    setState("thinking");
    $("link-status").setAttribute("aria-live", "off");
  }
  async function report(message) {
    if (session && session !== pilot.session) return;
    $("link-status").textContent = message;
    if (session && await tell([{ text: message, language, side: "centre" }])) listenAgain();
  }
  let questions;
  $("link").hidden = true;
  $("link-status").textContent = words("wait");
  try {
    const response = await fetch("/api/questions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: typed }),
      signal: AbortSignal.timeout(20_000),
    });
    if (!response.ok) throw new Error(`questions: ${response.status}`);
    questions = (await response.json()).questions.filter((text) => EQUATION.test(text));
  } catch (error) {
    await report(words(error instanceof TypeError ? "noInternet" : "service"));
    return;
  }
  const lines = typed.split("\n").filter((line) => line.trim()).length;
  await report(words(questions.length === 0 ? "linkNone" : questions.length < lines ? "linkSome" : "linkReady"));
  if (session && session !== pilot.session) return;
  if (questions.length === 0) return;
  const query = new URLSearchParams({ q: questions.join("\n") }).toString().replaceAll("*", "%2A"); // or WhatsApp may make it bold
  link = `${location.origin}/#${query}`;
  $("link-questions").replaceChildren(...questions.map((text) => element("li", "", text)));
  $("link").hidden = false;
});

$("send-link").addEventListener("click", async () => {
  const result = await sendOn({ url: link });
  if (result === "copied") $("link-status").textContent = words("linkCopied");
  if (result === "failed") $("link-status").textContent = link; // then it can be copied by hand
});
