"""Render the first supported request per action using only macOS system voices.

Run from the repository root with python -B -m benchmarks.spoken11.
The first run publishes the WAVs and manifest together. Later runs verify the
same audio rather than silently rendering a different voice after an OS update.
"""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory
import wave

from benchmarks.novel11 import cases, catalog

OUT = Path(".local/spoken11")
MANIFEST = OUT / "manifest.json"
VOICES = {"ru": "Milena", "en": "Samantha"}
WPM = 165
RATE = 16000


def select_devices():
    """CLI-only switch to a separate, isolated set of synthetic clips."""
    global OUT, MANIFEST, cases, catalog
    from benchmarks import novel12
    OUT = Path(".local/spoken12")
    MANIFEST = OUT/"manifest.json"
    cases,catalog = novel12.cases,novel12.catalog


def sources():
    """Keep (lang, id) aligned with the text experiment, including menu order."""
    for lang, voice in VOICES.items():
        rows = cases(lang)
        for tool in catalog(lang):
            row = next(r for r in rows if r["target"] == tool["name"] and r["group"] == "call")
            yield dict(lang=lang, id=row["id"], source=row["text"], voice=voice,
                       wav=str(OUT / lang / (row["id"] + ".wav")))


def pcm(path):
    with wave.open(str(path), "rb") as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getcomptype()) != (RATE, 1, 2, "NONE"):
            raise ValueError(f"Expected 16 kHz mono PCM16: {path}")
        n = f.getnframes()
        raw = f.readframes(n)
    if not RATE // 4 <= n <= RATE * 20 or len(raw) != 2 * n or len(set(raw)) < 32:
        raise ValueError(f"Empty, truncated, silent or out-of-range speech from macOS say: {path}")
    return raw


def describe(path):
    raw = pcm(path)
    return dict(frames=len(raw) // 2, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                pcm_sha256=hashlib.sha256(raw).hexdigest())


def render(row, path):
    """Retain the complete synthesized waveform, without VAD or normalization."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        aiff, wav = Path(tmp) / "voice.aiff", Path(tmp) / "converted.wav"
        subprocess.run(["/usr/bin/say", "-v", row["voice"], "-r", str(WPM),
                        "-o", aiff, row["source"]], check=True, timeout=30)
        subprocess.run(["/usr/bin/afconvert", "-f", "WAVE", "-d", f"LEI16@{RATE}", "-c", "1",
                        aiff, wav], check=True, timeout=30)
        # A standard WAV header avoids OS-specific padding and metadata.
        raw = pcm(wav)
        with wave.open(str(path), "wb") as f:
            f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            f.writeframes(raw)


def load():
    """Verify sources, format and both checksums before returning the items."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["wpm"] != WPM or manifest["sample_rate"] != RATE:
        raise ValueError("Unexpected synthesis settings")
    seen = set()
    for row, expected in zip(manifest["items"], sources(), strict=True):
        if row != {**expected, **describe(Path(expected["wav"]))} or row["pcm_sha256"] in seen:
            raise ValueError("Mismatched or duplicate audio in spoken11")
        seen.add(row["pcm_sha256"])
    return manifest["items"]


def main():
    if not OUT.exists():
        OUT.parent.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=OUT.parent) as tmp:
            staged = Path(tmp) / OUT.name
            items = []
            for row in sources():
                path = staged / Path(row["wav"]).relative_to(OUT)
                render(row, path)
                items.append({**row, **describe(path)})
            manifest = dict(source="macOS say + afconvert", macos=platform.mac_ver()[0],
                            sample_rate=RATE, wpm=WPM, items=items)
            (staged / MANIFEST.name).write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            staged.rename(OUT)
    rows = load()
    for lang, voice in VOICES.items():
        frames = [r["frames"] for r in rows if r["lang"] == lang]
        print(f"{lang} {voice}: {len(frames)} verified clips, {sum(frames) / RATE:.3f} s")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--devices",action="store_true")
    if parser.parse_args().devices:
        select_devices()
    main()
