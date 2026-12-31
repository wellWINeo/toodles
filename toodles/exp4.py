"""Paired open-catalog router comparison on development data."""
import argparse
import json
from pathlib import Path
import time

import numpy as np

from . import corpus3, holdout4
from .router4 import METHODS, Router, train_router, score_groups, threshold, decision
from .semantic4 import Semantic

ROOT = Path("results/exp4")


def rows(cases):
    return [(c.text, c.tools) for c in cases]


def routes(cases):
    return np.array([next((i for i, t in enumerate(c.tools, 1)
                           if t["name"] == c.labels[-1].get("tool")), 0) for c in cases])


def metrics(y, got):
    pos = y > 0
    return dict(pos=int(pos.sum()), neg=int((~pos).sum()), hits=int((y[pos]==got[pos]).sum()),
                false=int((got[~pos]>0).sum()), reject=int((got[pos]==0).sum()))


def calibrate(model, scores, cases):
    y = routes(cases)
    model["thresholds"] = {m:threshold(s, y == 0) for m,s in scores.items()}


def evaluate(model, scores, cases):
    y = routes(cases)
    result = {}
    for method, vectors in scores.items():
        cutoff = model["thresholds"][method]
        got = np.array([decision(s, cutoff) for s in vectors])
        result[method] = metrics(y, got)
    return result


def benchmark(model, encoder, cases):
    long = [c for c in cases if len(c.tools) == 32 and c.labels[-1].get("tool")]
    tools = long[0].tools
    runners = {m:Router(encoder, model, m, tools) for m in METHODS}
    times = {m:[] for m in runners}
    for i in range(-4, 40):
        text = long[i%len(long)].text
        for m in np.random.default_rng(i+4).permutation(METHODS):
            tick = time.perf_counter_ns()
            runners[m].select(text)
            if i>=0:
                times[m].append((time.perf_counter_ns()-tick)/1e6)
    return times


def run(bits, train_only=False, root=ROOT):
    root.mkdir(exist_ok=True, parents=True)
    for bit in bits:
        net = Semantic(bits=bit)
        for lang in ("ru", "en"):
            path = root/f"{lang}-{bit}.json"
            ds = corpus3.dataset(lang)
            if path.exists():
                model = json.loads(path.read_text())["model"]
            else:
                start = time.perf_counter()
                model = train_router(ds["train"], lang, net)
                model.update(bytes=net.bytes, parameters=net.params, train_s=time.perf_counter()-start)
                path.write_text(json.dumps(dict(model=model), indent=2)+"\n")
                print(lang, bit, model["pairs"], "training", round(model["train_s"], 2), flush=True)
            if train_only:
                continue
            held = holdout4.samples(lang)
            stats = {}
            for key, cases in (("calibration",held["calibration"]), ("challenge",held["challenge"]),
                               ("known",ds["test"]), ("unseen",ds["unseen"]), ("domains",ds["domains"])):
                scores = score_groups(rows(cases), model, net)
                if key == "calibration":
                    calibrate(model, scores, cases)
                stats[key] = evaluate(model, scores, cases)
                print(lang, bit, key, [(m,r["hits"],r["false"]) for m,r in stats[key].items()], flush=True)
            times = benchmark(model, net, ds["train"])
            path.write_text(json.dumps(dict(model=model, stats=stats, ms=times), indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bits", type=int, nargs="+", default=[4,16,8])
    parser.add_argument("--train-only", action="store_true")
    args = parser.parse_args()
    run(args.bits, args.train_only)
