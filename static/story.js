// The first screen, for people who are new: the example, one line to hear, and lights off.

const EXAMPLE = ["2x+5=15", "2x=20"]; // the second line is wrong on purpose, to show what "check" means
const EXAMPLE_SAID = ["2 x plus 5 equals 15.", "2 x equals 20."]; // the same two, as the student says them
const AND_THEN = ["Why?", "Edit line 2. 2 x equals 10.", "x plus 1 by 2 equals 3."]; // the last one has two meanings

// The student in the example has a voice of its own. Returns false if somebody stopped it.
async function studentSays(text) {
  setState("speaking");
  await sound.wake().catch(() => {}); // it can be the first sound of the visit. If it can't play, the words are there
  if (state !== "speaking") return false;
  showReply([{ text: `“${text}”`, language: ENGLISH, side: "centre" }]);
  return (await sound.play([{ text, language: "student", side: "centre" }], false, () => {})) !== "stopped";
}

async function playExample() {
  const session = window.pilot?.session;
  const isLong = voice === "kannakku"; // a screen reader would talk over so many replies
  if (session) pilot.demo = true;
  try {
    for (const [index, line] of EXAMPLE.entries()) { // first the student and then the reply, or nobody knows who is talking
      if (isLong && !(await studentSays(EXAMPLE_SAID[index]))) return;
      if (!(await sendText(line))) return; // the student stopped it, or something went wrong
    }
    for (const line of isLong ? AND_THEN : []) {
      if (!(await studentSays(line)) || !(await sendText(line))) return;
    }
  } finally {
    if (session && session === pilot.session) pilot.demo = false;
  }
  if (session && session !== pilot.session) return;
  if (session) listenAgain();
  else if (!isLong) await tellWords("exampleDone"); // the long one ends with a question, "did you mean...?"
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
  showReply(parts); // the same words remain available without headphones or speech
  if (voice === "reader") {
    setState("ready");
    $("announcer").replaceChildren(...replyWords(parts));
    return;
  }
  const result = await sound.play(parts, false, (index) => {
    follow(parts, index);
    $("ears").dataset.now = parts[index].side; // the big equation lights up as it is read
  });
  stopFollowing();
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

$("dark-demo").addEventListener("click", () => $("lights-off").click());

$("dark").addEventListener("close", () => {
  if (!window.pilot?.active) $("talk").focus({ preventScroll: true });
  field.splash();
});
