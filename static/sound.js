// Everything the student hears: short tones and Kannakku's voice. It also measures how loud the voice is.

const sound = (() => {
  // The left side of an equation comes from the left and the right side from the right.
  // Not fully to one side, so a student with one earbud still hears every word.
  const PAN = { left: -0.6, centre: 0, right: 0.6 };
  const PAUSE = 0.12; // seconds between two parts
  const QUIET = 0.01; // anything softer than this at the ends of a part is silence
  const AHEAD = 6; // parts to load early. Not all of them: a stopped "read all" should not use up credits
  const SLOW = 0.8; // the same as in app.py
  const LOUD = 6; // turns normal speech into a level of about 0.5

  const saved = new Map(); // our own fixed sentences, until the page is closed
  let context;
  let meter;
  let microphoneInput;
  let current = 0; // goes up when the voice starts or stops, so an older voice knows it is over
  let source;
  let side = "centre";

  // Browsers allow sound only after a tap or a key press, so call this from one.
  function wake() {
    if (!context) {
      context = new AudioContext();
      meter = new AnalyserNode(context, { fftSize: 512 });
    }
    return context.resume();
  }

  const android = /Android/i.test(navigator.userAgent);
  let speechAfter = 0;
  // Android does not report when TalkBack finishes. Leave space for a newly focused control.
  if (android) document.addEventListener("focusin", () => {
    speechAfter = Math.max(speechAfter, performance.now() + 750);
  });

  function tone(frequency, seconds, volume = 0.2, delay = 0) {
    const start = context.currentTime + delay;
    const oscillator = new OscillatorNode(context, { frequency });
    const gain = new GainNode(context, { gain: volume });
    gain.gain.setTargetAtTime(0, start + seconds * 0.7, 0.02); // fade out, so it does not click
    oscillator.connect(gain).connect(context.destination);
    oscillator.start(start);
    oscillator.stop(start + seconds + 0.1);
    return new Promise((done) => { oscillator.onended = done; });
  }

  // Release the mic immediately. Android Bluetooth can mute output during the route switch.
  // Schedule in audio time and hold the next sound, never the network request.
  let stopUntil = 0;
  function recordingStopped() {
    if (!android) return tone(440, 0.12);
    const delay = 0.30, duration = 0.23;
    stopUntil = context.currentTime + delay + duration + 0.1;
    return tone(440, duration, 0.24, delay);
  }

  async function waitForCue() {
    const remaining = stopUntil - context.currentTime;
    if (remaining > 0) await new Promise(resolve => setTimeout(resolve, remaining * 1000));
  }

  // ---- how loud is it, from 0 to 1 ----

  function level() {
    if (!meter) return 0;
    const samples = new Float32Array(meter.fftSize);
    meter.getFloatTimeDomainData(samples);
    const power = samples.reduce((sum, sample) => sum + sample * sample, 0) / samples.length;
    return Math.min(1, Math.sqrt(power) * LOUD);
  }

  // Returns false if we can't know how loud it is. The recording still works, but hands-free must not guess.
  function measure(microphone) {
    try {
      microphoneInput = new MediaStreamAudioSourceNode(context, { mediaStream: microphone });
      microphoneInput.connect(meter);
      return context.state === "running";
    } catch {
      microphoneInput = undefined;
      return false;
    }
  }

  function stopMeasuring() {
    microphoneInput?.disconnect();
    microphoneInput = undefined;
  }

  // ---- Kannakku's voice ----

  // Sentences that never change were recorded once (recorded.js). The rest is spoken live by Sarvam.
  async function load({ text, language }) {
    const file = RECORDED[language][text];
    const signal = AbortSignal.timeout(45_000);
    const response = file ? await fetch(`/static/voice/${file}`, { signal }) : await fetch("/api/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, language, slow }),
      signal,
    });
    if (!response.ok) throw new Error(`speak: ${response.status}`);
    const audio = await context.decodeAudioData(await response.arrayBuffer());
    if (file && slow) audio.slowFile = `/static/voice/${file}`;
    return audio;
  }

  function loadOnce(part) {
    const key = part.language + part.text + slow;
    if (!saved.has(key)) {
      const audio = load(part);
      saved.set(key, audio);
      audio.catch(() => saved.delete(key)); // try again next time
    }
    return saved.get(key);
  }

  // Loads recorded sentences early. Without internet it is too late.
  function prepare(parts) {
    for (const part of parts) loadOnce(part).catch(() => {}); // then the words are only shown
  }

  function withoutSilence(audio) {
    const samples = audio.getChannelData(0);
    const first = samples.findIndex((sample) => Math.abs(sample) > QUIET);
    const last = samples.findLastIndex((sample) => Math.abs(sample) > QUIET);
    if (first < 0) return [0, audio.duration];
    const from = Math.max(0, first / audio.sampleRate - 0.03);
    const to = Math.min(audio.duration, last / audio.sampleRate + 0.05);
    return [from, to - from];
  }

  // Only a player can slow down a recording and keep the voice from getting deep.
  function playSlowly(file) {
    return new Promise((done, failed) => {
      const player = new Audio(file);
      player.playbackRate = SLOW;
      const input = new MediaElementAudioSourceNode(context, { mediaElement: player });
      input.connect(meter);
      input.connect(new StereoPannerNode(context, { pan: PAN[side] })).connect(context.destination);
      source = { stop: () => { player.pause(); done(); } };
      player.onended = done;
      player.onerror = failed;
      player.play().catch(failed);
    });
  }

  function playOne(audio) {
    if (audio.slowFile) return playSlowly(audio.slowFile);
    const [offset, length] = withoutSilence(audio);
    source = new AudioBufferSourceNode(context, { buffer: audio });
    source.connect(meter);
    source.connect(new StereoPannerNode(context, { pan: PAN[side] })).connect(context.destination);
    source.start(context.currentTime + PAUSE, offset, length);
    return new Promise((done) => { source.onended = done; });
  }

  // Says the parts in order. Returns "done", "stopped" or "failed" (then show the words another way).
  // Never keep sound that has the student's equation in it: the two sides, and "did you mean...?"
  async function play(parts, isQuestion, onPart) {
    stop();
    const mine = current;
    const audios = [];
    try {
      for (const [index, part] of parts.entries()) {
        for (let next = index; next < Math.min(index + AHEAD, parts.length); next += 1) {
          audios[next] ??= parts[next].side === "centre" && !isQuestion ? loadOnce(parts[next]) : load(parts[next]);
          audios[next].catch(() => {}); // the "await" below deals with it
        }
        const audio = await audios[index];
        if (android && index === 0 && mine === current) {
          await waitForCue();
          const remaining = speechAfter - performance.now();
          if (remaining > 0) await new Promise(resolve => setTimeout(resolve, remaining));
        }
        if (mine !== current) return "stopped";
        side = part.side;
        onPart(index);
        await playOne(audio);
        if (mine !== current) return "stopped";
      }
      return "done";
    } catch {
      return mine === current ? "failed" : "stopped";
    } finally {
      if (mine === current) side = "centre";
    }
  }

  function stop() {
    current += 1;
    side = "centre";
    source?.stop();
    source = undefined;
  }

  return {
    wake, play, prepare, stop, level, measure, stopMeasuring,
    side: () => side,
    recordingStopped,
    listening: async () => {
      if (android) await waitForCue();
      return tone(880, 0.12);
    },
    stopped: () => tone(440, 0.12),
    working: () => context.currentTime >= stopUntil && tone(330, 0.05, 0.06),
  };
})();
