"""Evaluate saved experiments on identical catalogs, interventions and CTC packets."""
import argparse
import csv
import json
from pathlib import Path
import random
import time

import mlx.core as mx
import numpy as np

from .codec3 import Batch, text_rows
from .corpus3 import dataset
from .model3 import Dynamic
from .probes3 import change, lexical_baseline, timer_probes, vary_size
from .voice3 import speech_data

SYNTH = ("test", "unseen", "domains")
SIZES = (1, 4, 8, 16, 32)


def write_csv(out, rows):
    with out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def lines(out, rows):
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def rate(items):
    values = list(items)
    return sum(values) / len(values) if values else None


def measure(expected, pred):
    pos = [(y, p) for y, p in zip(expected, pred, strict=True) if y["status"] == "call"]
    neg = [p for y, p in zip(expected, pred) if y["status"] == "no_call"]
    assert len(pos)+len(neg) == len(expected)
    correct = [(y, p) for y, p in pos if p.get("tool") == y["tool"]]
    return dict(n=len(expected), exact=rate(y == p for y, p in zip(expected, pred)),
                tool=rate(y.get("tool") == p.get("tool") for y, p in zip(expected, pred)),
                calls=len(pos), call_exact=rate(y == p for y, p in pos),
                args=rate(y == p for y, p in correct),
                fpr=rate(p["status"] == "call" for p in neg), negative=len(neg),
                draft=None, rename=None, selected=len(correct),
                hits=sum(y == p for y, p in pos),
                false_calls=sum(p["status"] == "call" for p in neg),
                incomplete_neg=sum(p["status"] == "incomplete" for p in neg))


def predict(net, batch):
    cache = net.prepare(*map(mx.array, batch.banks))
    raw = []
    for i in range(0, len(batch.choices), 128):
        inputs = [mx.array(x[i:i+128]) for x in batch.inputs]
        raw.extend(net(cache, *inputs).tolist())
    for i, ids in enumerate(batch.inputs[0]):
        if not ids[0]:
            raw[i][0] = 0
    return batch.decode(raw), raw


def renamed_prediction(tools, original):
    if original["status"] == "no_call":
        return original
    index = next(j for j, t in enumerate(tools) if t["name"] == original["tool"])
    props = tools[index]["parameters"]["properties"]
    args = original["arguments"]
    return dict(status=original["status"], tool=f"f{index}",
                arguments={f"a{i}": args[k] for i, k in enumerate(props) if k in args})


def prepare(lang, splits):
    main = {k: splits[k] for k in SYNTH}
    sizes = {f"size{n}": vary_size(lang, main["unseen"], n) for n in SIZES}
    inputs = {}
    for key, cases in main.items():
        inputs[key] = Batch(list(text_rows(cases, True)), lang)
        inputs[key].targets(y for c in cases for y in c.labels)  # Label sanity only.
        for method in ("rename", "order", "fields", "blank"):
            inputs[key, method] = Batch(list(text_rows(change(cases, method, lang))), lang)
        positives = [c for c in cases if c.labels[-1]["status"] == "call"]
        inputs[key, "withdraw"] = Batch(list(text_rows(change(positives, "withdraw", lang))), lang)
    for key, cases in sizes.items():
        inputs[key] = Batch(list(text_rows(cases)), lang)
    probes = timer_probes(lang)
    inputs["timer"] = Batch(list(text_rows(probes)), lang)
    meta, text, soft = speech_data(lang)
    inputs["speech_text"] = Batch(text, lang)
    inputs["speech_ctc"] = Batch(soft, lang)
    return main | sizes, inputs, probes, meta


def audit(net, key, cases, data, pred, raw):
    renamed, _ = predict(net, data[key, "rename"])
    order, _ = predict(net, data[key, "order"])
    reverse, _ = predict(net, data[key, "fields"])
    blank, _ = predict(net, data[key, "blank"])
    withdrawn, _ = predict(net, data[key, "withdraw"])
    positive = [(i, c) for i, c in enumerate(cases) if c.labels[-1]["status"] == "call"]
    multiple = [(i, c) for i, c in positive if len(c.labels[-1]["arguments"]) >= 2]
    targets = [c.labels[-1] for c in cases]
    stats = dict(rename=rate(renamed_prediction(c.tools, p) == q for c, p, q in zip(cases, pred, renamed)),
                 order=rate(p == q for p, q in zip(pred, order)),
                 blank_calls=measure(targets, blank)["call_exact"],
                 multi=len(multiple),
                 original=rate(pred[i] == c.labels[-1] for i, c in multiple),
                 reversed=rate(reverse[i] == c.labels[-1] for i, c in multiple),
                 withdraw_call=rate(p["status"] == "call" for p in withdrawn),
                 withdraw_refuse=rate(p["status"] == "no_call" for p in withdrawn),
                 paired=rate(pred[i] == c.labels[-1] and p["status"] == "no_call"
                             for (i, c), p in zip(positive, withdrawn, strict=True)),
                 corrected=rate(p == c.labels[-1] for p, c in zip(pred, cases) if c.kind == "correct"),
                 cancelled=rate(p["status"] == "no_call" for p, c in zip(pred, cases) if c.kind == "cancel"),
                 absent=rate(p["status"] == "no_call" for p, c in zip(pred, cases) if c.kind == "absent"))
    # Store indices for independent decoding with the deterministic corpus.
    records = np.asarray(raw, np.int32).reshape(len(cases), 3, 4)
    return stats, records


def benchmark(nets, batch, repeats=80):
    """Synchronous warm batch-one MLX decision. Excludes parsing and STT."""
    rng = random.Random(971)
    order = list(nets)
    cache = {name: net.prepare(*map(mx.array, batch.banks)) for name, net in nets.items()}
    mx.eval(cache)
    elapsed = {name: [] for name in order}
    for i in range(-5, repeats):
        j = i % len(batch.choices)
        inputs = [mx.array(x[j:j+1]) for x in batch.inputs]
        mx.eval(inputs)
        rng.shuffle(order)
        for name in order:
            start = time.perf_counter_ns()
            prediction = nets[name](cache[name], *inputs)
            mx.eval(prediction)
            duration = (time.perf_counter_ns() - start) / 1e6
            if i >= 0:
                elapsed[name].append(duration)
    return elapsed


def run(root, out, *, short=False):
    out.mkdir(exist_ok=True, parents=True)
    metrics, controls, probes_out, voice = [], [], [], []
    details, responses = {}, {}
    for lang in ("ru", "en"):
        paths = sorted(root.glob(lang + "-*/train.json"))
        if not paths:
            raise ValueError(f"No training runs for {lang}")
        splits = dataset(lang)
        cases, data, probes, metadata = prepare(lang, splits)
        details[lang] = dict(lexical=lexical_baseline(splits, lang), runs={})
        nets, training = {}, {}
        for path in paths:
            name = path.parent.name
            info = json.loads(path.read_text())
            net = Dynamic(info["arch"], info["width"])
            net.load_weights(str(path.parent / "weights.safetensors"))
            net.eval()
            assert net.count() == info["params"]
            nets[name], training[name] = net, info
        for seed in set(t["seed"] for t in training.values()):
            assert len({t["order"] for t in training.values() if t["seed"] == seed}) == 1
        elapsed = benchmark(nets, data["size32"], repeats=3 if short else 80)
        for name, net in nets.items():
            info = training[name]
            details[lang]["runs"][name] = dict(**info, ms=elapsed[name])
            base = {k: info[k] for k in ("lang", "arch", "width", "seed", "params", "train_s")}
            base.update({f"p{q}_ms": round(float(np.percentile(elapsed[name], q)), 4) for q in (50, 95)})
            for key, group in cases.items():
                predictions, raw = predict(net, data[key])
                pred = predictions[2::3] if key in SYNTH else predictions
                row = measure([c.labels[-1] for c in group], pred)
                if key in SYNTH:
                    row["draft"] = rate(predictions[i*3:i*3+2] == list(c.labels[:2])
                                        for i, c in enumerate(group))
                    other, responses[name+"_"+key] = audit(net, key, group, data, pred, raw)
                    controls.append(dict(**base, split=key, **other))
                    row["rename"] = other["rename"]
                metrics.append(dict(**base, split=key, **row))
            p, _ = predict(net, data["timer"])
            hits = [y == c.labels[-1] for y, c in zip(p, probes)]
            probes_out.append(dict(run=name, predictions=p[:4], hits=hits[:4],
                                   sec=sum(hits[4::2]), minutes=sum(hits[5::2]),
                                   both=sum(a and b for a, b in zip(hits[4::2], hits[5::2])),
                                   paired_predictions=p[4:]))
            answers = {}
            for key in ("speech_text", "speech_ctc"):
                answers[key], _ = predict(net, data[key])
                finals = [(m["expected"], pred) for m, pred in zip(metadata, answers[key], strict=True)
                          if m["expected"] is not None]
                metrics.append(dict(**base, split=key, **measure(*zip(*finals))))
            for m, p, q in zip(metadata, *answers.values(), strict=True):
                voice.append(dict(run=name, **m, text=p, ctc=q))
            print(name, "unseen", round(metrics[-9]["call_exact"], 3),
                  "domains", round(metrics[-8]["call_exact"], 3),
                  "timer", hits[:4], "ctc", metrics[-1]["hits"], flush=True)
    write_csv(out/"metrics.csv", metrics)
    write_csv(out/"controls.csv", controls)
    lines(out/"timers.jsonl", probes_out)
    lines(out/"speech.jsonl", voice)
    (out/"detail.json").write_text(json.dumps(details, indent=2)+"\n")
    np.savez_compressed(out/"responses.npz", **responses)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local/exp3"))
    parser.add_argument("--out", type=Path, default=Path("results/exp3"))
    args = parser.parse_args()
    run(args.root, args.out)
