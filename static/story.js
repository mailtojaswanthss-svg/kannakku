// The first screen, for people who are new: the example, one line to hear, and lights off.

const EXAMPLE = ["2x+5=15", "2x=20"]; // the second line is wrong on purpose, to show what "check" means

async function playExample() {
  const session = window.pilot?.session;
  if (session) pilot.demo = true;
  try {
    for (const line of EXAMPLE) {
      if (!(await sendText(line))) return; // the student stopped it, or something went wrong
    }
  } finally {
    if (session && session === pilot.session) pilot.demo = false;
  }
  if (session && session !== pilot.session) return;
  if (session) {
    if (await tellWords("handsFreeOn")) listenAgain();
  } else await tellWords("exampleDone");
}

$("example").addEventListener("click", () => {
  if (isBusy()) return;
  $("talk").focus({ preventScroll: true }); // this button is about to go away
  playExample();
});

$("play-line").addEventListener("click", async () => {
  if (isBusy()) return;
  setState("starting");
  sound.stop();
  await sound.wake();
  setState("speaking");
  const parts = [["left", "3 x plus 1"], ["centre", "equals"], ["right", "2 x plus 6."]] // the line in the "ears" scene
    .map(([side, text]) => ({ side, text, language: ENGLISH }));
  const result = await sound.play(parts, false, (index) => field.say(parts[index].side));
  field.say();
  if (result === "stopped") return;
  setState("ready");
  if (result === "failed") await tellWords("service");
  listenAgain();
});

// ---------------------------------------------------------------- lights off

const GETTING_DARK = 1200; // milliseconds. The same as in style.css

$("dark-talk").addEventListener("click", pressTalk);
$("lights-on").addEventListener("click", () => {
  stopVoice();
  stopHandsFree();
  $("dark").close();
});

$("lights-off").addEventListener("click", () => {
  if (isBusy()) return;
  stopVoice();
  sound.wake(); // browsers allow sound only right after a tap
  $("dark").showModal();
  const session = window.pilot?.session;
  if (session) {
    tell([{text: words("darkName"), language, side: "centre"}]).then(done => {
      if (done && session === pilot.session && $("dark").open) playExample();
    });
  } else {
    setTimeout(() => {
      if ($("dark").open) playExample();
    }, GETTING_DARK);
  }
});

$("dark").addEventListener("close", () => {
  if (!window.pilot?.active) $("talk").focus({ preventScroll: true });
  field.splash();
});
