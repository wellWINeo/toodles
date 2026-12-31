"""Fresh catalog interventions with frozen Compact 32. See docs/protocol37.md."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from tools.check_release import ARCHIVE_SHA256, fingerprint, score, verify_files

OUT = Path(__file__).resolve().parents[1] / "results" / "exp37"
LANGS = ("en", "ru")
ARMS = ("original", "control", "rival", "aligned", "missing")


def rows(name):
    with (OUT / f"{name}.tsv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def schema(row, lang):
    props = {}
    if row["arity"] == "1":
        props["value"] = dict(type="integer", description="Number" if lang == "en" else "Число")
    return dict(name=row["tool"], description=row["description_" + lang],
                parameters=dict(type="object", required=list(props), properties=props))


def menus(target, rival, context):
    """Three distinct control families and three novel substitutes per target."""
    rng = Random("replication37/" + target["tool"])
    families = defaultdict(list)
    for row in context:
        families[row["family"]].append(row)
    outsiders = [r for r in families.pop("outsider") if r["arity"] == target["arity"]]
    rng.shuffle(outsiders)
    controls = [pair for pair in families.values() if pair[0]["arity"] == target["arity"]]
    for pair, outsider in zip(controls, outsiders, strict=True):
        u, v = rng.sample(pair, 2)
        background = rng.sample([p for p in families.values() if p != pair], 3)
        original = [target, rival, u, v, *(s for p in background for s in p)]
        rng.shuffle(original)

        def replace(old):
            return [outsider if item == old else item for item in original]

        # Position control: the control and aligned menus differ in one slot.
        aligned = [u if t == rival else t for t in replace(u)]
        yield dict(original=original, control=replace(u), rival=replace(rival),
                   aligned=aligned, missing=replace(target))


def batches(lang):
    panel, context = rows("panel"), rows("context")
    for i, target in enumerate(panel):
        rival = panel[i ^ 1]
        for draw, variants in enumerate(menus(target, rival, context)):
            tools = {arm: [schema(t, lang) for t in menu] for arm, menu in variants.items()}
            batch = []
            for n, value in enumerate((10, 15, 20), start=1):
                args = dict(value=value) if target["arity"] == "1" else {}
                batch.append(dict(id=f"{target['tool']}/{draw}/{n}", text=target[lang + str(n)],
                                  family=target["family"], arity=int(target["arity"]),
                                  expected=dict(status="call", tool=target["tool"], arguments=args)))
            yield tools, batch


def manifest():
    return dict(release_sha256=ARCHIVE_SHA256,
                files={p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob("*.tsv"))},
                inputs={lang: fingerprint(list(batches(lang))) for lang in LANGS})


def measure(engine, lang):
    for tools, batch in batches(lang):
        sessions = {arm: engine.open(lang, menu) for arm, menu in tools.items()}
        for row in batch:
            record = {"id": row["id"]}
            for arm, session in sessions.items():
                trace = {}
                prediction = session.predict(row["text"], trace=trace)
                top = trace["candidates"][0]["name"] if trace["candidates"] else None
                record[arm] = dict(prediction=prediction, top=top, reason=trace["reason"])
            yield record


def check_inputs():
    if manifest() != json.loads((OUT / "inputs.json").read_text()):
        raise ValueError("Inputs differ from the preregistered manifest")
    verify_files()


def encode(records):
    return "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in records)


def scored(lang, records):
    inputs = ((tools, row) for tools, batch in batches(lang) for row in batch)
    for (tools, row), record in zip(inputs, records, strict=True):
        if record["id"] != row["id"]:
            raise ValueError(f"Expected {row['id']}, got {record['id']}")
        target, draw, phrasing = row["id"].split("/")
        result = dict(family=row["family"], arity=str(row["arity"]), context=draw, phrasing=phrasing)
        for arm, menu in tools.items():
            expected = dict(status="no_call") if arm == "missing" else row["expected"]
            flags = score(dict(expected=expected, tools=menu), record[arm]["prediction"])
            result[arm] = dict(**flags, leads=record[arm]["top"] == target,
                               reason=record[arm]["reason"])
        yield result


def compare(cases, arm):
    """Paired changes relative to the control, retaining the full denominator."""
    losses = [r[arm] for r in cases if r["control"]["hit"] and not r[arm]["hit"]]
    gains = sum(r[arm]["hit"] and not r["control"]["hit"] for r in cases)
    return dict(n=len(cases), control=sum(r["control"]["hit"] for r in cases),
                hits=sum(r[arm]["hit"] for r in cases), losses=len(losses), gains=gains,
                delta_pp=round(100 * (gains - len(losses)) / len(cases), 4),
                lost_to_no_call=sum(v["reject"] for v in losses),
                lost_still_leading=sum(v["leads"] for v in losses),
                lost_leading_below_cutoff=sum(v["leads"] and v["reason"] == "no_call" for v in losses))


def split(cases, field, arm):
    groups = defaultdict(list)
    for row in cases:
        groups[row[field]].append(row)
    return {name: compare(group, arm) for name, group in groups.items()}


def contrast(cases, arm):
    import numpy as np
    families = split(cases, "family", arm)
    if len(families) != 24 or any(f["n"] != 18 for f in families.values()):
        raise ValueError("Expected 24 families of 18 observations")
    delta = np.array([f["gains"] - f["losses"] for f in families.values()])
    sampled = np.random.default_rng(37).integers(24, size=(10000, 24))
    ci = np.percentile(delta[sampled].sum(axis=1) * 100 / len(cases), [2.5, 97.5])
    return dict(**compare(cases, arm), interval_pp=ci.round(4).tolist(),
                worse=int((delta < 0).sum()), same=int((delta == 0).sum()),
                better=int((delta > 0).sum()))


def summarize(lang, records):
    cases = list(scored(lang, records))
    totals = {arm: {flag: sum(r[arm][flag] for r in cases)
                    for flag in ("hit", "reject", "valid", "false")} for arm in ARMS}
    reorders = sum(fingerprint(r["aligned"]["prediction"]) != fingerprint(r["rival"]["prediction"])
                   for r in records)
    return dict(n=len(cases), log_hash=fingerprint(records), totals=totals,
                primary=contrast(cases, "rival"), aligned=contrast(cases, "aligned"),
                reordered_predictions_changed=reorders,
                **{field: split(cases, field, "rival")
                   for field in ("family", "arity", "context", "phrasing")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--predict", action="store_true", help="Check all archived outputs against local MLX")
    mode.add_argument("--generate", action="store_true", help="Produce a fresh run in an empty output location")
    parser.add_argument("--output", type=Path, default=OUT, help="Directory with logs and summary")
    args = parser.parse_args()
    check_inputs()
    engine = None
    if args.generate or args.predict:
        from benchmarks.pair32 import Engine
        engine = Engine(mode="strict")
    if args.generate:
        args.output.mkdir(parents=True, exist_ok=True)
        for name in ("en.jsonl", "ru.jsonl", "summary.json"):
            if (args.output / name).exists():
                parser.error(f"{name} already exists. Choose a new --output directory.")
    report = {}
    for lang in LANGS:
        path = args.output / f"{lang}.jsonl"
        if args.generate:
            path.write_text(encode(measure(engine, lang)), encoding="utf-8")
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        if args.predict:
            for got, old in zip(measure(engine, lang), records, strict=True):
                if fingerprint(got) != fingerprint(old):
                    raise ValueError(f"Prediction mismatch in {lang} {got['id']}")
        report[lang] = summarize(lang, records)
        print(lang, report[lang]["primary"], flush=True)
    path = args.output / "summary.json"
    if args.generate:
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    elif json.loads(path.read_text(encoding="utf-8")) != report:
        raise ValueError("Recomputed statistics differ from the archive")
    print("Both upper endpoints below zero:", all(r["primary"]["interval_pp"][1] < 0 for r in report.values()))


if __name__ == "__main__":
    main()
