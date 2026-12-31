"""Extract raw GigaAM-v4 CTC posteriors from PCM packets or public ruSLUn shots."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import time

import numpy as np
import soundfile as sf
import torch
from gigaam import GigaAMDualASR, GigaAMStreaming
from omegaconf import OmegaConf
from safetensors.torch import load_file
from scipy.signal import resample_poly


ROOT = Path(__file__).resolve().parents[2] / ".local/ru"
RATE = 16000
CHECKSUMS = {
    "golos0.parquet": "d1bcd8dbcaf74eb62300d9e007e5fd4de50290c8b8089bdda9147def46428a6d",
    "golos1.parquet": "8f1d6e4d5ba06ab92787b509fb267fad221a4eba9e52bdc6d4b8d11f224d2ced",
    "config.json": "e4fb0cf68ebe043cd456409352c311c8e946d3fc3a8dd3d7239925ba36020588",
    "model.safetensors": "f82cd5d3ef5158ac0318a21c207129da04040a191ca1c49078192826e3c01eed",
    "shots.parquet": "ddd35f2b3b524b2e6afd90a8a0dbf270b144e3b80a4eadf0ef0db6d4d6ed7d4b",
}


def checked(name):
    path = ROOT / name
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != CHECKSUMS[name]:
            raise ValueError(f"Unexpected digest of {path}")
    return path


class RussianCTC:
    """One stateful CPU stream. Use reset() before starting a new utterance."""

    def __init__(self, context_ms=160):
        # The config is checked before Hydra constructs any modules.
        cfg = OmegaConf.create(json.loads(checked("config.json").read_text())["cfg"])
        model = GigaAMDualASR(cfg).cpu().eval()
        weights = load_file(checked("model.safetensors"), device="cpu")
        model.load_state_dict({k.removeprefix("model."): v for k, v in weights.items()})
        self.stream = GigaAMStreaming(model, future_context_ms=context_ms)
        self.tokens = np.array([*cfg.decodings.raw.vocabulary, "<blank>"])
        self.blank = model.decodings["raw"].blank_id
        self.frame_ms = model.encoder.frame_shift_ms
        self.reset()

    def reset(self):
        self.stream.reset_state()
        self.closed = False

    def feed(self, pcm, final=False):
        """Return new log probabilities [frames, classes] and incremental text."""
        if self.closed:
            raise RuntimeError("Stream closed. Call reset() for a new utterance.")
        if pcm.ndim != 1 or pcm.dtype != np.float32 or not np.isfinite(pcm).all():
            raise ValueError("Expected finite 16 kHz mono float32 samples")
        emitted = []
        # The default transcript API discards the frame distributions after argmax.
        def capture(_head, _args, output):
            emitted.append(output[0].detach().numpy().copy())

        with self.stream.model.heads["raw"].register_forward_hook(capture):
            packet = self.stream.transcribe_partial(torch.from_numpy(pcm), final=final)
        self.closed = final
        logs = np.concatenate(emitted) if emitted else np.empty((0, len(self.tokens)), np.float32)
        return logs, packet["raw"].text


def mono(source):
    pcm, rate = sf.read(source, dtype="float32", always_2d=True)
    if len(pcm) == 0:
        raise ValueError("Missing audio")
    pcm = pcm.mean(axis=1)
    if rate != RATE:
        pcm = resample_poly(pcm, RATE, rate)
    return pcm.astype(np.float32, copy=False)


def extract(model, pcm, output, packet_ms=160):
    """Run the actual online model without pacing. Save no audio or labels."""
    model.reset()
    chunks, ends, delivered_ms, calls_ms, transcript = [], [], [], [], []
    step = packet_ms * RATE // 1000
    total = 0
    for start in range(0, len(pcm) + step, step):
        # Flush separately. Its compute time counts even if it emits no frames.
        final = start >= len(pcm)
        samples = pcm[start:start + step]
        before = time.perf_counter()
        logs, text = model.feed(samples, final)
        calls_ms.append((time.perf_counter() - before) * 1000)
        transcript.append(text)
        if len(logs):
            total += len(logs)
            chunks.append(logs)
            ends.append(total)
            delivered_ms.append(1000 * (start + len(samples)) / RATE if not final
                                else 1000 * len(pcm) / RATE)
    if not chunks:
        raise ValueError("No CTC frames produced")
    probs = np.exp(np.concatenate(chunks))
    np.testing.assert_allclose(probs.sum(axis=1), 1.0, atol=1e-5)
    labels = probs.argmax(axis=1)
    keep = (labels != model.blank) & np.r_[True, labels[1:] != labels[:-1]]
    decoded = "".join(model.tokens[labels[keep]]).strip()
    if decoded != "".join(transcript).strip():
        raise AssertionError("Raw CTC disagrees with GigaAM streaming decoder")
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, probs=probs, tokens=model.tokens, blank=model.blank,
                        ends=ends, delivered_ms=delivered_ms, frame_ms=model.frame_ms)
    return dict(file=output.name, transcript=decoded, audio_s=len(pcm) / RATE,
                compute_ms=round(sum(calls_ms), 3), frames=total, chunks=len(ends),
                first_frames_at_ms=delivered_ms[0], flush_ms=round(calls_ms[-1], 3),
                packet_p95_ms=round(float(np.percentile(calls_ms[:-1], 95)), 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--wav", type=Path)
    source.add_argument("--shot", type=int, choices=range(10))
    source.add_argument("--all", action="store_true", help="Write all ten ruSLUn shots")
    parser.add_argument("--out", type=Path, help="NPZ file, or output directory for --all")
    parser.add_argument("--packet-ms", type=int, default=160)
    parser.add_argument("--context-ms", type=int, choices=(160, 320, 640), default=160)
    parser.add_argument("--threads", type=int, default=3)
    args = parser.parse_args()
    if args.packet_ms < 20 or args.threads < 1:
        parser.error("Use packets of at least 20 ms and at least one thread")
    if args.out and not args.all and args.out.suffix != ".npz":
        parser.error("--out must be a .npz file for a single recording")
    torch.set_num_threads(args.threads)
    model = RussianCTC(args.context_ms)
    if args.wav:
        print(json.dumps(extract(model, mono(args.wav), args.out or ROOT / "probe.npz",
                                 args.packet_ms), ensure_ascii=False))
        return
    import pyarrow.parquet as pq
    shots = pq.read_table(checked("shots.parquet"), columns=["inputs.audio"]).to_pylist()
    indices = range(len(shots)) if args.all else [5 if args.shot is None else args.shot]
    rows = []
    for i in indices:
        data = io.BytesIO(shots[i]["audio"]["bytes"])
        dest = ((args.out or ROOT / "shots") / f"{i}.npz" if args.all
                else args.out or ROOT / "probe.npz")
        row = dict(index=i, **extract(model, mono(data), dest, args.packet_ms))
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    if args.all:
        (dest.parent / "manifest.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
