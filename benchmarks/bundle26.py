"""Export the bilingual Compact 26 runtime without loading evaluation data."""
from hashlib import sha256
import json
from pathlib import Path

from benchmarks import bundle24


ROOT = Path("results/exp26")
WHOLE = {**bundle24.WHOLE, "benchmarks": bundle24.WHOLE["benchmarks"].replace("pair24", "pair26")}
PARTS = {**bundle24.PARTS, "benchmarks.pair22": "penalties", "benchmarks.pair24": "evidence"}


def manifest():
    """Verify the runtime portion of the freeze, excluding training and evaluation."""
    doc = json.loads((ROOT / "frozen.json").read_text())
    expected = {f"results/models/{group}/{lang}.{suffix}"
                for group, suffix in (("choice26", "npz"), ("small20", "xz"),
                                      ("slots20", "npz"), ("relation20", "xz"))
                for lang in ("en", "ru")}
    if set(doc["sizes"]) != expected or sum(doc["sizes"].values()) != doc["bytes"]:
        raise ValueError("Unexpected Compact 26 runtime manifest")
    for path in ("benchmarks/pair26.py", "results/exp24/frozen.json"):
        if sha256(Path(path).read_bytes()).hexdigest() != doc["hashes"][path]:
            raise ValueError(f"{path} differs from the frozen version")
    # bundle24.files checks the size and SHA-256 of every included weight file.
    return doc


def main():
    doc = manifest()
    entries = bundle24.files(doc, whole=WHOLE, parts=PARTS)
    bundle24.export(doc, entries, ROOT / "compact26.zip", "benchmarks.pair26")


if __name__ == "__main__":
    main()
