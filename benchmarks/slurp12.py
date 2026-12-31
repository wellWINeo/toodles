"""Pair original TACT with Compact 12.1 on the final real-voice EN hypotheses."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from benchmarks.asr8 import read
from benchmarks.compare8 import assess, digest, metrics, runner, save
from benchmarks.verify_en6 import ROOT as PLAN_DIR, OUT as PLAN_RESULT

OUT = Path("results/exp12")
LIVE = OUT/"live-fixed.json"
FULL = Path("results/exp10/giga.json")


def fingerprint(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def inputs(full=False):
    frozen = read(LIVE)
    if frozen["backends"]["en"] != "gigaam":
        raise ValueError("Expected GigaAM EN")
    menu = frozen["catalogs"]["en-default"]
    plan = PLAN_DIR/"plan.json"
    if digest(plan) != read(PLAN_RESULT)["selection_sha256"]:
        raise ValueError("Unexpected EN plan")
    source = {str(r["uid"]):r for r in read(plan)}
    final = read(Path(".local/giga10/640.json"))
    rows = []
    for r in frozen["records"]["en-default"]:
        item = source[r["uid"]]
        packet = final[f"slurp-{item['row']}"]["raw"]
        event = r["events"][-1]
        text = packet["text"]
        if (not event.get("final") or packet["pcm"] != r["pcm_sha256"]
                or sha256(text.encode()).hexdigest() != event["text_sha256"]
                or item["expected"] != r["expected"]):
            raise ValueError(f"Unpaired WebSocket result for {r['uid']}")
        rows.append(dict(uid=r["uid"], group="default", expected=r["expected"], text=text,
                         tools=menu, text_sha256=event["text_sha256"], pcm_sha256=packet["pcm"]))
    if len(rows) != 12 or len({r["uid"] for r in rows}) != 12 or len(menu) != 8:
        raise ValueError("Expected the locked 12-recording, 8-function menu")
    if full:
        subset = {r["uid"]:r for r in rows}
        rows = []
        archive = read(FULL)["640-raw"]["rows"]
        if len(archive) != 48 or len({r["uid"] for r in archive}) != 48 or set(final) != {r["key"] for r in archive}:
            raise ValueError("Expected 48 unique SLURP recordings")
        for r in archive:
            packet = final[r["key"]]["raw"]
            if packet["pcm"] != r["pcm"] or sha256(packet["text"].encode()).hexdigest() != r["text_hash"]:
                raise ValueError(f"Unpaired GigaAM result for {r['uid']}")
            rows.append(dict(uid=str(r["uid"]),group="default",expected=r["expected"],text=packet["text"],
                             tools=menu,text_sha256=r["text_hash"],pcm_sha256=r["pcm"]))
        if any(r not in rows for r in subset.values()):
            raise ValueError("Full set differs from live subset")
    for r in rows.copy():
        if r["expected"]["status"] == "call":
            reduced = [t for t in menu if t["name"] != r["expected"]["tool"]]
            if len(reduced) != 7:
                raise ValueError("Target not unique")
            rows.append(r | dict(group="missing", tools=reduced, expected={"status":"no_call"}))
    if len(rows) != (81 if full else 20):
        raise ValueError("Unexpected count of withdrawal pairs")
    return rows


def summary(rows):
    main = [r for r in rows if r["group"]=="default"]
    missing = {r["uid"]:r for r in rows if r["group"]=="missing"}
    paired = [r["uid"] for r in main if r["hit"] and missing[r["uid"]]["reject"]]
    return dict(default=metrics(main), missing=metrics(list(missing.values())),
                both=len(paired), both_ids=paired)


def run(system, full=False, reference=False):
    cases = inputs(full)
    if reference:
        if not full:
            raise ValueError("Reference control uses the 48-recording set")
        from benchmarks.asr8 import samples
        plan = {str(r["uid"]):r for r in samples().values()}
        for case in cases:
            item = plan[case["uid"]]
            if case["group"] == "default" and item["expected"] != case["expected"]:
                raise ValueError("Inconsistent reference label")
            case["text"] = item["reference"]
            case["text_sha256"] = sha256(case["text"].encode()).hexdigest()
    if system == "tact":
        bind, meta = runner("tact")
    else:
        from toodles.fields12 import Engine
        from toodles.compact12 import DEFAULT, EXTRA
        manifest = read(OUT/"manifest.json")
        weights = {DEFAULT/"en"/f:info["sha256"] for f,info in manifest["packages"]["en"].items()}
        weights[EXTRA/"en.json"] = manifest["verifier"]["en"]
        if any(digest(path) != expected for path,expected in weights.items()):
            raise ValueError("Restore frozen English weights before scoring")
        engine = Engine(policy="balanced")
        def bind(lang, tools):
            return engine.open(lang, tools).predict
        meta = dict(model="compact12.1", policy=engine.policy,
                    weights={str(p.relative_to(Path.cwd())):v for p,v in weights.items()})
    expected_live = {r["uid"]:r["prediction"] for r in read(LIVE)["records"]["en-default"]}
    menus, rows = {}, []
    for case in cases:
        menu_id = fingerprint(case["tools"])
        if menu_id not in menus:
            menus[menu_id] = bind("en", deepcopy(case["tools"]))
        prediction = menus[menu_id](case["text"])
        if (not reference and system == "compact" and case["group"] == "default" and case["uid"] in expected_live
                and prediction != expected_live[case["uid"]]):
            raise ValueError(f"Compact 12.1 no longer reproduces {case['uid']}")
        row = {k:v for k,v in case.items() if k not in ("text","tools")}
        rows.append(dict(row, menu_sha256=menu_id, prediction=prediction, **assess(case,prediction)))
    result = dict(meta=meta, source=digest(LIVE), input_hash=fingerprint(cases),
                  summary=summary(rows), rows=rows)
    if reference:
        prior = read(OUT/f"slurp48-{system}.json")["rows"]
        keys = ("uid", "group", "expected", "menu_sha256", "pcm_sha256")
        pairs = list(zip(prior, rows, strict=True))
        if any(a[k] != b[k] for a,b in pairs for k in keys):
            raise ValueError("Unpaired references")
        result.update(reference=fingerprint({k:r["reference"] for k,r in plan.items()}),
                      gained=[a["uid"] for a,b in pairs if not a["hit"] and b["hit"]],
                      lost=[a["uid"] for a,b in pairs if a["hit"] and not b["hit"]])
        print("Replacing GigaAM with references", "gained", result["gained"], "lost", result["lost"])
    elif full:
        prior = read(OUT/f"slurp-{system}.json")["rows"]
        if len(prior)!=20 or not all(r in rows for r in prior):
            raise ValueError("Mismatch on the live subset or withdrawal controls")
        result.update(archive=digest(FULL), matched_subset=len(prior))
    prefix = "slurp48-reference" if reference else ("slurp48" if full else "slurp")
    save(OUT/f"{prefix}-{system}.json", result)
    print(system, result["summary"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("system", choices=("compact", "tact"))
    parser.add_argument("--full",action="store_true",help="Recheck the live subset inside the 48-recording set")
    parser.add_argument("--reference",action="store_true",help="Replace GigaAM output with reference text")
    args = parser.parse_args()
    run(args.system, args.full, args.reference)
