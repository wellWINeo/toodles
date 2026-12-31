"""English route-only baseline on the frozen exp42 panels.

Run python -m benchmarks.kmini43 --fetch once to download the pinned C sources
and INT8 weights. Subsequent runs need only a local C compiler and the cache.
KMINI sees the verbatim request and ordered tool descriptions. Its native act
flag gates the best option. No argument generation or validation is involved.
"""
import argparse
import json
from pathlib import Path
import re
import struct
import subprocess
from urllib.request import urlopen

from benchmarks.compare8 import digest, save
from benchmarks.peers42 import PANELS, digest_ordered, verified
from tools.check_release import fingerprint

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".local/kmini43"
OUT = ROOT / "results/exp43/kmini.json"
RUNTIME = "1aab2ea832f5d99a0c580dada5f6ed5b1057d00b"
WEIGHTS = "5bb55957a108ea7e57bbf390489d15f4953d2b76"
MODEL = "Arkazzae/KMINI-2.4M"
BIN = "kmini1.bin"
SHA256 = {
    "host.c": "fc0f6572721ceb359867975b31a348da7c96d0cafd980158987d0cf0008603fa",
    "kmini.c": "a4ce8cfcc94c17a35daa5b48474c95a090be0629143fc7cf38c7f8dc2a09e016",
    "kmini.h": "f006ee609c1376883e91cc0c33ee68ea7132f98364840d9bb3aa95c532c6e0ee",
    BIN: "bfa6720c6f5c29d0b5eed6df822804adea481303a696822587ade4bbe53e4c1c",
}
BUILD = ["cc", "-O2", "-o", "kmini", "host.c", "kmini.c", "-lm"]
WORD = re.compile(r"[a-zA-Z0-9]+(?:['’][a-zA-Z]+)?")


def build(fetch):
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, checksum in SHA256.items():
        path = CACHE / name
        if fetch and not path.exists():
            base = (f"https://huggingface.co/{MODEL}/resolve/{WEIGHTS}/" if name == BIN else
                    f"https://raw.githubusercontent.com/Arkazzae/KMINI/{RUNTIME}/models/kmini-2.4m/runtime/")
            with urlopen(base + name, timeout=90) as response:
                data = response.read()
            temp = path.with_suffix(".part")
            temp.write_bytes(data)
            if digest(temp) != checksum:
                raise ValueError(f"Bad download: {name}")
            temp.replace(path)
        if not path.exists():
            raise FileNotFoundError(f"Missing {path}. Run with --fetch first.")
        if digest(path) != checksum:
            raise ValueError(f"Unexpected SHA-256 for {path}")
    subprocess.run(BUILD, cwd=CACHE, check=True)


def predict(lines):
    run = subprocess.run([CACHE / "kmini", BIN], cwd=CACHE, check=True,
                         input="".join(lines), encoding="utf-8", capture_output=True)
    return [json.loads(line) for line in run.stdout.splitlines()]


def request(row):
    fields = [row["text"], *(t["description"] for t in row["tools"])]
    line = "|".join(fields) + "\n"
    if any(re.search(r"[|\r\n\x00]", s) for s in fields) or len(line.encode()) >= 8192:
        raise ValueError(f"Cannot represent {row['id']} in host.c's line protocol")
    return line


def summarize(rows, results):
    paired = list(zip(rows, results, strict=True))
    pos = [(r["expected"]["tool"], p) for r, p in paired if r["expected"]["status"] == "call"]
    neg = [p for r, p in paired if r["expected"]["status"] == "no_call"]
    return dict(n=len(rows), calls=len(pos), negatives=len(neg),
                rank1=sum(p["best"] == name for name, p in pos),
                selected=sum(p["act"] and p["best"] == name for name, p in pos),
                pos_reject=sum(not p["act"] for _, p in pos),
                neg_attempt=sum(p["act"] for p in neg),
                neg_reject=sum(not p["act"] for p in neg))


def grouped(rows, predictions):
    stats = summarize(rows, predictions)
    stats["by_group"] = {}
    for group in sorted({r["group"] for r in rows}):
        idx = [i for i, r in enumerate(rows) if r["group"] == group]
        stats["by_group"][group] = summarize([rows[i] for i in idx], [predictions[i] for i in idx])
    return stats


def evaluate(rows):
    results = []
    for row, output in zip(rows, predict(map(request, rows)), strict=True):
        if "error" in output or len(output["probs"]) != len(row["tools"]):
            raise ValueError(f"Failed on {row['id']}: {output}")
        best = output["best"]
        results.append(dict(id=row["id"], best=row["tools"][best]["name"], act=bool(output["act"]),
                            p_best=output["probs"][best], p_none=output["none"]))
    # Reflect the limits of the original C tokenizer. Input strings are unmodified.
    labels = [t["description"] for r in rows for t in r["tools"]]
    limits = dict(requests_truncated=sum(len(WORD.findall(r["text"])) > 24 for r in rows),
                  label_occurrences=len(labels),
                  label_occurrences_truncated=sum(len(WORD.findall(s)) > 8 for s in labels),
                  distinct_truncated=sorted({s for s in labels if len(WORD.findall(s)) > 8}))
    return dict(input_hash=fingerprint(rows), ordered_hash=digest_ordered(rows),
                limits=limits, summary=grouped(rows, results), results=results)


def prepare(fetch=False):
    build(fetch)
    # Smoke test from the model card, using host.c's line protocol.
    example = ("turn the heating down a bit|Lower the temperature|Raise the temperature|"
               "Turn on the lights|Set a timer\n")
    result, = predict([example])
    if result["best"] != 0 or not result["act"] or abs(result["probs"][0] - 0.835922) > 0.001:
        raise ValueError(f"Unexpected KMINI self-test: {result}")
    weights = (CACHE / BIN).read_bytes()
    return dict(model=MODEL, bytes=len(weights), runtime_revision=RUNTIME,
                weights_revision=WEIGHTS, sha256=SHA256, build=BUILD,
                compiler=subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
                threshold=struct.unpack_from("<f", weights, 60)[0], language="en",
                input="request | tool.description in catalog order, native 24/8 word limits",
                scope="Routing only. rank1 ignores abstention. selected and neg_attempt require native act.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned inputs")
    args = parser.parse_args()
    meta = prepare(args.fetch)
    panels = {}
    for panel in PANELS:
        panels[panel] = evaluate(verified(panel))
        s = panels[panel]["summary"]
        print(panel, f"rank1 {s['rank1']}/{s['calls']}, selected {s['selected']}/{s['calls']}, "
              f"negative routes {s['neg_attempt']}/{s['negatives']}")
    save(OUT, dict(meta=meta, panels=panels))


if __name__ == "__main__":
    main()
