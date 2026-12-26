// Takes the photo of a page by itself, because a student who can't see the screen can't aim a camera.
// It never says no to a picture because of light or tilt. It takes one, and judges it by the questions that come back.

const TRIES = 3; // each photo costs money
const STEADY = 1000; // milliseconds without moving
const LONGEST_AIM = 5000; // some hands always shake, so then it takes the photo anyway
const READER_TIME = 5000; // we can't know when a screen reader has finished talking, so give it this long
const LOOK_EVERY = 200;
const MOVED = 6; // how much a small copy of the picture changes, from 0 to 255. Less is only noise from the camera

let guiding = false; // false as soon as the student stops it

const pause = (time) => new Promise((done) => { setTimeout(done, time); });

$("guide").hidden = !(navigator.mediaDevices && matchMedia("(any-pointer: coarse)").matches); // you can't hold a laptop above a page
$("guide").addEventListener("click", async () => {
  if (isBusy()) return;
  const session = window.pilot?.session;
  guiding = true;
  setState("starting");
  sound.stop();
  await sound.wake();
  scrollTo({ top: 0, behavior: "instant" }); // the picture and the words are at the top
  for (let attempt = 1; attempt <= TRIES; attempt += 1) {
    const photo = await takePhoto(attempt);
    if (!photo || (session && session !== pilot.session)) return;
    navigator.vibrate?.(40);
    sound.stopped(); // the student hears that the photo is taken
    const form = new FormData();
    form.append("photo", photo, "page.jpg");
    const answer = await post("/api/photo", form);
    if (!answer || (session && session !== pilot.session)) return;
    if (answer.questions.length) {
      usePhoto(answer);
      return;
    }
  }
  $("take-photo").focus({ preventScroll: true }); // a browser opens the phone's own camera only after a tap
  endHandsFree();
  tellWords("cameraGaveUp");
});

// Opens the camera, says how to hold the phone, and waits until it is steady. Returns nothing if there is no photo.
// shortcut: one frame of the video. If it is not sharp enough for real pages, use ImageCapture where the browser has it.
async function takePhoto(attempt) {
  setState("starting");
  try {
    await openCamera();
    if (guiding && !(await tell([ours(attempt === 1 ? "holdFlat" : "moveHigher")]))) return undefined; // another button was pressed
    setState("starting");
    if (guiding) await waitUntilSteady();
    if (guiding) return await smaller($("view"));
    setState("ready");
  } catch {
    endHandsFree();
    tellWords("noCamera"); // it is not allowed, there is none, or another app has it
  } finally {
    closeCamera();
  }
  return undefined;
}

async function openCamera() {
  $("view").srcObject = await navigator.mediaDevices.getUserMedia({ // browsers give a small picture if we don't ask
    video: { facingMode: { ideal: "environment" }, width: { ideal: 3840 }, height: { ideal: 2160 } },
  });
  $("view").hidden = false;
  await $("view").play();
}

function closeCamera() {
  for (const track of $("view").srcObject?.getTracks() ?? []) track.stop();
  $("view").srcObject = null;
  $("view").hidden = true;
}

async function waitUntilSteady() {
  if (voice !== "kannakku") await pause(READER_TIME);
  const [width, height] = [32, 24];
  const small = Object.assign(document.createElement("canvas"), { width, height }).getContext("2d", { willReadFrequently: true });
  const started = performance.now();
  let lastMove = started;
  let before;
  while (guiding && performance.now() - started < LONGEST_AIM && performance.now() - lastMove < STEADY) {
    small.drawImage($("view"), 0, 0, width, height);
    const { data } = small.getImageData(0, 0, width, height);
    const change = before ? data.reduce((sum, value, index) => sum + Math.abs(value - before[index]), 0) / data.length : 0;
    if (change > MOVED) lastMove = performance.now();
    before = data;
    await pause(LOOK_EVERY);
  }
}

function stopGuide() {
  guiding = false;
}
