"""Online CPU probe for Icefall's LibriSpeech Zipformer Small CTC ONNX export."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from time import perf_counter
import wave

import kaldi_native_fbank as knf
import numpy as np
import onnxruntime as ort


MODEL = "ctc-epoch-30-avg-3-chunk-16-left-128.onnx"
ROOT = Path(".local/en")
RATE = 16000
FRAME = 640  # 40 ms per CTC frame


@dataclass(frozen=True)
class Packet:
    log_probs: np.ndarray
    start_frame: int
    available_s: float
    partial: str


class Zipformer:
    """Share one ONNX session across utterances. Each stream has independent caches."""
    def __init__(self, directory=ROOT):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = opts.inter_op_num_threads = 1
        self.net = ort.InferenceSession(str(directory / MODEL), opts, providers=["CPUExecutionProvider"])
        self.vocab = self.net.get_outputs()[0].shape[-1]
        entries = (line.split() for line in (directory / "tokens.txt").read_text().splitlines())
        ids = {int(i): piece for piece, i in entries}
        self.tokens = [ids[i] for i in range(self.vocab)]
        if self.tokens[0] != "<blk>":
            raise ValueError("Expected token zero to be CTC blank")
        meta = self.net.get_modelmeta().custom_metadata_map
        self.window, self.hop = int(meta["T"]), int(meta["decode_chunk_len"])
        self.inputs = self.net.get_inputs()[1:]
        self.outputs = ["log_probs"] + ["new_" + i.name for i in self.inputs]

    def stream(self):
        return Stream(self)


class Stream:
    def __init__(self, model):
        self.model = model
        opts = knf.FbankOptions()
        opts.frame_opts.dither = 0
        opts.frame_opts.snip_edges = False
        opts.mel_opts.num_bins = 80
        opts.mel_opts.high_freq = -400
        self.fb = knf.OnlineFbank(opts)
        self.state = {}
        for i in model.inputs:
            shape = tuple(1 if n == "N" else n for n in i.shape)
            self.state[i.name] = np.zeros(shape, np.int64 if i.type == "tensor(int64)" else np.float32)
        self.next_input = self.next_frame = self.n = self.previous = 0
        self.text = ""
        self.closed = False

    def push(self, samples, *, final=False):
        """Consume mono 16 kHz float PCM in [-1,1]. Finalize only after the actual endpoint."""
        if self.closed:
            raise RuntimeError("Stream has already been finalized")
        x = np.asarray(samples, dtype=np.float32)
        if x.ndim != 1 or not np.isfinite(x).all() or np.abs(x).max(initial=0) > 1:
            raise ValueError("Expected one channel of finite normalized float samples")
        self.n += x.size
        if final:
            self.closed = True
            # CTC spikes may lag speech. Flush one extra 320 ms plus right context.
            x = np.pad(x, (0, (self.model.window + self.model.hop) * (RATE // 100) + 400))
        self.fb.accept_waveform(RATE, x.tolist())
        packets = []
        limit = (self.n + FRAME - 1) // FRAME
        if final and limit:
            limit += self.model.hop // 4
        while (self.next_frame < limit and
               self.fb.num_frames_ready >= self.next_input + self.model.window):
            indices = range(self.next_input, self.next_input + self.model.window)
            features = np.stack([self.fb.get_frame(i) for i in indices])[None]
            result = self.model.net.run(self.model.outputs, {"x": features, **self.state})
            self.state = dict(zip(self.state, result[1:], strict=True))
            logp = result[0][0, :limit - self.next_frame]
            for idx in logp.argmax(axis=1):
                if idx and idx != self.previous:
                    self.text += self.model.tokens[idx].replace("▁", " ")
                self.previous = idx
            packets.append(Packet(logp, self.next_frame, self.n / RATE, self.text.strip().lower()))
            self.next_input += self.model.hop
            self.fb.pop(self.model.hop)
            self.next_frame += len(logp)
        return packets


def extract(model, wav, out, block=320):
    with wave.open(str(wav), "rb") as f:
        if (f.getnchannels(), f.getframerate(), f.getsampwidth()) != (1, RATE, 2):
            raise ValueError("Use mono 16000 Hz 16-bit PCM WAV")
        audio = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(np.float32) / 32768
    if not audio.size:
        raise ValueError("Empty file")
    stream = model.stream()
    start = perf_counter()
    packets = []
    for offset in range(0, len(audio), block):
        packets.extend(stream.push(audio[offset:offset + block]))
    packets.extend(stream.push([], final=True))
    elapsed = perf_counter() - start
    logp = np.concatenate([p.log_probs for p in packets])
    probs = np.exp(logp)
    if not np.allclose(probs.sum(axis=1), 1.0, atol=1e-5):
        raise ValueError("CTC probabilities must sum to one per frame")
    times = np.array([p.available_s for p in packets])
    np.savez_compressed(out, probs=probs, tokens=np.array(model.tokens), blank=0,
                        ends=np.cumsum([len(p.log_probs) for p in packets]),
                        frame_s=np.arange(len(probs)) * FRAME / RATE, audio_s=len(audio) / RATE,
                        available_s=times, partial=np.array([p.partial for p in packets]))
    duration = audio.size / RATE
    return dict(audio=wav.name, seconds=duration, compute_ms=round(elapsed * 1000, 3),
                rtf=round(elapsed / duration, 5), frames=len(probs), chunks=len(packets),
                first_text_s=next((p.available_s for p in packets if p.partial), None),
                transcript=packets[-1].partial)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--wav", type=Path)
    group.add_argument("--slurp", action="store_true", help="Extract all downloaded test commands")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.slurp and args.out:
        parser.error("--slurp writes one archive per recording")
    model = Zipformer()
    if args.slurp:
        refs = json.loads(Path(__file__).with_name("commands.json").read_text())
        print(json.dumps([extract(model, ROOT / f"{stem}.wav", ROOT / f"{stem}.npz")
                          for stem in refs], indent=2))
    else:
        print(json.dumps(extract(model, args.wav or ROOT / "0.wav", args.out or ROOT / "probe.npz")))


if __name__ == "__main__":
    main()
