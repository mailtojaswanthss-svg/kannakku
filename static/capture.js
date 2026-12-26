// Turns the microphone into what the help desk needs: 16-bit sound, 16,000 numbers a second, in pieces of 30 ms.
const STEP = sampleRate / 16000;

registerProcessor("capture", class extends AudioWorkletProcessor {
  at = 0;
  last = 0;
  filled = 0;
  piece = new Int16Array(480);

  process([[samples]]) {
    if (!samples) return true;
    for (; this.at < samples.length; this.at += STEP) {
      const i = Math.floor(this.at);
      const before = i ? samples[i - 1] : this.last;
      const value = before + (samples[i] - before) * (this.at - i);
      this.piece[this.filled++] = Math.max(-1, Math.min(1, value)) * 32767;
      if (this.filled < this.piece.length) continue;
      this.port.postMessage(this.piece);
      this.filled = 0;
    }
    this.at -= samples.length;
    this.last = samples.at(-1);
    return true;
  }
});
