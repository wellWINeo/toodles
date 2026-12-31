"""Summarize paired differences with a shared utterance as the resampling unit."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from .corpus2 import dataset
from .data import words


def comparisons():
    yield "reset", "base"
    yield "carry", "base"
    for suffix in ("", "_new", "1", "2", "4", "_auto", "_final"):
        yield "carry"+suffix, "reset"+suffix
    for prefix in ("reset", "carry"):
        for suffix in ("_new", "1", "2", "4"):
            yield prefix+suffix, prefix
        yield prefix+"_auto", prefix+"1"
    yield "carry", "carry_half"
    for arm in ("base", "reset", "carry"):
        yield arm, arm+"_final"


def prefix_exclusion(train, cases):
    # Exclude every *possible* match, even if it wasn't sampled in a given seed.
    drafts = {tuple(words(" ".join(c.chunks[:i]))) for c in train for i in (1, 2)}
    return np.array([tuple(words(c.text)) not in drafts for c in cases])


def diff(values, draws):
    # Rows are seeds. Resample paired, identical test IDs in every run.
    by_case = values.mean(axis=0)
    boot = by_case[draws].mean(axis=1)
    lo, hi = np.percentile(boot*100, [2.5, 97.5])
    return dict(n=len(by_case), delta_pp=round(100*float(by_case.mean()), 4),
                lo_pp=round(float(lo), 4), hi_pp=round(float(hi), 4),
                wins=int((values > 0).sum()), losses=int((values < 0).sum()),
                seed71=int(values[0].sum()), seed72=int(values[1].sum()))


def table(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run(directory):
    rng = np.random.default_rng(5686)
    with (directory/"runs.csv").open() as stream:
        all_rows = list(csv.DictReader(stream))
    detail = json.loads((directory/"detail.json").read_text())
    with np.load(directory/"responses.npz", allow_pickle=False) as npz:
        arrays = {k:npz[k] for k in npz.files}
    paired, retained, budgets = [], [], []
    for lang in ("ru", "en"):
        ds = dataset(lang)
        checks = [r for r in all_rows if r["lang"] == lang]
        assert len(checks) == 34
        for split in ("test", "transfer"):
            cases = ds[split]
            clean = prefix_exclusion(ds["train"], cases)
            y = np.array([c.labels for c in cases])
            correction = np.array([c.kind == "correct" for c in cases])
            cancel = np.array([c.kind == "cancel" for c in cases])
            keep = (y[:, 1] == y[:, 2]) & (y[:, 1] != 0)
            changed, eligible, matches = {}, {}, {}
            for r in checks:
                key = f"{lang}-{r['arm']}-{r['seed']}"
                name = key+"_"+split+"_"
                hits, drafts = arrays[name+"hits"], arrays[name+"drafts"]
                correct = hits.all(0)
                assert len(correct) == len(cases)
                prefix = "transfer_" if split == "transfer" else ""
                assert int(correct.sum()) == int(r[prefix+"robust"])
                assert int(drafts.sum()) == int(r[prefix+"drafts"])
                pred = arrays[name+"aligned"]
                eligible[key] = correction & np.all(pred[:, 1] == y[:, 1], 1)
                changed[key] = np.any(keep & (pred[:, 1] != pred[:, 2]), 1)
                matches[key] = {"robust": correct, "aligned": hits[0], "drafts": drafts,
                                "no_overlap": correct[clean], "corrections": correct[correction],
                                "no_cancel_call": ~arrays[name+"calls"][:, cancel].any(0)}
                if r["arm"].endswith("_auto"):
                    for schedule, freq in detail[key]["hist"][split].items():
                        mean = float(np.average(np.arange(len(freq)), weights=freq))
                        budgets.append(dict(lang=lang, arm=r["arm"], seed=r["seed"], split=split,
                                            schedule=schedule, depth=round(mean,5),
                                            stop0=freq[0], stop1=freq[1], stop2=freq[2]))
            if split == "transfer":
                assert clean.all()
            draws = {}
            for a,b in comparisons():
                keys = [(f"{lang}-{a}-{s}", f"{lang}-{b}-{s}") for s in (71,72)]
                for metric in matches[keys[0][0]]:
                    if split == "transfer" and metric == "no_overlap":
                        continue
                    effects = np.stack([matches[k][metric].astype(int) - matches[j][metric] for k,j in keys])
                    n = effects.shape[-1]
                    if n not in draws:
                        draws[n] = rng.integers(n, size=(3000,n), dtype=np.int32)
                    paired.append(dict(lang=lang, split=split, a=a, b=b, metric=metric,
                                       **diff(effects, draws[n])))
                for ka,kb in keys:
                    same = eligible[ka] & eligible[kb]
                    retained.append(dict(lang=lang, split=split, a=a, b=b, seed=ka[-2:],
                                         comparable=int(same.sum()), changed_a=int(changed[ka][same].sum()),
                                         changed_b=int(changed[kb][same].sum())))
    table(directory/"paired.csv", paired)
    table(directory/"retention.csv", retained)
    table(directory/"depths.csv", budgets)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("results/exp2"))
    run(p.parse_args().out)
