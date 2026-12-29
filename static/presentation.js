// Presentation only. The notebook and sound modules still own all learning behavior.
// Keep the former floor API so speech/camera cleanup does not depend on a renderer.
const field = Object.freeze({
  show() {}, say() {}, look() {}, listen() {}, splash() {},
});
let spokenLine;

function aimCamera() {}
function raise() {}
function restFloor() {}

function putOut() {
  for (const item of document.querySelectorAll(".now, .lit, .playing")) item.classList.remove("now", "lit", "playing");
}

// Audio parts and reply spans stay position-aligned, including centre/equals.
function follow(parts, index) {
  const part = parts[index];
  if (!part) return;
  const next = parts[index + 1]?.side;
  const named = part.text.match(/(?:line|லைன்|लाइन|లైన్|ലൈൻ|ಲೈನ್|লাইন|ओळ|લાઇન|ਲਾਈਨ|ଲାଇନ) (\d+)/i)?.[1];
  const inEquation = part.side !== "centre" || (next === "right" && !named);
  putOut();
  $("reply").children[index]?.classList.add("now", ...(inEquation ? ["lit"] : []));
  const graph = part.graph && $("reply").children[index]?.querySelector(".graph");
  if (graph) { // a line moves over the graph together with the tone
    const { pause, length } = sound.sweepTime();
    graph.style.setProperty("--pause", `${pause}s`);
    graph.style.setProperty("--sweep", `${length}s`);
    graph.classList.add("playing");
  }
  if (part.side === "left" && index === 0 && parts[3]) { // a wrong line starts with its equation, and its number comes after it
    spokenLine = lineWith(parts[3].text.match(/\d+/)?.[0]) || undefined;
  }
  const line = part.side === "centre" && !notebook.pending && lineWith(named);
  if (next === "left" || (next === "right" && named)) spokenLine = line || undefined;
  else if (line?.status === "check" && !line.depends_on) spokenLine = line;
  if (inEquation && spokenLine) {
    const place = part.side === "centre" ? "equals" : part.side;
    $("lines").querySelector(`[data-id="${spokenLine.id}"] .${place}`)?.classList.add("now");
  }
}

function stopFollowing() {
  putOut();
  $("ears").dataset.now = "";
  spokenLine = undefined;
}

function startStage() {
  // No animation loop, canvas, GPU allocation or network dependency is needed.
}
