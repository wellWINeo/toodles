"""Diagnostic on the original withheld timer continuations, without ASR noise."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from .adapter import text_matrix
from .data import dataset, result, words
from .infer import Recognizer


def replay(model, case):
    x = text_matrix(case.text, model.vocab)
    if x[:,1].any():
        raise ValueError(f"Unknown word in protected continuation {case.text}")
    boundaries = np.cumsum([len(words(c)) for c in case.chunks])
    rows = []
    for mode, cuts in (("aligned", boundaries), ("single", [len(x)]), ("word", range(1,len(x)+1))):
        turn = model.start()
        emitted = {}
        for end in cuts:
            emitted[int(end)] = turn.advance(x[:end])
        draft = emitted.get(int(boundaries[1]))
        outcome = emitted[len(x)]
        rows.append(dict(mode=mode, draft=draft, final=outcome,
                         draft_ok=None if draft is None else draft == result(case.labels[1]),
                         correct=outcome == result(case.labels[2])))
    return rows


def run(root, out):
    out.mkdir(parents=True, exist_ok=True)
    pairs = {lang:dataset(lang)["pairs"] for lang in ("ru", "en")}
    paths = sorted(root.glob("*/metrics.json"))
    if not paths:
        raise ValueError("No experiment checkpoints")
    summary = []
    with (out/"continuations.jsonl").open("w") as log:
        for path in paths:
            saved = json.loads(path.read_text())
            model = Recognizer(path.parent)
            identity = {k:saved[k] for k in ("lang", "arm", "seed")}
            responses = [replay(model, c) for c in pairs[model.lang]]
            row = dict(identity)
            for i, case in enumerate(pairs[model.lang]):
                print(json.dumps({**identity, "chunks": case.chunks, "expected": result(case.labels[-1]),
                                  "responses": responses[i]}, ensure_ascii=False), file=log)
            for column in zip(*responses, strict=True):
                key = column[0]["mode"]
                row[key] = sum(c["correct"] for c in column)
                row[key+"_both_units"] = int(all(c["correct"] for c in column[:2]))
                if key != "single":
                    row[key+"_drafts"] = sum(c["draft_ok"] for c in column)
            row["all"] = int(all(c["correct"] for series in responses for c in series))
            summary.append(row)
    with (out/"continuations.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(".local/exp2"))
    p.add_argument("--out", type=Path, default=Path("results/exp2"))
    opt = p.parse_args()
    run(opt.root, opt.out)
