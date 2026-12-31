"""Exploratory menu interventions on the frozen Compact 32, no fitting."""
import json
from collections import Counter
from importlib import import_module
from pathlib import Path
from random import Random

import numpy as np

from benchmarks import pair32
from benchmarks.compare8 import save
from benchmarks.report9 import read
from benchmarks.run11 import run, validate
from benchmarks.run14 import alternative
from benchmarks.tact10 import fingerprint


def interventions(rows, bank):
    """Same new tool for both replacements. Never change the target or text."""
    names = [t["name"] for t in bank]
    arms = {k: [] for k in ("drop_other", "swap_other", "swap_rival")}
    for row in rows:
        if row["group"] != "call":
            continue
        menu = row["tools"]
        target = row["target"]
        rival = names[names.index(target) ^ 1]
        pool = [t["name"] for t in menu if t["name"] not in (target, rival)]
        unused = [t for t in bank if t not in menu]
        assert len(pool) == 8 and len(unused) == 6
        rng = Random("review36/" + row["id"])
        other, replacement = rng.choice(pool), rng.choice(unused)
        for arm, items in arms.items():
            remove = rival if arm == "swap_rival" else other
            tools = [replacement if t["name"] == remove else t for t in menu
                     if arm != "drop_other" or t["name"] != remove]
            assert len(tools) == len({t["name"] for t in tools}) == (9 if arm == "drop_other" else 10)
            assert target in {t["name"] for t in tools}
            items.append(dict(row, tools=tools))
    return arms


def compare(a, b, groups):
    assert a.keys() == b.keys() == groups.keys()
    changes = np.zeros(32)
    for key, group in groups.items():
        changes[group] += int(b[key]["hit"]) - int(a[key]["hit"])
    sample = np.random.default_rng(42).integers(32, size=(10000, 32))
    ci = np.percentile(changes[sample].sum(1) * 100 / len(a), [2.5, 97.5])
    lost = [b[k] for k in a if a[k]["hit"] and not b[k]["hit"]]
    return dict(delta_pp=round(float(changes.sum()) * 100 / len(a), 3),
                ci_pp=ci.round(3).tolist(), losses=len(lost),
                lost_to_no_call=sum(v["reject"] for v in lost),
                gains=sum(b[k]["hit"] and not a[k]["hit"] for k in a),
                families_worse=int((changes < 0).sum()))


def prefix_counts(lang):
    """Recount complete calls at the first incomplete slice, per initialization."""
    from toodles.corpus2 import dataset
    from toodles.data import result
    cases = dataset(lang)["transfer"]
    subset = [i for i, case in enumerate(cases) if case.labels[0][0]]
    assert all(result(cases[i].labels[0])["status"] == "incomplete" for i in subset)
    with np.load("results/exp2/responses.npz") as outputs:
        def count(model, seed):
            values = outputs[f"{lang}-{model}-{seed}_transfer_aligned"]
            assert len(values) == len(cases)
            return sum(result(values[i][0])["status"] == "call" for i in subset)
        return dict(n_per_seed=len(subset), seeds=[71, 72],
                    **{model: [count(model, s) for s in (71, 72)] for model in ("base_final", "base")})


def breakdown(rows):
    negatives = [r for r in rows if not r["positive"]]
    return dict(valid_proposals=sum(r["valid"] for r in rows),
                wrong_valid_on_positive=sum(r["positive"] and r["valid"] and not r["hit"] for r in rows),
                negative_groups=dict(Counter(r["group"] for r in negatives)),
                false_by_group=dict(Counter(r["group"] for r in negatives if r["false"])))


def review(engine, lang):
    logs, groups, hashes, catalogs = {}, {}, {}, {}
    original_rows, example = [], {}
    for v in range(32, 36):
        source = import_module(f"benchmarks.novel{v}")
        rows, bank = source.cases(lang), source.catalog(lang)
        names = [t["name"] for t in bank]
        for row in rows:
            if row["group"] == "call":
                groups[row["id"]] = (v - 32) * 8 + names.index(row["target"]) // 2
        path = Path(f"results/exp{v}")
        tag = "strict" if v < 34 else "prev"
        variants = dict(original=[r for r in rows if r["group"] == "call"],
                        drop_rival=alternative(lang, rows, "no-rival", source),
                        **interventions(rows, bank))
        hashes[v], catalogs[v] = {}, {}
        for mode, cases in variants.items():
            output = run(engine, lang, cases, "base")
            validate(lang, cases, output)
            table = {r["id"]: r for r in output["results"]}
            assert len(table) == 128
            predictions = {i: r["prediction"] for i, r in table.items()}
            if mode in ("original", "drop_rival"):
                suffix = "" if mode == "original" else "-no-rival"
                old = read(path / f"{lang}-{tag}{suffix}.json")
                validate(lang, rows if mode == "original" else cases, old)
                assert predictions == {r["id"]: r["prediction"] for r in old["results"] if r["positive"]}
                if mode == "original":
                    original_rows.extend(old["results"])
            if v == 34:
                row = next(r for r in cases if r["id"] == "pharmacy_street_address-00-call")
                trace = {}
                prediction = engine.open(lang, row["tools"]).predict(row["text"], trace=trace)
                assert prediction == predictions[row["id"]]
                example[mode] = dict(prediction=prediction, first=trace["candidates"][0],
                                     threshold=trace["threshold"])
            logs.setdefault(mode, {}).update(table)
            hashes[v][mode] = [output["input_hash"], fingerprint(predictions)]
            catalogs[v][mode] = sum(r["hit"] for r in table.values())
        print(lang, v, catalogs[v], flush=True)
    assert len(groups) == 512 and set(Counter(groups.values()).values()) == {16}
    pairs = [("original", "drop_rival"), ("drop_other", "drop_rival"),
             ("swap_other", "swap_rival"), ("original", "swap_rival")]
    return dict(n=len(groups), catalogs=catalogs, original_breakdown=breakdown(original_rows),
                pharmacy=example, experiment2=prefix_counts(lang),
                totals={k: dict(hits=sum(r["hit"] for r in rows.values()),
                                no_call=sum(r["reject"] for r in rows.values())) for k, rows in logs.items()},
                paired={a+"->"+b: compare(logs[a], logs[b], groups) for a, b in pairs},
                hashes=hashes)


if __name__ == "__main__":
    from argparse import ArgumentParser
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="Verify the public release without training artifacts")
    args = parser.parse_args()
    if args.release:
        from tools.check_release import verify_files
        verify_files()
    else:
        from benchmarks import freeze32
        freeze32.verify()
    model = pair32.Engine()
    report = {lang: review(model, lang) for lang in ("en", "ru")}
    baseline = Path("results/exp36/review.json")
    if args.release:
        if json.loads(json.dumps(report)) != read(baseline):
            raise ValueError("The public run differs from the original report")
        print("Matched the archived Compact 32 menu study")
    else:
        save(baseline, report)
