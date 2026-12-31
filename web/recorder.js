// Mix down and average each 1/16000 s interval. Integer phase keeps the
// sample boundaries aligned even with a 44.1 kHz microphone and 128-frame blocks.
class PCMRecorder extends AudioWorkletProcessor {
  constructor() {
    super();
    this.phase = this.sum = this.count = this.power = 0;
    this.frame = new DataView(new ArrayBuffer(1600)); // 50 ms, mono PCM16 LE
  }

  process(inputs) {
    const channels = inputs[0];
    if (!channels.length) return true;
    for (let n = 0; n < channels[0].length; n++) {
      let x = 0;
      for (const channel of channels) x += channel[n];
      x /= channels.length;
      let left = 16000;
      while (left > 0) {
        const part = Math.min(left, sampleRate - this.phase);
        this.sum += x * part;
        left -= part;
        this.phase += part;
        if (this.phase !== sampleRate) continue;
        const value = Math.max(-1, Math.min(1, this.sum / sampleRate));
        this.phase = this.sum = 0;
        this.power += value * value;
        this.frame.setInt16(this.count * 2, Math.round(value * (value < 0 ? 32768 : 32767)), true);
        if (++this.count === 800) {
          const pcm = this.frame.buffer;
          this.port.postMessage({ pcm, rms: Math.sqrt(this.power / 800) }, [pcm]);
          this.frame = new DataView(new ArrayBuffer(1600));
          this.count = this.power = 0;
        }
      }
    }
    // Output remains silent. The microphone is never monitored through speakers.
    return true;
  }
}
registerProcessor("pcm-recorder", PCMRecorder);
