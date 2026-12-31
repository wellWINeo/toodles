"""Replay both fixed-size swaps and localize losses relative to the selector's cutoff."""
import json
from collections import Counter
from importlib import import_module
from pathlib import Path

from benchmarks.compare8 import assess
from benchmarks.pair32 import Engine
from benchmarks.review36 import interventions
from benchmarks.tact10 import fingerprint
from tools.check_release import verify_files


def replay(model, lang, rows, expected):
    predictions, decisions = {}, {}
    for row in rows:
        trace = {}
        output = model.open(lang, row["tools"]).predict(row["text"], trace=trace)
        name = row["id"]
        predictions[name] = output
        top, runner = trace["candidates"][:2]
        decisions[name] = dict(
            hit=assess(row, output)["hit"],
            status=output["status"],
            reason=trace["reason"],
            top=top["name"],
            unique=top["score"] > runner["score"],
            threshold=trace["threshold"],
            local=top["independent"],
            margin=top["score"] - trace["threshold"],
        )
    if [fingerprint(rows), fingerprint(predictions)] != expected:
        raise ValueError(f"{lang}: different menus or decisions from review36")
    return decisions


def study(model, lang, archive):
    losses = {}
    for version, hashes in archive["hashes"].items():
        source = import_module("benchmarks.novel" + version)
        arms = interventions(source.cases(lang), source.catalog(lang))
        control, swapped = (replay(model, lang, arms[arm], hashes[arm])
                            for arm in ("swap_other", "swap_rival"))
        for key, before in control.items():
            after = swapped[key]
            if not before["hit"] or after["hit"]:
                continue
            assert before["threshold"] == after["threshold"]
            same = after["unique"] and before["top"] == after["top"]
            threshold_loss = same and after["reason"] == "no_call" and after["margin"] < 0
            losses[version + "/" + key] = dict(
                action=before["top"], top_after=after["top"], reason=after["reason"],
                status=after["status"], same_unique_winner=same,
                threshold_loss=threshold_loss,
                local_equal=same and abs(before["local"] - after["local"]) < 1e-6,
                margins=[round(entry["margin"], 6) for entry in (before, after)],
            )
    assert len(losses) == archive["paired"]["swap_other->swap_rival"]["losses"]
    return dict(losses=len(losses), statuses=dict(Counter(r["status"] for r in losses.values())),
                same_top_below_threshold=sum(r["threshold_loss"] for r in losses.values()),
                also_same_local=sum(r["threshold_loss"] and r["local_equal"] for r in losses.values()),
                cases=losses)


if __name__ == "__main__":
    verify_files()
    model = Engine()
    root = Path("results/exp36")
    baseline = json.loads((root / "review.json").read_text())
    report = {lang: study(model, lang, baseline[lang]) for lang in ("en", "ru")}
    for lang, results in report.items():
        print(lang, {k: v for k, v in results.items() if k != "cases"})
    (root / "gate.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
