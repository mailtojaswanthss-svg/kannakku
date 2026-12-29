// Tells the 3D floor (field.js) what to show. In the story it follows the page.
// In the notebook it follows Kannakku's voice. This is only for the eyes.

const QUESTION = { left: "2x+5", right: "15" };
const SCENES = { // the equations for each part of the story
  hero: [QUESTION],
  lines: [QUESTION, { left: "2x", right: "10" }],
  ears: [{ left: "3x+1", right: "2x+6" }], // the same length on both sides, so "=" is in the middle of the screen
  check: [QUESTION, { left: "2x", right: "20", tone: "check" }],
  start: [{ left: "x", right: "?" }], // your turn
};

let scene = "hero"; // the part of the story in the middle of the screen
let spokenLine; // the line Kannakku is reading out now
let ring = 0; // how wide the light around Talk is, from 0 to 1

const edges = (item) => item.getBoundingClientRect();
const between = (top, bottom) => ({ y: 1 - (top + bottom) / innerHeight, high: bottom - top });

// Points the camera, and gives the equation the free space between the words. So it never covers them.
function aimCamera() {
  if (notebook.lines.length || isWaiting()) {
    const box = edges($("stage"));
    const space = [box.top, edges($("reply")).top];
    field.look("notebook", smallScreen.matches ? { x: 0, fill: 0.86, ...between(space[0] + scrollY, space[1] + scrollY) } : {
      x: ((box.left + box.width / 2) / innerWidth) * 2 - 1, // beside the lines. There, the stage does not scroll
      fill: (box.width / innerWidth) * 0.86,
      ...between(...space),
    });
  } else if (scene === "hero") {
    const below = $("reply").childElementCount ? $("reply") : $("hero").querySelector(".starts"); // the reply is a panel above the buttons
    field.look(scene, between(edges($("hero").querySelector("p")).bottom + scrollY, edges(below).top + scrollY));
  } else if (scene === "start") { // above the panel, when the page is at its end
    field.look(scene, between(0, Math.max(0, innerHeight - $("desk").offsetHeight + $("more").offsetTop)));
  } else if (smallScreen.matches) { // the words stop at the top of the screen
    const last = document.querySelector(`[data-scene="${scene}"] .text`).lastElementChild;
    field.look(scene, { x: 0, ...between(last.offsetTop + last.offsetHeight, edges($("talk")).top) });
  } else if (scene === "ears") { // the big words are above the equation, the small ones below
    const [title, text] = document.querySelector('[data-scene="ears"] .text').children;
    field.look(scene, between(title.offsetTop + title.offsetHeight, text.offsetTop));
  } else {
    field.look(scene);
  }
}

// Raises one line of the notebook. It turns green or red only when Kannakku has said how it did.
function raise(line, showStatus) {
  const tone = { ok: "good", check: "check" }[showStatus && !line.depends_on && line.status];
  field.show([{ ...line.meaning, tone }]);
}

// When nobody is speaking: the story's equation, or the last line of the notebook.
function restFloor() {
  if (notebook.lines.length) raise(notebook.lines.at(-1), true);
  else field.show(isWaiting() ? [] : SCENES[scene]);
}

// Lights up what Kannakku is saying now: the words, the line, and that side of the equation.
function follow(parts, index) {
  const { side, text } = parts[index];
  const next = parts[index + 1]?.side;
  const named = text.match(/(?:line|லைன்|लाइन|లైన్|ലൈൻ|ಲೈನ್|লাইন|ओळ|લાઇન|ਲਾਈਨ|ଲାଇନ) (\d+)/i)?.[1];
  const inEquation = side !== "centre" || (next === "right" && !named);
  putOut();
  $("reply").children[index]?.classList.add("now", ...(inEquation ? ["lit"] : []));
  if (side === "left" && index === 0 && parts[3]) { // a wrong line starts with its equation, and its number comes after it
    spokenLine = lineWith(parts[3].text.match(/\d+/)?.[0]) || undefined;
    if (spokenLine) raise(spokenLine, false);
  }

  const line = side === "centre" && !notebook.pending && lineWith(named);
  if (next === "left" || (next === "right" && named)) { // "Line 3." comes just before its equation. In an example, the name of the step does
    spokenLine = line || undefined;
    if (line) raise(line, false);
    else if (parts[index + 3]?.maths) field.show([{ left: parts[index + 1].maths, right: parts[index + 3].maths, sign: Object.keys(SAID_SIGN).find((sign) => SAID_SIGN[sign] === parts[index + 2].text) }]);
  } else if (line) { // "Check line 3." or "Matches line 1."
    if (line.status === "check" && !line.depends_on) spokenLine = line;
    if (spokenLine) raise(spokenLine, true);
  }
  field.say(inEquation ? side : undefined);
  if (inEquation && spokenLine) {
    const place = side === "centre" ? "equals" : side;
    $("lines").querySelector(`[data-id="${spokenLine.id}"] .${place}`)?.classList.add("now");
  }
}

function putOut() {
  for (const item of document.querySelectorAll(".now")) item.classList.remove("now", "lit");
}

function stopFollowing() {
  putOut();
  field.say();
  if (!spokenLine && !notebook.example) restFloor(); // an example stays up until the student goes on
  spokenLine = undefined;
}

function startStage() {
  // The floor moves with the student's voice, with Kannakku's voice, and with a slow beat while it thinks.
  field.listen((now) => {
    const heard = state === "listening" || state === "speaking" ? sound.level() : 0;
    const beat = state === "thinking" && now % 1100 < 90 ? 0.8 : 0;
    ring = state === "listening" ? Math.max(heard, ring - 0.02) : 0; // grows at once but shrinks slowly, so it never flashes
    $("talk").style.setProperty("--level", ring.toFixed(2));
    return { level: Math.max(heard, beat), from: sound.side(), busy: state !== "ready" };
  });

  const parts = [...document.querySelectorAll("[data-scene]")];
  $("dots").replaceChildren(...parts.map(() => element("span", "")));
  const middle = new IntersectionObserver((entries) => {
    for (const { isIntersecting, target } of entries) {
      if (!isIntersecting) continue;
      target.classList.add("seen");
      scene = target.dataset.scene;
      parts.forEach((part, index) => $("dots").children[index].classList.toggle("here", part === target));
      if (notebook.lines.length || isWaiting()) continue;
      aimCamera();
      if (state === "ready") restFloor();
    }
  }, { rootMargin: "-49% 0px -49% 0px" }); // a thin line across the middle of the screen
  for (const part of parts) middle.observe(part);

  addEventListener("resize", aimCamera);
  // The words move a little later than the window, and again when their font arrives.
  const moved = new ResizeObserver(aimCamera);
  for (const item of document.querySelectorAll("#hero, #hero > *, .text, .text > *, #stage, #reply, #more")) moved.observe(item);
  restFloor();
}
