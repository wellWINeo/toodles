"""E47. Fit the same small acceptance head to four dynamic routers.

English route-only experiment. Fit on 42, select the cutoff on 44, report 46.
The prior studies have exposed the test panel, so this is exploratory.
"""
from pathlib import Path
import math
import re
import numpy as np

from benchmarks import peers42, blind44, run46
from benchmarks.guard14 import lexical, FILLER, STOP_TAIL
from benchmarks.scope30 import WITHDRAW, penalty
from benchmarks.slots14 import _units
from benchmarks.live_adapter import Engine
from toodles.data import words
from toodles.values3 import _number

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/exp47"
NEGATE = re.compile(r"\b(?:do not|don t|not now|never|cancel|forget|ignore|nevermind|instead|skip|abort)\b")


def panels():
    return [peers42.verified("fresh"), blind44.verified(), run46.verified("en")]


def external(rows):
    for i, folder in enumerate((43, 44, 46)):
        directory = ROOT / f"results/exp{folder}"
        if folder == 43:
            peers = {k: peers42.read(directory / f"{k}.json")["panels"]["fresh"]
                     for k in ("kmini", "sky3", "sky7")}
        else:
            peers = {k: v["panel"] for k, v in peers42.read(directory / "routers.json").items()}
        if not all(p["ordered_hash"] == peers42.digest_ordered(rows[i]) for p in peers.values()):
            raise ValueError("Mismatched panels")
        yield peers


def compact(rows, engine):
    sessions = {}
    records = []
    for row in rows:
        key = peers42.digest_ordered(row["tools"])
        if key not in sessions:
            sessions[key] = engine.open("en", row["tools"])
        trace = {}
        pred = sessions[key].predict(row["text"], trace=trace)
        order = trace["candidates"]
        if not order:
            raise ValueError("Unranked input")
        records.append(dict(id=row["id"], best=order[0]["name"], act=pred.get("tool") is not None,
                            top=order[0]["score"], second=order[1]["score"]))
    return records


def confidence(value):
    # Positive strength and distance from the runner-up / null.
    if "top" in value:
        return [value["top"], value["top"] - value["second"]]
    return [value["p_best"], value["p_best"] - value["p_none"]]


def features(row, proposal):
    tool = next(t for t in row["tools"] if t["name"] == proposal["best"])
    props = list(tool["parameters"]["properties"].values())
    q, d = words(row["text"]), words(tool["description"])
    text, desc = " ".join(q), " ".join(d)
    source, target = set(q) - FILLER, set(d) - FILLER
    matches = [max((lexical(x, y, "en") for y in target), default=0.) for x in sorted(source)]
    strong = sum(v >= .85 for v in matches)
    number = any(_number(q, j, "en")[0] is not None for j in range(len(q)))
    integer = any(field["type"] == "integer" for field in props)
    negative = any(rx.search(text) for rx in (WITHDRAW, STOP_TAIL, NEGATE))
    return confidence(proposal) + [
        max(matches, default=0.), strong/max(1,len(source)), strong/max(1,len(target)),
        strong > 0, number == integer, bool(_units(text)), penalty(text, desc), negative,
    ]


def train(x, y):
    """Fixed L2 logistic regression. No test labels or interface-specific IDs."""
    mean, scale = x.mean(axis=0), np.maximum(x.std(axis=0), .1)
    z = np.column_stack((np.ones(len(x)), (x-mean)/scale))
    regularization = np.eye(z.shape[1])*2
    regularization[0,0] = 0
    w = np.zeros(z.shape[1])
    for _ in range(20):
        prob = 1/(1+np.exp(-np.clip(z@w, -40, 40)))
        h = (z.T*(prob*(1-prob)))@z + regularization
        w -= np.linalg.solve(h, z.T@(prob-y)+regularization@w)
    coef = w[1:]/scale
    return np.array([w[0]-mean@coef, *coef], dtype=np.float32)


def cutoff(scores, rows):
    # Strictly exceed the fifth highest negative. No more than 4 out of 96 may pass.
    negatives = sorted((float(s) for s,r in zip(scores, rows, strict=True)
                        if r["expected"]["status"] == "no_call"), reverse=True)
    return negatives[math.floor(.05 * len(negatives))]


def evaluate(rows, proposals):
    matrix, gold, positive, default = [], [], [], []
    for tests, values in zip(rows, proposals, strict=True):
        if [r["id"] for r in tests] != [p["id"] for p in values]:
            raise ValueError("Misaligned IDs")
        values = [v.get("fused", v) for v in values]
        matrix.append(np.array([features(r,p) for r,p in zip(tests, values, strict=True)], float))
        gold.append(np.array([r["expected"].get("tool") == p["best"] for r,p in zip(tests,values,strict=True)]))
        positive.append(np.array([r["expected"]["status"] == "call" for r in tests]))
        default.append(np.array([p["act"] for p in values]))
    weights = train(matrix[0], gold[0])
    result = {"weights":weights.tolist(), "summary":{}}
    for control in ("released", "cutoff", "learned"):
        scores = [m[:,0] if control == "cutoff" else m@weights[1:]+weights[0] for m in matrix]
        threshold = cutoff(scores[1], rows[1]) if control != "released" else None
        stats = {"cutoff":threshold}
        for i, split in enumerate(("train","calibration","evaluation")):
            act = default[i] if threshold is None else scores[i] > threshold
            stats[split] = dict(rank=int(gold[i].sum()), selected=int((act & gold[i]).sum()),
                                wrong=int((act & positive[i] & ~gold[i]).sum()),
                                attempts=int((act & ~positive[i]).sum()),
                                pairs=int((act[::3] & gold[i][::3] & ~act[1::3]).sum()))
            if i == 2:
                stats["selected_ids"] = [r["id"] for r, keep in zip(rows[i], act, strict=True) if keep]
        result["summary"][control] = stats
    return result


def main():
    rows = panels()
    engine = Engine()
    ours = [compact(r,engine) for r in rows]
    logs = list(external(rows))
    results = {"compact": evaluate(rows, ours)}
    for key in logs[0]:
        results[key] = evaluate(rows, [p[key]["results"] for p in logs])
    for name, result in results.items():
        print(name, {k:x["evaluation"] for k,x in result["summary"].items()})
    peers42.save(OUT / "summary.json", dict(ordered_hash=[peers42.digest_ordered(r) for r in rows],
                                            systems=results, compact=ours))


if __name__ == "__main__":
    main()
