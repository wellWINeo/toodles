"""Export the bilingual Compact 30 runtime without opening evaluation data."""
from hashlib import sha256
import json
from pathlib import Path

from benchmarks import bundle24, bundle28


ROOT = Path("results/exp30")
WHOLE = {**bundle28.WHOLE, "benchmarks": bundle28.WHOLE["benchmarks"].replace("pair28", "pair30 scope30")}
PARTS = {**bundle28.PARTS, "benchmarks.pair28": "ROOT score Selector"}


def manifest():
    """Verify Compact 30 and its frozen Compact 28 runtime dependencies."""
    doc = json.loads((ROOT / "frozen.json").read_text())
    prior = bundle28.manifest()
    extra = {f"results/models/choice30/{lang}.npz" for lang in ("en", "ru")}
    if set(doc["sizes"]) != set(prior["sizes"]) | extra or sum(doc["sizes"].values()) != doc["bytes"]:
        raise ValueError("Unexpected Compact 30 runtime manifest")
    for path in prior["sizes"]:
        if doc["hashes"][path] != prior["hashes"][path]:
            raise ValueError(f"{path} differs from Compact 28")
    for path in ("benchmarks/pair30.py", "benchmarks/scope30.py", "results/exp28/frozen.json"):
        if sha256(Path(path).read_bytes()).hexdigest() != doc["hashes"][path]:
            raise ValueError(f"{path} differs from the frozen version")
    return doc


def main():
    doc = manifest()
    entries = bundle24.files(doc, whole=WHOLE, parts=PARTS)
    bundle24.export(doc, entries, ROOT / "compact30.zip", "benchmarks.pair30")


if __name__ == "__main__":
    main()
