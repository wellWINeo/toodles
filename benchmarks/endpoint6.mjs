// Feed existing WAV samples through the UI's real worklet and end detector.
// Runs locally under Node. No microphone, playback or browser APIs required.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const worklet = readFileSync("web/recorder.js", "utf8");
const app = readFileSync("web/app.js", "utf8");
const boundary = app.slice(app.indexOf("function onAudio("), app.indexOf("async function microphone("));
const replay = app.slice(app.indexOf("function replay("), app.indexOf("function ready("));

function recorder(sampleRate, receive) {
  let Recorder;
  vm.runInNewContext(worklet, {
    sampleRate, AudioWorkletProcessor: class { port = {postMessage: receive}; },
    registerProcessor: (name, c) => { assert.equal(name, "pcm-recorder"); Recorder = c; }
  });
  return new Recorder();
}

function detector(accept) {
  const turn = {frames: 0, voice: 0, quiet: 0, ended: false};
  const context = {
    current: turn, send: (_, pcm) => { accept(pcm); return true; },
    end: s => { s.ended = true; }, fail: (_, why) => { throw Error(why); }
  };
  vm.runInNewContext(boundary, context);
  return {turn, feed: data => context.onAudio(turn, data)};
}

// Each rate must emit exactly twenty complete PCM packets per second.
for (const rate of [16000, 44100, 48000]) {
  const chunks = [];
  const node = recorder(rate, msg => chunks.push(msg));
  for (let i=0; i<rate; i+=128) node.process([[new Float32Array(Math.min(128, rate-i))]]);
  assert.equal(chunks.length, 20);
  assert(chunks.every(x => x.pcm.byteLength === 1600 && x.rms === 0));
}
{
  const {feed, turn} = detector(() => {});
  const push = rms => feed({rms, pcm: null});
  push(.1);
  for (let i=0; i<18; i++) push(0);
  assert(!turn.heard && !turn.ended);
  push(.1); push(.1);
  for (let i=0; i<17; i++) push(0);
  assert(!turn.ended);
  push(.1);
  for (let i=0; i<18; i++) push(0);
  assert(turn.ended);
}
{
  const {feed, turn} = detector(() => {});
  for (let i=0; i<120; i++) feed({rms: .003, pcm: null});
  assert(!turn.heard && !turn.ended);
}
// Record once with the real worklet and check both repeat and cancellation.
// No live microphone, disk access or real-time waits.
{
  const first = [], repeated = [];
  const {feed, turn} = detector(pcm => first.push(pcm));
  turn.chunks = [];
  const node = recorder(48000, feed);
  for (let i=0; i<24; i++) {
    node.process([[new Float32Array(2400).fill(i < 4 ? .1 * (i + 1) : 0)]]);
  }
  assert(turn.ended);
  assert.equal(first.length, 22);
  const queued = [];
  let now = 0, ends = 0;
  const ctx = {
    current: {started: 0}, performance: {now: () => now},
    send: (_, pcm) => { repeated.push(pcm); return true; },
    setTimeout: (callback, ms) => queued.push(() => { now += ms; callback(); }),
    end: () => { ends++; }
  };
  vm.runInNewContext(replay, ctx);
  ctx.replay(ctx.current, turn.chunks);
  while (queued.length) queued.shift()();
  assert.equal(now, 1100);
  assert.deepEqual(repeated, first);
  assert.equal(ends, 1);
  ctx.replay(ctx.current, turn.chunks);
  ctx.current = null;
  while (queued.length) queued.shift()();
  assert.equal(repeated.length, first.length + 1);
  assert.equal(ends, 1);
}
if (!process.argv.includes("--test")) {
  for (const [lang, file] of [["ru", "golos-0-736"], ["en", "slurp-227"]]) {
    const wav = readFileSync(`.local/${lang}/${file}.wav`);
    const offset = wav.indexOf("data", 12);
    assert(offset >= 12);
    assert.equal(wav.readUInt32LE(24), 16000);
    assert.equal(wav.readUInt16LE(22), 1);
    assert.equal(wav.readUInt16LE(34), 16);
    const samples = wav.readUInt32LE(offset+4) / 2;
    const blocks = [];
    const {turn, feed} = detector(pcm => blocks.push(Buffer.from(pcm).toString("base64")));
    const node = recorder(16000, feed);
    for (let i = 0; i < samples + 32000 && !turn.ended; i += 128) {
      const buf = new Float32Array(128);
      for (let j = 0; j < 128 && j+i < samples; j++)
        buf[j] = wav.readInt16LE(offset+8+2*(i+j)) / 32768;
      node.process([[buf]]);
    }
    assert(turn.heard && turn.ended && turn.quiet === 18);
    process.stdout.write(JSON.stringify({lang, blocks, lastVoice: (turn.frames-turn.quiet)*.05})+"\n");
  }
}
