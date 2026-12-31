"""Export the bilingual Compact 34 runtime without opening evaluation data."""
from hashlib import sha256
import json
from pathlib import Path

from benchmarks import bundle24, bundle30


ROOT = Path("results/exp34")
MODULES = ("pair34", "roles34", "actions32", "slots32")
WHOLE = {**bundle30.WHOLE, "benchmarks": " ".join((bundle30.WHOLE["benchmarks"], *MODULES))}
PARTS = bundle30.PARTS


def manifest():
    """Verify Compact 34 and its frozen Compact 30 runtime dependencies."""
    doc = json.loads((ROOT / "frozen.json").read_text())
    prior = bundle30.manifest()
    extra = {f"results/models/choice34/{lang}.npz" for lang in ("en", "ru")}
    if set(doc["sizes"]) != set(prior["sizes"]) | extra or sum(doc["sizes"].values()) != doc["bytes"]:
        raise ValueError("Unexpected Compact 34 runtime manifest")
    for path in prior["sizes"]:
        if doc["hashes"][path] != prior["hashes"][path]:
            raise ValueError(f"{path} differs from Compact 30")
    paths = [f"benchmarks/{name}.py" for name in MODULES]
    for path in [*paths, "results/exp30/frozen.json"]:
        if sha256(Path(path).read_bytes()).hexdigest() != doc["hashes"][path]:
            raise ValueError(f"{path} differs from the frozen version")
    return doc


def main():
    doc = manifest()
    entries = bundle24.files(doc, whole=WHOLE, parts=PARTS)
    bundle24.export(doc, entries, ROOT / "compact34.zip", "benchmarks.pair34")


if __name__ == "__main__":
    main()
