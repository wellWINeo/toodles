"""Interleave fixed and adaptive inference on identical requests to limit timing drift."""
import csv
from pathlib import Path
import sys
import time

import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from toodles.evaluate2 import prepare
from toodles.infer import Recognizer


def measures(lang, data, seed, prefix):
    rng = np.random.default_rng([seed, 913])
    pair = [prefix+"1", prefix+"_auto"]
    models = {k: Recognizer(Path(".local/exp2") / f"{lang}-{k}-{seed}") for k in pair}
    # Independent turns, randomized order within every revision pair.
    for i in range(-4, 64):
        turns = {k: m.start() for k,m in models.items()}
        for j, end in enumerate(data["ends"][i]):
            x = data["ctc"][i, :end]
            rng.shuffle(pair)
            for pos, k in enumerate(pair):
                turn = turns[k]
                start = time.perf_counter_ns()
                turn.advance(x)
                ms = (time.perf_counter_ns() - start) / 1e6
                if i >= 0:
                    yield dict(lang=lang, arm=k, seed=seed, example=i, stage=j, order=pos,
                               depth=turn.depths[-1], ms=round(ms, 5))


if __name__ == "__main__":
    with Path("results/exp2/interleaved.csv").open("w") as f:
        writer = None
        for lang in ("ru", "en"):
            test = prepare(lang)[2]["test"][1]
            for seed in (71,72):
                for prefix in ("reset", "carry"):
                    for row in measures(lang, test, seed, prefix):
                        if writer is None:
                            writer = csv.DictWriter(f, fieldnames=row)
                            writer.writeheader()
                        writer.writerow(row)
