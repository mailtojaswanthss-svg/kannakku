// The help desk for teachers and parents: a call with an AI agent (Sarvam Voice Agents). It never sees the notebook.
// The sound goes straight between this browser and Sarvam. Our server only gives us the address of the call.
window.helpDesk = (() => {
  const LONGEST = 3 * 60_000; // the agent has the same limit in Sarvam's own settings
  const PATIENCE = 15_000;
  const RATE = 16000;
  const button = $("call");
  let call;

  const stopMicrophone = (stream) => stream?.getTracks().forEach((track) => track.stop());
  const show = (text) => { $("call-status").textContent = text; };

  function end(message = "The call has ended.") {
    if (!call) return;
    const { microphone, audio, socket, timer } = call;
    call = undefined;
    clearTimeout(timer);
    socket?.close();
    stopMicrophone(microphone);
    audio.close();
    button.textContent = "Talk to the help desk";
    show(message);
  }

  async function start() {
    window.pilot?.end();
    cancelRecording();
    stopGuide();
    stopVoice();
    $("demo-tamil").pause();
    const mine = { audio: new AudioContext(), playing: new Set(), next: 0 };
    call = mine;
    button.textContent = "End the call";
    show("Connecting.");
    try {
      mine.microphone = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true, autoGainControl: true },
      });
    } catch {
      if (call === mine) end(words("noMic"));
      return;
    }
    if (call !== mine) return stopMicrophone(mine.microphone);
    try {
      await mine.audio.resume();
      await mine.audio.audioWorklet.addModule("/static/capture.js");
      if (call !== mine) return;
      const response = await fetch("/api/helpdesk", { // last, because from here on a call is counted
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
        signal: AbortSignal.timeout(PATIENCE),
      });
      const answer = await response.json();
      if (call !== mine) return;
      if (response.ok) connect(mine, answer.address);
      else end(answer.error);
    } catch (error) {
      if (call === mine) end(words(error instanceof TypeError ? "noInternet" : "service"));
    }
  }

  function connect(mine, address) {
    const socket = new WebSocket(address);
    mine.socket = socket;
    mine.timer = setTimeout(() => end(words("service")), PATIENCE);
    const send = (type, more) => {
      if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify({ type, origin: "client", timestamp: Date.now() / 1000, ...more }));
    };
    socket.onopen = () => {
      if (call !== mine) return;
      send("client.action.interaction_start");
      const capture = new AudioWorkletNode(mine.audio, "capture");
      capture.port.onmessage = ({ data }) => send("client.media.audio_chunk", {
        audio_base64: btoa(String.fromCharCode(...new Uint8Array(data.buffer))), format: "audio/wav", sample_rate: RATE,
      });
      mine.audio.createMediaStreamSource(mine.microphone).connect(capture);
      capture.connect(mine.audio.destination); // it is silent, but without this some browsers never run it
    };
    socket.onmessage = ({ data }) => {
      if (call !== mine) return;
      const message = JSON.parse(data);
      if (message.type === "server.action.interaction_connected") {
        mine.connected = true;
        clearTimeout(mine.timer);
        mine.timer = setTimeout(() => end("The call has ended. A call can last 3 minutes."), LONGEST);
        show(""); // the agent speaks first, and a screen reader must not talk over it
      } else if (message.type === "server.system.ping") {
        send("client.system.pong", { event_id: message.event_id });
      } else if (message.type === "server.media.audio_chunk" && message.audio_base64) {
        play(mine, message);
      } else if (message.type === "server.event.user_interrupt") {
        for (const sound of mine.playing) sound.stop();
        mine.next = 0;
      } else if (message.type === "server.action.interaction_end") {
        finish(mine);
      }
    };
    socket.onclose = () => { if (call === mine) finish(mine); };
  }

  // The agent has hung up. Its last words may still be playing.
  function finish(mine) {
    if (!mine.connected) return end(words("service"));
    stopMicrophone(mine.microphone);
    clearTimeout(mine.timer);
    mine.timer = setTimeout(end, Math.max(0, mine.next - mine.audio.currentTime) * 1000);
  }

  function play({ audio, playing, next }, { audio_base64, sample_rate = RATE }) {
    const bytes = Uint8Array.from(atob(audio_base64), (letter) => letter.charCodeAt(0));
    const start = String.fromCharCode(...bytes.subarray(0, 4)) === "RIFF" ? 44 : 0; // the header of a .wav file
    const samples = new Int16Array(bytes.buffer, start, (bytes.length - start) >> 1);
    if (!samples.length) return;
    const buffer = audio.createBuffer(1, samples.length, sample_rate);
    buffer.getChannelData(0).set(Float32Array.from(samples, (value) => value / 32768));
    const source = new AudioBufferSourceNode(audio, { buffer });
    source.connect(audio.destination);
    source.onended = () => playing.delete(source);
    playing.add(source);
    const from = Math.max(next, audio.currentTime);
    source.start(from);
    call.next = from + buffer.duration;
  }

  button.addEventListener("click", () => (call ? end() : start()));

  fetch("/api/helpdesk").then((response) => response.json()).then(({ ready }) => {
    if (!ready) return;
    $("help-desk").dataset.ready = "yes";
    showPage();
  }).catch(() => undefined); // then the page simply has no help desk

  return { end };
})();
