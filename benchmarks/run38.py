"""Paired tests against the Compact 32 demo and the archived strict predictions."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

from benchmarks.pair38 import Engine, Frozen, DEFAULT, FOLLOWUP, VARIANTS
from tools.check_release import verify_files, fingerprint, score, read

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/exp38"
MENU = read(ROOT / "browser/catalog.json")
LANGS = ("en", "ru")
PANELS = ("holdout", "natural", "transfer", "regression", "validation")
REJECT = {"status": "no_call"}


def transfer(lang):
    """Three previously absent tools share a menu, field roles and command templates."""
    en = lang == "en"
    nouns = ("fan", "heater", "humidifier") if en else ("вентилятор", "обогреватель", "увлажнитель")
    rooms = ("dining room", "studio", "guest suite") if en else ("столовой", "студии", "гостевой комнате")
    tools = MENU[lang].copy()
    for i, noun in enumerate(nouns):
        desc = f"turn on or off the {noun}" if en else f"включить или выключить {noun}"
        props = {"b": dict(type="boolean", description="on or off" if en else "включить или выключить"),
                 "x": dict(type="string", description="room name" if en else "название комнаты")}
        tools.append(dict(name=f"aux{i}", description=desc,
                          parameters=dict(type="object", required=list(props), properties=props)))
    for i, noun in enumerate(nouns):
        for state in (True, False):
            name = f"aux{i}"
            action = ("on" if state else "off") if en else ("включи" if state else "выключи")
            for j, room in enumerate(rooms):
                text = f"turn {action} {noun} in {room}" if en else f"{action} {noun} в {room}"
                alt = f"switch the {room} {noun} {action}" if en else f"в {room} {action} {noun}"
                expected = dict(status="call", tool=name, arguments=dict(x=room, b=state))
                for kind, q, y in (
                    ("direct", text, expected), ("reordered", alt, expected),
                    ("delay", text + (" tomorrow" if en else " завтра"), REJECT),
                    ("both", text + (" and kitchen" if en else " и на кухне"), REJECT),
                    ("cancel", text + (" never mind" if en else " отбой"), REJECT),
                    ("missing", text, REJECT),
                ):
                    menu = [t for t in tools if t["name"] != name] if kind == "missing" else tools
                    yield dict(id=f"{i}-{action}-{j}-{kind}", group=kind, tools=menu, text=q, expected=y)


def cases(panel, lang):
    if panel == "regression":
        for v in range(32, 36):
            rows = import_module(f"benchmarks.novel{v}").cases(lang)
            suffix = "strict" if v < 34 else "prev"
            log = read(ROOT / f"results/exp{v}/{lang}-{suffix}.json")
            if fingerprint(rows) != log["input_hash"]:
                raise ValueError(f"Stale inputs for catalog {v}")
            saved = {r["id"]: r["prediction"] for r in log["results"]}
            for row in rows:
                yield dict(row, id=f"{v}/{row['id']}", archived=saved[row["id"]])
    elif panel == "transfer":
        yield from transfer(lang)
    else:
        if panel in ("holdout", "validation"):
            batch = read(ROOT / ("benchmarks/holdout38.json" if panel == "holdout" else "benchmarks/validation39.json"))
        else:
            from benchmarks import natural38
            batch = natural38.cases(lang)
        for i, row in enumerate(batch):
            if row["lang"] == lang:
                yield dict(row, tools=MENU[lang], id=str(row.get("id", i)))


def measure(panel, lang, rows, frozen):
    variants = (*VARIANTS, FOLLOWUP) if panel in ("holdout", "natural") else ("base", DEFAULT, FOLLOWUP)
    results = [{"id": r["id"], "group": r["group"], "expected": r["expected"], "outputs": {}} for r in rows]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate case key")
    for variant in variants:
        engine = Engine(variant, frozen=frozen)
        sessions = {}
        for case, record in zip(rows, results, strict=True):
            key = fingerprint(case["tools"])
            if key not in sessions:
                sessions[key] = engine.open(lang, case["tools"])
            pred = sessions[key].predict(case["text"])
            if variant == "base" and panel == "regression" and fingerprint(pred) != fingerprint(case["archived"]):
                raise ValueError(f"Demo baseline diverged from strict on {case['id']}")
            record["outputs"][variant] = pred
    summary = {}
    for variant in variants:
        total = Counter()
        for case, record in zip(rows, results, strict=True):
            outputs = record["outputs"]
            base, new = (score(case, outputs[k]) for k in ("base", variant))
            total["positives" if new["positive"] else "negatives"] += 1
            total["exact"] += new["hit"]
            total["false_calls"] += new["false"]
            total["explicit_rejections"] += new["reject"] and not new["positive"]
            total["gains"] += new["hit"] and not base["hit"]
            total["losses"] += base["hit"] and not new["hit"]
            total["new_false"] += new["false"] and not base["false"]
            total["fixed_false"] += base["false"] and not new["false"]
            total["changed"] += fingerprint(outputs["base"]) != fingerprint(outputs[variant])
        summary[variant] = dict(total)
        print(lang, panel, variant, f"{total['exact']}/{total['positives']} exact",
              f"{total['false_calls']}/{total['negatives']} false", f"losses {total['losses']}",
              f"new false {total['new_false']}", f"changed {total['changed']}", flush=True)
    if panel == "regression":
        results = [r for r in results if len({fingerprint(v) for v in r["outputs"].values()}) > 1]
    return dict(inputs=fingerprint(rows), summary=summary, records=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panels", nargs="+", choices=PANELS)
    args = parser.parse_args()
    verify_files()
    OUT.mkdir(exist_ok=True)
    frozen = Frozen()
    for panel in args.panels:
        files = ["benchmarks/pair38.py", "benchmarks/phrasing39.py", "benchmarks/timer_preview.py",
                 "benchmarks/run38.py", "browser/catalog.json"]
        if panel == "validation":
            files.append("benchmarks/validation39.json")
        if panel in ("natural", "holdout"):
            files.append("benchmarks/natural38.py" if panel == "natural" else "benchmarks/holdout38.json")
        report = {"sha256": {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in files}}
        for lang in LANGS:
            report[lang] = measure(panel, lang, list(cases(panel, lang)), frozen)
        (OUT / f"{panel}.json").write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":"))+"\n")


if __name__ == "__main__":
    main()
