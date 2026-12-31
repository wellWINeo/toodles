// Run the actual client worklet and silence detector on PCM, without
// touching the microphone. No recognition feedback is injected into VAD.
import {readFileSync} from "node:fs";
import vm from "node:vm";

const app = readFileSync("web/app.js", "utf8");
const boundary = app.slice(app.indexOf("function onAudio("), app.indexOf("async function microphone("));
const processor = readFileSync("web/recorder.js", "utf8");
const sampleRate = Number(process.argv[2] || 16000);
const floatInput = process.argv[3] === "--f32";
let Recorder;
vm.runInNewContext(processor, {
  sampleRate, AudioWorkletProcessor: class {},
  registerProcessor: (name, c) => { Recorder = c; }
});
const files = JSON.parse(readFileSync(0, "utf8"));
const result = {};
for (const [id, audio] of Object.entries(files)) {
  const pcm = Buffer.from(audio, "base64");
  const count = pcm.length / (floatInput ? 4 : 2);
  const input = new Float32Array(count + sampleRate*12);
  for (let n=0; n<count; n++) input[n] = floatInput ? pcm.readFloatLE(4*n) : pcm.readInt16LE(2*n) / 32768;
  const blocks = [];
  const current = {frames: 0, voice: 0, quiet: 0, ended: false};
  const ctx = {
    current, send: (_, data) => { blocks.push(Buffer.from(data)); return true; },
    end: s => { s.ended = true; }, fail: (_, why) => { throw Error(id + " " + why); }
  };
  vm.runInNewContext(boundary, ctx);
  const recorder = new Recorder();
  recorder.port = {postMessage: data => ctx.onAudio(current, data)};
  for (let i=0; i<input.length && !current.ended; i+=128) {
    recorder.process([[input.subarray(i, i+128)]]);
  }
  if (!current.ended) throw Error(id + " did not terminate");
  result[id] = Buffer.concat(blocks).toString("base64");
}
process.stdout.write(JSON.stringify(result));
