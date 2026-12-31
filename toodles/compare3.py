"""Post-hoc routing diagnostics on frozen decoders, separate from main scores."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import mlx.core as mx
import numpy as np

from .codec3 import Batch, text_rows
from .corpus3 import dataset
from .evaluate3 import SYNTH, measure, predict, write_csv
from .model3 import Dynamic
from .probes3 import lexical_scores


def fixed_catalog(cases, names):
    # A single tool, supplied by a separate router. No argument labels enter.
    chosen = [next(t for t in c.tools if t["name"] == name)
              for c, name in zip(cases, names, strict=True)]
    return [replace(c, tools=(t,)) for c, t in zip(cases, chosen)]


def compare(root, out):
    details = json.loads((out / "detail.json").read_text())
    responses = np.load(out / "responses.npz", allow_pickle=False)
    rows, by_tool = [], []
    for lang in ("ru", "en"):
        ds = dataset(lang)
        threshold = details[lang]["lexical"]["threshold"]
        nets = {}
        for name, info in details[lang]["runs"].items():
            net = Dynamic(info["arch"], info["width"])
            net.load_weights(str(root / name / "weights.safetensors"))
            net.eval()
            # This diagnostic bypasses the neural router. Suppress no_call,
            # feeding one external choice only. Leave decoder weights intact.
            net.reject.bias = mx.full(net.reject.bias.shape, -1e5)
            nets[name] = net
        for key in SYNTH:
            cases = ds[key]
            expected = [c.labels[-1] for c in cases]
            positives = [c for c in cases if c.labels[-1]["status"] == "call"]
            goals = [c.labels[-1] for c in positives]
            conf, best = lexical_scores(cases, lang)
            single = fixed_catalog(cases, best)
            forced = fixed_catalog(positives, [y["tool"] for y in goals])
            lexical = Batch(list(text_rows(single)), lang)
            oracle = Batch(list(text_rows(forced)), lang)
            original = Batch(list(text_rows(cases)), lang)
            for name, net in nets.items():
                auto = original.decode(responses[name + "_" + key][:, -1])
                extracted = predict(net, oracle)[0]
                lexical_calls = predict(net, lexical)[0]
                assert all(p.get("tool") == y["tool"] for p, y in zip(extracted, goals))
                assert all(p.get("tool") == t for p, t in zip(lexical_calls, best))
                lexical_calls = [p if s >= threshold else {"status": "no_call"}
                                 for p, s in zip(lexical_calls, conf)]
                positive_preds = [p for p, y in zip(auto, expected) if "tool" in y]
                assert all(p == q for p, q in zip(positive_preds, extracted)
                           if p.get("tool") == q["tool"])
                base = dict(run=name, split=key)
                stats = measure(expected, lexical_calls)
                rows.append(dict(**base, positives=len(goals),
                                 rejected=sum(p["status"] == "no_call" for p in positive_preds),
                                 wrong=sum("tool" in p and p["tool"] != y["tool"]
                                           for p, y in zip(positive_preds, goals)),
                                 oracle_args=sum(p == y for p, y in zip(extracted, goals)),
                                 lexical_hits=stats["hits"], lexical_false=stats["false_calls"],
                                 negative=stats["negative"]))
                for tool in sorted({y["tool"] for y in goals}):
                    ix = [i for i, y in enumerate(goals) if y["tool"] == tool]
                    by_tool.append(dict(**base, tool=tool, n=len(ix),
                                        selected=sum(positive_preds[i].get("tool") == tool for i in ix),
                                        exact=sum(positive_preds[i] == goals[i] for i in ix),
                                        oracle_args=sum(extracted[i] == goals[i] for i in ix)))
    write_csv(out / "routing.csv", rows)
    write_csv(out / "by-tool.csv", by_tool)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local/exp3"))
    parser.add_argument("--out", type=Path, default=Path("results/exp3"))
    args = parser.parse_args()
    compare(args.root, args.out)
