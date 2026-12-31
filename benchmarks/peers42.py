"""Frozen English comparisons. Run each inference library in its own process."""
import argparse
from collections import Counter
from copy import deepcopy
from importlib import import_module
import json
from pathlib import Path
import re

from benchmarks.compare8 import assess, digest, metrics, runner, save
from tools.check_release import fingerprint, read, score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/exp42"
FRESH = ROOT / "benchmarks/fresh42.json"
LOCK = OUT / "inputs.json"
PANELS = ("holdout", "validation", "natural", "transfer", "fresh")
STANDARD = ("tact", "base", "v39")
REJECT = {"status": "no_call"}


def _tool(item):
    props = {key: {"type": kind, "description": label} for key, (kind, label) in item["fields"].items()}
    return dict(name=item["name"], description=item["description"],
                parameters=dict(type="object", properties=props, required=list(props)))


def fresh():
    """Each positive is paired with its own missing tool and one extra negative."""
    for bank in read(FRESH):
        menu = [_tool(item) for item in bank["items"]]
        for j, item in enumerate(bank["items"]):
            name = item["name"]
            for i, (text, args) in enumerate(item["commands"]):
                # Rotate all tools together to vary the target's position.
                tools = menu[i:] + menu[:i]
                missing = [t for t in tools if t["name"] != name]
                y = dict(status="call", tool=name, arguments=args)
                if i < 2:
                    extra = ("near", item["unsupported"][i])
                elif i == 2:
                    extra = ("cancel", text + " Actually, forget it.")
                else:
                    extra = ("prohibit", "Do not carry out this request: " + text)
                for group, query, catalog, expected in (
                    ("call", text, tools, y), ("missing", text, missing, REJECT),
                    (*extra, tools, REJECT),
                ):
                    yield dict(id=f"{bank['catalog']}/{j}/{i}/{group}", group=group, target=name,
                               text=query, tools=catalog, expected=expected)


def cases(panel):
    if panel not in PANELS:
        raise ValueError(f"Unknown panel {panel}")
    if panel == "fresh":
        return list(fresh())
    from benchmarks.run38 import cases as prior_cases
    return list(prior_cases(panel, "en"))


def manifest(rows):
    from toodles.data import LENGTH, words
    from toodles.infer3 import validate_tools
    if len(set(r["id"] for r in rows)) != len(rows):
        raise ValueError("Duplicate case key")
    for row in rows:
        validate_tools(row["tools"])
        if not 0 < len(words(row["text"])) <= LENGTH:
            raise ValueError(f"Invalid length {row['id']}")
        if row["expected"]["status"] != "no_call" and not score(row, row["expected"])["hit"]:
            raise ValueError(f"Invalid target {row['id']}")
    return dict(n=len(rows), calls=sum(r["expected"]["status"] == "call" for r in rows),
                groups=dict(Counter(r["group"] for r in rows)), input_hash=fingerprint(rows),
                ordered_hash=digest_ordered(rows))


def digest_ordered(value):
    """Preserve property ordering, which affects TACT's original serializer."""
    from hashlib import sha256
    return sha256(json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def freeze():
    if LOCK.exists():
        raise FileExistsError("Inputs already frozen. Use check instead.")
    data = {panel: manifest(cases(panel)) for panel in PANELS}
    source = {"fresh": digest(FRESH), "catalog": digest(ROOT / "browser/catalog.json")}
    save(LOCK, dict(language="en", sources=source, panels=data))


def verified(panel):
    rows = cases(panel)
    lock = read(LOCK)
    if manifest(rows) != lock["panels"][panel]:
        raise ValueError(f"Input mismatch for {panel}")
    return rows


def summarize(rows, records):
    """Schema-valid proposals and explicit refusals are separate outcomes."""
    if [r["id"] for r in records] != [r["id"] for r in rows]:
        raise ValueError("Prediction IDs are incomplete or out of order")
    scored = []
    for case, record in zip(rows, records, strict=True):
        pred = record["prediction"]
        flags = assess(case, pred)
        for key, value in score(case, pred).items():
            if flags[key] != value:
                raise ValueError(f"Scorers disagree on {case['id']}")
        scored.append(flags)
    index = {r["id"]: flags for r, flags in zip(rows, scored, strict=True)}
    paired = [r["id"].removesuffix("/missing") for r in rows if r["id"].endswith("/missing")]
    result = metrics(scored)
    if paired:
        result.update(pairs=len(paired), both=sum(index[f"{p}/call"]["hit"] and index[f"{p}/missing"]["reject"]
                                                 for p in paired))
    result["by_group"] = {
        group: metrics([flags for row, flags in zip(rows, scored, strict=True) if row["group"] == group])
        for group in sorted({r["group"] for r in rows})
    }
    return result


def evaluate(panel, bind):
    """bind('en', tools) returns predict(text) or a session with .predict(text)."""
    rows = verified(panel)
    predictors, records = {}, []
    for case in rows:
        key = digest_ordered(case["tools"])
        if key not in predictors:
            session = bind("en", deepcopy(case["tools"]))
            predictors[key] = getattr(session, "predict", session)
        prediction = deepcopy(predictors[key](case["text"]))
        records.append(dict(id=case["id"], prediction=prediction))
    return dict(input_hash=fingerprint(rows), ordered_hash=digest_ordered(rows),
                summary=summarize(rows, records), results=records)


def builtin(name):
    if name == "tact":
        bind, meta = runner("tact")
        from importlib.metadata import version
        meta.update({pkg: version(pkg) for pkg in ("sentencepiece", "safetensors", "numpy")})
        return bind, meta
    from benchmarks.pair38 import Engine
    from tools.check_release import verify_files, ARCHIVE_SHA256
    verify_files()
    model = Engine(name)
    paths = ["pair38.py", "phrasing39.py", "timer_preview.py"]
    return model.open, dict(release_sha256=ARCHIVE_SHA256, variant=name, bytes=1_932_027,
                            adapters={f: digest(ROOT / "benchmarks" / f) for f in paths})


def run(name, bind, meta, panels):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name) or name in {"inputs", "diagnostic"}:
        raise ValueError("Unsafe output name")
    report = {"meta": meta, "panels": {}}
    for panel in panels:
        report["panels"][panel] = result = evaluate(panel, bind)
        s = result["summary"]
        print(name, panel, f"{s['hits']}/{s['calls']} exact, {s['neg_false']}/{s['negatives']} false, "
              f"{s['neg_reject']} explicit refusals, {s.get('both', '-')} correct pairs", flush=True)
    save(OUT / f"{name}.json", report)
    return report


def diagnose():
    """Post-hoc ranking diagnostic on the original fresh panel, with no refit."""
    rows = verified("fresh")
    bind, meta = builtin("v39")
    logs = {k: read(OUT / f"{k}.json")["panels"]["fresh"] for k in ("v39", "tact")}
    for data in logs.values():
        if (data["ordered_hash"] != digest_ordered(rows) or
                summarize(rows, data["results"]) != data["summary"]):
            raise ValueError("Unmatched predictions")
    counts, reasons = Counter(), Counter()
    diagnostics = []
    for i, row in enumerate(rows):
        if row["group"] != "call":
            continue
        trace = {}
        got = bind("en", row["tools"]).predict(row["text"], trace=trace)
        if fingerprint(got) != fingerprint(logs["v39"]["results"][i]["prediction"]):
            raise ValueError(f"Changed result for {row['id']}")
        v39 = score(row, got)["hit"]
        tact = score(row, logs["tact"]["results"][i]["prediction"])["hit"]
        outcome = ("both" if tact else "only_v39") if v39 else ("only_tact" if tact else "neither")
        counts[outcome] += 1
        top, runner_up = trace["candidates"][:2]
        leads = top["name"] == row["target"] and top["score"] > runner_up["score"]
        if outcome == "only_tact":
            reasons[(trace["reason"] + "/" + got["status"]) if leads else "not_leading"] += 1
        diagnostics.append(dict(id=row["id"], outcome=outcome, status=got["status"],
                                reason=trace["reason"], leads=leads, score=top["score"],
                                runner_up=runner_up["score"], threshold=trace["threshold"]))
    save(OUT / "diagnostic.json", dict(ordered_hash=digest_ordered(rows), meta=meta,
                                       counts=counts, only_tact=reasons, results=diagnostics))
    print(counts, reasons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("freeze", "check", "run", "diagnose"))
    parser.add_argument("--panels", nargs="+", choices=PANELS, default=PANELS)
    parser.add_argument("--name", help="tact, base, v39 or an external adapter's output name")
    parser.add_argument("--adapter", help="module:bind for a separate, local implementation")
    args = parser.parse_args()
    if args.op == "freeze":
        freeze()
        return
    if args.op == "diagnose":
        diagnose()
        return
    if args.op == "check":
        for panel in args.panels:
            print(panel, manifest(verified(panel)))
        return
    if not args.name:
        parser.error("--name is required for run")
    if args.adapter:
        if args.name in STANDARD:
            parser.error("Choose a distinct name for an external model")
        mod, fn = args.adapter.split(":", 1)
        module = import_module(mod)
        bind = getattr(module, fn)
        meta = dict(adapter=args.adapter, sha256=digest(Path(module.__file__)))
    elif args.name in STANDARD:
        bind, meta = builtin(args.name)
    else:
        parser.error("Use --adapter module:bind for custom models")
    run(args.name, bind, meta, args.panels)


if __name__ == "__main__":
    main()
