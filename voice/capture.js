// Send mono speech to the local decoder in 50 ms batches. The audio graph's
// output stays silent. The microphone is never played through the speakers.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.samples = new Float32Array(Math.round(sampleRate / 20));
    this.used = 0;
    this.done = false;
    this.port.onmessage = () => {
      this.done = true;
      if (this.used) this.send();
      this.port.postMessage(null);
    };
  }

  send() {
    const data = this.samples.slice(0, this.used);
    this.port.postMessage(data, [data.buffer]);
    this.used = 0;
  }

  process(inputs) {
    if (this.done) return false;
    const pcm = inputs[0][0];
    if (pcm) {
      for (let i = 0; i < pcm.length; i++) {
        this.samples[this.used++] = pcm[i] * 32768;
        if (this.used === this.samples.length) this.send();
      }
    }
    return true;
  }
}
registerProcessor("toodles-capture", Capture);
