"""Verify Compact 32 release files and rescore saved outputs with Python 3.10+."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
ARCHIVE = RESULTS / "exp32/compact32.zip"
ARCHIVE_SHA256 = "514437fde0ad1f5924db0e83f5a7abc45e626c6e376c7ba5b01982beadf02d96"

# Exact calls, false calls and correct pairs in docs/benchmarks.md.
REFERENCE = {
    "en": {"15": (197, 93, 184), "32": (225, 54, 220), "TACT": (219, 816, 3)},
    "ru": {"15": (239, 111, 221), "32": (266, 56, 253)},
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(value):
    # Match the original input serialization. JSON distinguishes true from 1.
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected!r}, got {actual!r}")


def verify_files():
    frozen = read(RESULTS / "exp32/frozen.json")
    check(sha256(ARCHIVE.read_bytes()).hexdigest(), ARCHIVE_SHA256, ARCHIVE.name)
    with ZipFile(ARCHIVE) as archive:
        files = [p for p in archive.namelist() if p.startswith("results/models/")]
        check(len(files), 14, "model file count")
        check(sorted(files), sorted(frozen["sizes"]), "model paths")
        check(sum(m.file_size for m in archive.infolist()), 2_201_293, "unpacked bytes")
        for path in files:
            data = (ROOT / path).read_bytes()
            check(len(data), frozen["sizes"][path], path)
            check(sha256(data).hexdigest(), frozen["hashes"][path], path)
            check(sha256(archive.read(path)).hexdigest(), frozen["hashes"][path], f"ZIP {path}")
    check(sum(frozen["sizes"].values()), frozen["bytes"], "manifest total")
    check(frozen["bytes"], 1_932_027, "model bytes")
    print("Verified 14 model files, 1,932,027 bytes and Compact 32 ZIP.")


def score(row, prediction):
    """Independently recompute the primary metrics from benchmarks/compare8.py."""
    schemas = {tool["name"]: tool["parameters"]["properties"] for tool in row["tools"]}
    types = {"integer": int, "boolean": bool, "string": str}

    def valid(name, args):
        props = schemas.get(name)
        return (props is not None and isinstance(args, dict) and args.keys() == props.keys()
                and all(type(args[key]) is types[prop["type"]] for key, prop in props.items()))

    def normalize(args):
        return {k: " ".join(v.split()).casefold() if isinstance(v, str) else v
                for k, v in args.items()}

    expected = row["expected"]
    positive = expected["status"] == "call"
    status = prediction["status"]
    if status == "call":
        name, args = prediction["tool"], prediction["arguments"]
        offered = valid(name, args)
        hit = (positive and offered and name == expected["tool"]
               and normalize(args) == normalize(expected["arguments"]))
    else:
        offered = any(valid(c["name"], c.get("arguments")) for c in prediction.get("calls", []))
        hit = False
    return dict(positive=positive, valid=offered, hit=hit, false=offered and not positive,
                reject=status == "no_call")


def rescore(path, rows, lang, engine=None):
    log = read(path)
    check(log["input_hash"], fingerprint(rows), f"{path} inputs")
    by_id = {r["id"]: r for r in log["results"]}
    check(len(by_id), len(log["results"]), f"{path} unique IDs")
    check(sorted(by_id), sorted(r["id"] for r in rows), f"{path} IDs")
    sessions = {}
    counts = Counter()
    errors = Counter()
    for row in rows:
        key = row["id"]
        saved = by_id[key]
        prediction = saved["prediction"]
        flags = score(row, prediction)
        for field, value in flags.items():
            check(saved[field], value, f"{path} {key} {field}")
        if engine is not None:
            menu = fingerprint(row["tools"])
            if menu not in sessions:
                sessions[menu] = engine.open(lang, row["tools"])
            got = sessions[menu].predict(row["text"])
            check(fingerprint(got), fingerprint(prediction), f"{path} {key} prediction")
        counts["hits"] += flags["hit"]
        counts["neg_false"] += flags["false"]
        counts["calls" if flags["positive"] else "negatives"] += 1
        if flags["hit"]:
            missing = by_id[key.removesuffix("-call") + "-missing"]
            counts["both"] += missing["prediction"]["status"] == "no_call"
        if flags["false"]:
            errors[row["group"]] += 1
        counts["valid"] += flags["valid"]
        counts["declined"] += flags["positive"] and flags["reject"]
    for field in ("hits", "neg_false", "calls", "negatives", "both"):
        check(log["summary"][field], counts[field], f"{path} {field}")
    return counts, errors


def verify_metrics(lang, engine):
    report = read(RESULTS / "exp34/repeat.json")["all"][lang]
    totals = {model: Counter() for model in REFERENCE[lang]}
    false_by_group = Counter()
    inputs = []
    for version in range(32, 36):
        rows = import_module(f"benchmarks.novel{version}").cases(lang)
        inputs.extend(rows)
        files = {"15": f"{lang}-baseline", "32": f"{lang}-strict" if version < 34 else f"{lang}-prev",
                 "TACT": "tact-en"}
        for model in totals:
            path = RESULTS / f"exp{version}" / f"{files[model]}.json"
            counts, errors = rescore(path, rows, lang, engine if model == "32" else None)
            totals[model].update(counts)
            if model == "32":
                false_by_group.update(errors)
        if engine is not None:
            print(f"{lang} catalog {version} matched {len(rows)} Compact 32 predictions.", flush=True)
    check(fingerprint(inputs), report["inputs"], f"{lang} combined inputs")
    for model, counts in totals.items():
        label = f"{lang} {model}"
        check((counts["calls"], counts["negatives"]), (512, 896), label)
        for field in ("calls", "negatives", "hits", "neg_false", "both"):
            check(counts[field], report["stats"][model][field], f"{label} {field}")
        metrics = counts["hits"], counts["neg_false"], counts["both"]
        check(metrics, REFERENCE[lang][model], label)
        print(f"{label:8}  {metrics[0]:3}/512 exact   {metrics[1]:3}/896 false   {metrics[2]:3}/512 pairs")

    review = read(RESULTS / "exp36/review.json")[lang]
    breakdown = review["original_breakdown"]
    counts = totals["32"]
    check(dict(false_by_group), breakdown["false_by_group"], f"{lang} false calls by group")
    check(counts["valid"], breakdown["valid_proposals"], f"{lang} valid proposals")
    wrong = counts["valid"] - counts["hits"] - counts["neg_false"]
    check(wrong, breakdown["wrong_valid_on_positive"], f"{lang} supported but incorrect")
    check(counts["declined"], review["totals"]["original"]["no_call"], f"{lang} supported but declined")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predict", action="store_true", help="Rerun Compact 32 with MLX and compare every prediction.")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Catalog generation requires Python 3.10 or later.")
    sys.path.insert(0, str(ROOT))
    verify_files()
    engine = None
    if args.predict:
        from benchmarks.pair32 import Engine
        engine = Engine()
    for lang in REFERENCE:
        verify_metrics(lang, engine)


if __name__ == "__main__":
    main()
