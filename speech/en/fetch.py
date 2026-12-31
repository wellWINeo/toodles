"""Fetch fixed Zipformer and optional SLURP test assets. No dataset code runs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.parse import urlparse


ROOT = Path(".local/en")
REV = "915f407a34fe1a92b8346426b1a03ecdf9937cb4"
BASE = "https://huggingface.co/csukuangfj/icefall-asr-librispeech-streaming-zipformer-small-2024-03-18"
FILES = {
    "exp-ctc-rnnt-small/ctc-epoch-30-avg-3-chunk-16-left-128.onnx":
        "55929f01f13450dac534b3f48ba0c0c1d9f5039af2b4d39e1d811bf103e275ae",
    "data/lang_bpe_500/tokens.txt": "49e3c2646595fd907228b3c6787069658f67b17377c60aeb8619c4551b2316fb",
    "test_wavs/0.wav": "6bc58a4efdf20daac252b6b1502632601a71efe0308f6757dc1eda34891a7e4f",
    "test_wavs/1.wav": "5143a6ba93c4b274e2c4ac22deb75c2c48936c853f0519add1de828b6c79cc5a",
    "test_wavs/trans.txt": "b9ac44e7b794abb1a2d5faf0005e98a665971e7ac2ed15435832cc34edaa9100",
}
SERVER = "datasets-server.huggingface.co"
DATA_REV = "6ee060bbac668abfd2f32d8fefb980d1699c32b5"


def fetch(url, dest=None):
    cmd = ["curl", "-fsSL", "--proto", "=https", "--retry", "2", "--max-time", "120"]
    if dest is not None:
        cmd += ["-o", str(dest)]
    return subprocess.check_output(cmd + [url])


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def assets():
    ROOT.mkdir(exist_ok=True, parents=True)
    for path, digest in FILES.items():
        dest = ROOT / Path(path).name
        if not dest.exists():
            tmp = dest.with_suffix(dest.suffix + ".part")
            fetch(f"{BASE}/resolve/{REV}/{path}", tmp)
            if checksum(tmp) != digest:
                raise ValueError(f"Bad download: {path}")
            tmp.replace(dest)
        if checksum(dest) != digest:
            raise ValueError(f"Check local file {dest}")


def slurp():
    commands = json.loads(Path(__file__).with_name("commands.json").read_text())
    for stem, command in commands.items():
        row = int(stem.removeprefix("slurp-"))
        expected = command["slurp_id"]
        flac = ROOT / f"slurp-{row}.flac"
        wav = flac.with_suffix(".wav")
        if not flac.exists():
            url = (f"https://{SERVER}/rows?dataset=marcel-gohsen%2Fslurp"
                   f"&config=default&split=test&offset={row}&length=1")
            sample = json.loads(fetch(url))["rows"][0]["row"]
            audio_url = sample["audio"][0]["src"]
            parsed = urlparse(audio_url)
            if (sample["id"] != expected or parsed.hostname != SERVER
                    or f"/{DATA_REV}/--/default/test/{row}/audio/" not in parsed.path):
                raise ValueError(f"Unexpected SLURP source at row {row}")
            tmp = flac.with_suffix(".part")
            fetch(audio_url, tmp)
            if checksum(tmp) != command["sha256"]:
                raise ValueError(f"Bad download: SLURP row {row}")
            tmp.replace(flac)
        if checksum(flac) != command["sha256"]:
            raise ValueError(f"Check local file {flac}")
        if not wav.exists():
            subprocess.run(["flac", "--silent", "--decode", "-o", str(wav), str(flac)], check=True)
        print(row, expected, command["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slurp", action="store_true", help="Download CC BY-NC 4.0 command audio")
    args = parser.parse_args()
    assets()
    if args.slurp:
        slurp()
