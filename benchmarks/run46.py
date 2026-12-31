"""E46. Evaluate the locked bilingual schemas, with and without a conflict veto."""
import argparse
from copy import deepcopy
from collections import Counter
from benchmarks import peers42 as p

OUT = p.ROOT / "results/exp46"
LOCK = {
    "align46.py": "32a0c9f545248a051b6cd813bb0fb2a2caca1ec67cb19da005cfa621d8868f03",
    "evidence44.py": "5447e5b82e4329feb44763d0bd6b8de331e5a988d94779aec1b66365198dccc7",
    "abstain45.py": "587cf3a7f238c17a8ba4c16aab549f5df21d1b0e7cdd83d9180b11973a6b1ef2",
    "en46.json": "9c0fee64382a39cc04dfde373caa906f095b8f3b367ee95a4ebd8b58902ce9c7",
    "ru46.json": "70669ea26a23217cc1bcb3b09154574855f2d0a220ea67544b477734d0a3888b",
}


def verified(lang):
    directory = p.ROOT / "benchmarks"
    if any(p.digest(directory / path) != digest for path, digest in LOCK.items()):
        raise ValueError("Frozen experiment files changed")
    rows = p.read(directory / f"{lang}46.json")
    info = p.manifest(rows)
    if info["groups"] != dict(call=48, missing=48, near=24, cancel=12, prohibit=12):
        raise ValueError(info)
    for pos, missing, near in zip(rows[::3], rows[1::3], rows[2::3], strict=True):
        if (pos["text"] != missing["text"] or pos["tools"] != near["tools"] or
                missing["tools"] != [t for t in pos["tools"] if t["name"] != pos["expected"]["tool"]]
                or missing["expected"] != p.REJECT or near["expected"] != p.REJECT):
            raise ValueError(pos["id"])
    return rows


def summarize(rows, records):
    result = p.summarize(rows, records)
    print({k:result[k] for k in ("hits", "selected", "neg_false", "neg_attempt", "both")}, flush=True)
    return dict(ordered_hash=p.digest_ordered(rows), summary=result, results=records)


def evaluate(lang, rows, bind):
    cache = {}
    records = []
    for row in rows:
        key = p.digest_ordered(row["tools"])
        if key not in cache:
            session = bind(lang, deepcopy(row["tools"]))
            cache[key] = getattr(session, "predict", session)
        records.append(dict(id=row["id"], prediction=cache[key](row["text"])))
    return records


def regress(lang, model, excluded):
    from benchmarks.abstain45 import abstain
    from benchmarks.run38 import cases
    from tools.check_release import score
    rows = list(cases("regression", lang))
    records = evaluate(lang, rows, model.open)
    totals, changes = {"align": Counter(), "veto": Counter()}, []
    for row, record in zip(rows, records, strict=True):
        pred = record["prediction"]
        final = abstain(row["text"], row["tools"], pred, excluded, posthoc=True)
        for k, proposal in (("align", pred), ("veto", final)):
            s, old = score(row, proposal), score(row, row["archived"])
            totals[k]["exact"] += s["hit"]
            totals[k]["false"] += s["false"]
            totals[k]["loss"] += old["hit"] and not s["hit"]
            totals[k]["new_false"] += s["false"] and not old["false"]
        if p.fingerprint(pred) != p.fingerprint(row["archived"]) or final != pred:
            changes.append(dict(id=row["id"], align=pred, veto=final))
    print(lang, "archive", totals, flush=True)
    return dict(ordered_hash=p.digest_ordered(rows), summary=totals, changes=changes)


def models(lang):
    from benchmarks.abstain45 import abstain, calibrate
    from benchmarks.align46 import Engine
    from benchmarks.live_adapter import Engine as Live
    from benchmarks.evidence44 import Engine as Joint
    from benchmarks.blind44 import verified as earlier
    from tools.check_release import verify_files
    verify_files()
    rows = verified(lang)
    aligned = Engine()
    policy = calibrate(lang)
    excluded = policy["excluded"]
    output = dict(sha256=LOCK, calibration=policy, models={})
    for name, engine in (("live", Live()), ("joint", Joint()), ("align", aligned)):
        records = evaluate(lang, rows, engine.open)
        print(lang, name, flush=True)
        output["models"][name] = summarize(rows, records)
        if name != "joint":
            filtered = [dict(id=r["id"], prediction=abstain(r["text"], r["tools"], rec["prediction"],
                                                        excluded, posthoc=True))
                        for r, rec in zip(rows, records, strict=True)]
            print(lang, name, "veto", flush=True)
            output["models"][name+"_veto"] = summarize(rows, filtered)
    if lang == "en":
        for name, dev in (("fresh42", p.verified("fresh")), ("blind44", earlier())):
            print("dev", name, flush=True)
            output[name] = summarize(dev, evaluate(lang, dev, aligned.open))
    output["regression"] = regress(lang, aligned, excluded)
    p.save(OUT / (lang+".json"), output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("target", choices=["en", "ru", "tact", "routers"])
    name = cli.parse_args().target
    if name == "tact":
        bind, meta = p.builtin("tact")
        panel = verified("en")
        p.save(OUT / "tact.json", dict(meta=meta, panel=summarize(panel, evaluate("en", panel, bind))))
    elif name == "routers":
        from benchmarks.replay43 import run
        p.save(OUT / "routers.json", run(verified("en")))
    else:
        models(name)
