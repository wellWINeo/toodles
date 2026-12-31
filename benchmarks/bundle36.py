"""Export the bilingual Compact 36 runtime without opening evaluation data."""
from hashlib import sha256
import json
from pathlib import Path

from benchmarks import bundle24, bundle32


ROOT = Path("results/exp36")
MODULES = ("pair36", "match36")
WHOLE = {**bundle32.WHOLE, "benchmarks": " ".join((bundle32.WHOLE["benchmarks"], *MODULES))}
PARTS = bundle32.PARTS


def manifest():
    """Verify Compact 36 and its frozen Compact 32 runtime dependencies."""
    doc = json.loads((ROOT / "frozen.json").read_text())
    prior = bundle32.manifest()
    extra = {f"results/models/choice36/{lang}.npz" for lang in ("en", "ru")}
    if set(doc["sizes"]) != set(prior["sizes"]) | extra or sum(doc["sizes"].values()) != doc["bytes"]:
        raise ValueError("Unexpected Compact 36 runtime manifest")
    for path in prior["sizes"]:
        if doc["hashes"][path] != prior["hashes"][path]:
            raise ValueError(f"{path} differs from Compact 32")
    paths = [f"benchmarks/{name}.py" for name in MODULES]
    for path in [*paths, "results/exp32/frozen.json"]:
        if sha256(Path(path).read_bytes()).hexdigest() != doc["hashes"][path]:
            raise ValueError(f"{path} differs from the frozen version")
    return doc


def main():
    doc = manifest()
    entries = bundle24.files(doc, whole=WHOLE, parts=PARTS)
    bundle24.export(doc, entries, ROOT / "compact36.zip", "benchmarks.pair36")


if __name__ == "__main__":
    main()
