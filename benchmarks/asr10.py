"""Replay EN voice commands through Kroko or Kroko drafts + Whisper at endpoint."""
import argparse
from pathlib import Path
import subprocess

from benchmarks.asr8 import OUT as PREVIOUS, Hybrid, Transducer, audio, decode, raw, read, samples, write
from speech.en.fetch import checksum

ROOT = Path(".local/asr10")
OUT = Path("results/asr10")
WHISPER = dict(
    repo="csukuangfj/sherpa-onnx-whisper-small.en",
    rev="d9533f69affd85061aee349af7fea5cb2996dbbe",
    sha256={
        "small.en-encoder.int8.onnx": "8bdac288f369aa94ee2194059238c465ed82ea9d47ee8fa4a8c0a891873e462f",
        "small.en-decoder.int8.onnx": "710ccf890e10f3faa15f51ec346081a2723c9f3adb6e4da81c6573a5a6f877fb",
        "small.en-tokens.txt": "306cd27f03c1a714eca7108e03d66b7dc042abe8c258b44c199a7ed9838dd930",
    },
)


def assets(fetch=False):
    paths = {}
    for file, digest in WHISPER["sha256"].items():
        path = ROOT/file
        if fetch and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            part = ROOT/(file+".part")
            url = f"https://huggingface.co/{WHISPER['repo']}/resolve/{WHISPER['rev']}/{file}"
            subprocess.run(["curl", "-q", "--proto", "=https", "-fsSL", "--retry", "2",
                            "--max-time", "180", "--output", str(part), url], check=True)
            if checksum(part) != digest:
                raise ValueError(f"Bad download: {file}")
            part.replace(path)
        if checksum(path) != digest:
            raise ValueError(f"Unexpected STT asset: {file}")
        paths[file.split("-")[1].split(".")[0]] = str(path)
    return paths


class FinalWhisper(Hybrid):
    def __init__(self, drafter):
        import sherpa_onnx
        self.drafter = drafter
        self.finalizer = sherpa_onnx.OfflineRecognizer.from_whisper(
            **assets(), num_threads=1, provider="cpu", language="en", task="transcribe",
            decoding_method="greedy_search")


def transcribe():
    pcm = audio(samples())["vad"]
    baseline = read(PREVIOUS/"english.json")["records"]["kroko-vad"]
    kroko = Transducer("kroko")
    models = {"kroko": kroko, "whisper": FinalWhisper(kroko)}
    for model in models.values():
        decode(model, raw(Path(".local/en/0.wav")))
    results = {name: {} for name in models}
    for index, record in enumerate(baseline):
        key = record["key"]
        for name in (models if index % 2 == 0 else reversed(models)):
            row = decode(models[name], pcm[key])
            if row["pcm"] != record["pcm"]:
                raise ValueError(f"Changed audio for {key}")
            results[name][key] = row
        if (index+1) % 12 == 0:
            print(index+1, "pairs decoded", flush=True)
    write(ROOT/"transcripts.json", results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("fetch", "transcribe"))
    if parser.parse_args().step == "fetch":
        assets(True)
    else:
        transcribe()
