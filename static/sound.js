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

  function tone(frequency, seconds, volume = 0.2, delay = 0, ear = undefined) {
    const start = context.currentTime + delay;
    const oscillator = new OscillatorNode(context, { frequency });
    const gain = new GainNode(context, { gain: volume });
    gain.gain.setTargetAtTime(0, start + seconds * 0.7, 0.02); // fade out, so it does not click
    oscillator.connect(gain);
    (ear ? gain.connect(new StereoPannerNode(context, { pan: PAN[ear] })) : gain).connect(context.destination);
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

  // On a Tamil page, the Tamil voice also reads the equations, which are in English. Then the student hears one voice.
  const readsTamil = (part) => part.language === ENGLISH && language === TAMIL;
  const recorded = (part) => RECORDED[readsTamil(part) ? "ta-reader" : part.language]?.[part.text];

  // Sentences that never change were recorded once (recorded.js). The rest is spoken live by Sarvam.
  async function load(part) {
    const file = recorded(part);
    const signal = AbortSignal.timeout(45_000);
    const response = file ? await fetch(`/static/voice/${file}`, { signal }) : await fetch("/api/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: part.text, language: part.language, slow, ...(readsTamil(part) && { reader: TAMIL }) }),
      signal,
    });
    if (!response.ok) throw new Error(`speak: ${response.status}`);
    const audio = await context.decodeAudioData(await response.arrayBuffer());
    if (file && slow) audio.slowFile = `/static/voice/${file}`;
    return audio;
  }

  function loadOnce(part) {
    const key = part.language + part.text + slow + readsTamil(part);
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

  // ---- a whole equation in one recording ----
  // Three clips, "2 x plus 5", "equals" and "15", sound like a robot. So the voice says all of it in one go,
  // and we find the two short pauses around "equals". There, the sound moves from the left ear to the right.

  const FRAME = 0.01; // seconds
  const SHORTEST_GAP = 8; // frames. Shorter ones are inside a word
  const EQUALS = [0.25, 1.15]; // the word "equals" takes about this many seconds
  const EQUALS_WEIGHT = 3; // as long as this many short words, with its pauses

  // The text that has the whole equation, if one starts at this part. The same rule is in kannakku/speech.py.
  function equationAt(parts, index) {
    const [left, middle, right] = parts.slice(index, index + 3);
    return left.side === "left" && middle?.text === "equals" && right?.side === "right" ? `${left.text}, equals, ${right.text}` : undefined;
  }

  // Roughly how long it takes to say. "24" is longer than "x".
  const weigh = (text) => (text.match(/\d+|[a-z']+|,/gi) ?? []).reduce((sum, word) => sum + (/\d/.test(word) ? 1.5 * word.length : 1), 0);

  // Where "equals" starts and ends, in seconds, or undefined if the pauses are not clear.
  function findEquals(audio, left, right) {
    const samples = audio.getChannelData(0);
    const size = Math.round(audio.sampleRate * FRAME);
    const power = Array.from({ length: Math.floor(samples.length / size) }, (_, frame) =>
      Math.sqrt(samples.subarray(frame * size, (frame + 1) * size).reduce((sum, sample) => sum + sample * sample, 0) / size));
    const limit = Math.max(QUIET, 0.05 * power.reduce((most, level) => Math.max(most, level), 0));
    const loud = power.map((level) => level > limit);
    const [begin, end] = [loud.indexOf(true), loud.lastIndexOf(true)];
    const gaps = [];
    for (let frame = begin, start; frame <= end; frame += 1) {
      if (!loud[frame]) start ??= frame;
      else if (start !== undefined) {
        if (frame - start >= SHORTEST_GAP) gaps.push({ start: start * FRAME, end: frame * FRAME, middle: (start + frame) / 2 * FRAME });
        start = undefined;
      }
    }
    const [before, after] = [weigh(left) + 1, weigh(right)];
    const length = (end - begin) * FRAME;
    const at = (share) => begin * FRAME + length * share / (before + EQUALS_WEIGHT + after);
    let best;
    for (const [index, one] of gaps.entries()) {
      for (const two of gaps.slice(index + 1)) {
        if (two.start - one.end < EQUALS[0] || two.start - one.end > EQUALS[1]) continue;
        const wrong = Math.abs(one.middle - at(before)) + Math.abs(two.middle - at(before + EQUALS_WEIGHT)); // far from where we expect it
        const score = one.end - one.start + two.end - two.start - 1.2 * wrong / length;
        if (!best || score > best.score) best = { score, from: one.middle, to: two.middle };
      }
    }
    return best;
  }

  // One recording as three parts for play(). If we can't find the pauses, the first part has all of it, in the middle.
  function inThree(audio, left, right) {
    const [offset, length] = withoutSilence(audio);
    const end = offset + length;
    const equals = findEquals(audio, left, right);
    if (!equals) return [{ audio, offset, length, side: "centre" }, {}, {}];
    return [[offset, equals.from], [equals.from, equals.to], [equals.to, end]].map(([from, to], index) =>
      ({ audio, offset: from, length: to - from, pause: index ? 0 : PAUSE }));
  }

  // Only a player can slow down a recording and keep the voice from getting deep.
  function playSlowly(file, offset, length) {
    return new Promise((done, failed) => {
      const player = new Audio(file);
      player.playbackRate = SLOW;
      const input = new MediaElementAudioSourceNode(context, { mediaElement: player });
      input.connect(meter);
      input.connect(new StereoPannerNode(context, { pan: PAN[side] })).connect(context.destination);
      const stopIt = () => { player.pause(); done(); };
      source = { stop: stopIt };
      if (length !== undefined) {
        player.currentTime = offset;
        player.onplaying = () => setTimeout(stopIt, length / SLOW * 1000);
      }
      player.onended = done;
      player.onerror = failed;
      player.play().catch(failed);
    });
  }

  // ---- a graph ----
  // The tone is higher where the graph is higher, and it moves from the left ear to the right. Below the x line it shakes. A tick is the y line.

  const SWEEP = 4; // seconds
  const MIDDLE = 440; // the tone at the x line. The top and the bottom of the page are one octave away
  const SHAKES = 12; // in a second
  const TICK = 0.04; // seconds

  // curves: heights from -1 to 1. Two curves play together, and where they meet they are one tone.
  function drawSound({ curves, zero }, rate, seconds) {
    const samples = new Float32Array(Math.round(seconds * rate));
    const smooth = 1 / (0.004 * rate); // no clicks when the shaking starts or ends
    for (const points of curves) {
      let phase = 0;
      let volume = 0;
      for (let at = 0; at < samples.length; at += 1) {
        const place = at / samples.length * (points.length - 1);
        const from = Math.floor(place);
        const height = points[from] + (points[from + 1] - points[from]) * (place - from);
        const wanted = samples.length - at < 0.03 * rate ? 0 : height < 0 ? 0.6 + 0.4 * Math.sin(2 * Math.PI * SHAKES * at / rate) : 1;
        volume += (wanted - volume) * smooth;
        phase += 2 * Math.PI * MIDDLE * 2 ** height / rate;
        samples[at] += 0.2 * volume * Math.sin(phase) / curves.length;
      }
    }
    const start = Math.round(zero * samples.length);
    for (let at = 0; at < TICK * rate && start + at < samples.length; at += 1) {
      samples[start + at] += 0.25 * (1 - at / (TICK * rate)) * Math.sin(2 * Math.PI * 1760 * at / rate);
    }
    return samples;
  }

  function sweep(graph) {
    const samples = drawSound(graph, context.sampleRate, SWEEP / (slow ? SLOW : 1));
    const audio = new AudioBuffer({ length: samples.length, sampleRate: context.sampleRate });
    audio.copyToChannel(samples, 0);
    const start = context.currentTime + PAUSE;
    const ear = new StereoPannerNode(context, { pan: PAN.left });
    ear.pan.setValueAtTime(PAN.left, start);
    ear.pan.linearRampToValueAtTime(PAN.right, start + audio.duration);
    source = new AudioBufferSourceNode(context, { buffer: audio });
    source.connect(meter);
    source.connect(ear).connect(context.destination);
    source.start(start);
    return new Promise((done) => { source.onended = done; });
  }

  function playOne({ audio, graph, offset, length, pause = PAUSE }) {
    if (graph) return sweep(graph);
    if (!audio) return undefined; // the part before had all of the equation
    if (audio.slowFile) return playSlowly(audio.slowFile, offset, length);
    if (length === undefined) [offset, length] = withoutSilence(audio);
    source = new AudioBufferSourceNode(context, { buffer: audio });
    source.connect(meter);
    source.connect(new StereoPannerNode(context, { pan: PAN[side] })).connect(context.destination);
    source.start(context.currentTime + pause, offset, length);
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
          if (audios[next]) continue;
          if (parts[next].graph) {
            audios[next] = Promise.resolve({ graph: parts[next].graph });
            continue;
          }
          const equation = equationAt(parts, next);
          if (equation) {
            const three = load({ text: equation, language: parts[next].language }).then((audio) => inThree(audio, parts[next].text, parts[next + 2].text));
            for (const at of [0, 1, 2]) audios[next + at] = three.then((pieces) => pieces[at]);
          } else {
            audios[next] = (parts[next].side === "centre" && !isQuestion ? loadOnce(parts[next]) : load(parts[next])).then((audio) => ({ audio }));
          }
          for (const audio of audios.slice(next)) audio.catch(() => {}); // the "await" below deals with it
        }
        const audio = await audios[index];
        if (android && index === 0 && mine === current) {
          await waitForCue();
          const remaining = speechAfter - performance.now();
          if (remaining > 0) await new Promise(resolve => setTimeout(resolve, remaining));
        }
        if (mine !== current) return "stopped";
        side = audio.side ?? part.side;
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
    android, recorded, drawSound,
    sweepTime: () => ({ pause: PAUSE, length: SWEEP / (slow ? SLOW : 1) }), // so that the picture moves with the sound
    wake, play, prepare, stop, level, measure, stopMeasuring,
    side: () => side,
    recordingStopped,
    listening: async () => {
      if (android) await waitForCue();
      return tone(880, 0.12);
    },
    stopped: () => tone(440, 0.12),
    inEar: async (ear) => {
      await wake();
      return tone(660, 0.45, 0.2, 0, ear);
    },
    working: () => context.currentTime >= stopUntil && tone(330, 0.05, 0.06),
  };
})();
