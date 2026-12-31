"""Export the bilingual Compact 28 runtime without opening evaluation data."""
from hashlib import sha256
import json
from pathlib import Path

from benchmarks import bundle24, bundle26


ROOT = Path("results/exp28")
WHOLE = {**bundle26.WHOLE, "benchmarks": bundle26.WHOLE["benchmarks"].replace("pair26", "pair28")}
PARTS = {**bundle26.PARTS, "benchmarks.pair26": "ROOT adjust Selector"}


def manifest():
    """Verify Compact 28 and its frozen Compact 26 runtime dependencies."""
    doc = json.loads((ROOT / "frozen.json").read_text())
    prior = bundle26.manifest()
    extra = {f"results/models/choice28/{lang}.npz" for lang in ("en", "ru")}
    if set(doc["sizes"]) != set(prior["sizes"]) | extra or sum(doc["sizes"].values()) != doc["bytes"]:
        raise ValueError("Unexpected Compact 28 runtime manifest")
    for path in prior["sizes"]:
        if doc["hashes"][path] != prior["hashes"][path]:
            raise ValueError(f"{path} differs from Compact 26")
    for path in ("benchmarks/pair28.py", "results/exp26/frozen.json"):
        if sha256(Path(path).read_bytes()).hexdigest() != doc["hashes"][path]:
            raise ValueError(f"{path} differs from the frozen version")
    return doc


def main():
    doc = manifest()
    entries = bundle24.files(doc, whole=WHOLE, parts=PARTS)
    bundle24.export(doc, entries, ROOT / "compact28.zip", "benchmarks.pair28")


if __name__ == "__main__":
    main()
