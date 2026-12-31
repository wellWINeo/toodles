"""Reproducible, paired training runs on Metal. No STT inside the training loop."""
import argparse
from dataclasses import asdict
from functools import partial
import json
import math
from pathlib import Path
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from .data import LANGUAGES, arrays, dataset, result, schema_ids, vocabulary
from .model import VARIANTS, Config, Network, objective, predictions


def metrics(y, pred, cases):
    final = np.array([result(t[-1]) == result(p[-1]) for t, p in zip(y, pred)])
    negative = y[:, -1, 0] == 0
    calls = np.array([result(p[-1])["status"] == "call" for p in pred])
    correct = np.array([c.kind == "correct" for c in cases])
    cancel = np.array([c.kind == "cancel" for c in cases])
    trajectory = np.all(y == pred, axis=(1, 2))
    preserved = correct & np.all(pred[:, 1] == y[:, 1], axis=1)
    keep = (y[:, 1] == y[:, 2]) & (y[:, 1] != 0)
    changed = np.any(keep & (pred[:, 1] != pred[:, 2]), axis=1)
    return dict(n=len(cases), exact=int(final.sum()), trajectory=int(trajectory.sum()),
                corrected=int(final[correct].sum()), corrections=int(correct.sum()),
                cancel_calls=int(calls[cancel].sum()), cancels=int(cancel.sum()),
                false_calls=int(calls[negative].sum()), negatives=int(negative.sum()),
                field_changes=int(changed[preserved].sum()), eligible=int(preserved.sum()))


def evaluate(net, data, schema, cases, modes=("text", "hard", "ctc")):
    out = {}
    for mode in modes:
        all_preds = []
        for i in range(0, len(cases), 64):
            sl = slice(i, i + 64)
            scores, _ = net(mx.array(data[mode][sl]), mx.array(data["ends"][sl]), schema)
            all_preds.append(np.asarray(predictions(scores)))
        pred = np.concatenate(all_preds)
        out[mode] = metrics(data["y"], pred, cases)
        if len(cases) <= 3:
            out[mode]["trace"] = pred.tolist()
    return out


def jitter(ends, rng):
    """Random cuts on half the utterances. No guessed labels on new boundaries."""
    cuts = ends.copy()
    mask = np.ones_like(ends, dtype=np.float32)
    for i in np.flatnonzero(rng.random(len(cuts)) < .5):
        cuts[i, :2] = np.sort(rng.choice(int(cuts[i, 2]) - 1, 2, replace=False)) + 1
        mask[i, :2] = 0
    return cuts, mask


def train(cfg, args, lang, seed, vocab, ds, data):
    path = args.out / f"{lang}-{cfg.variant}-{seed}"
    path.mkdir(parents=True, exist_ok=False)
    mx.reset_peak_memory()
    mx.random.seed(seed)
    net = Network(cfg)
    rate = .001 if cfg.width <= 128 else .0005
    opt = optim.AdamW(optim.join_schedules([
        optim.linear_schedule(rate / 20, rate, 20),
        optim.cosine_decay(rate, args.steps - 20, end=rate * .15)], [20]),
        betas=[.9, .95], weight_decay=.01, bias_correction=True)
    opt.init(net.trainable_parameters())
    state = [net.state, opt.state]
    schema = mx.array(schema_ids(lang, vocab))
    mx.eval(state, schema)
    grad_fn = nn.value_and_grad(net, objective)

    @partial(mx.compile, inputs=state, outputs=state)
    def step(x, ends, ids, y, mask=None):
        loss, grads = grad_fn(net, x, ends, ids, y, mask)
        grads, norm = optim.clip_grad_norm(grads, max_norm=1.)
        opt.update(net, grads)
        return loss, norm

    rng = np.random.default_rng(seed)
    boundaries = np.random.default_rng([seed, 570])
    train_data = data["train"]
    log, losses = [], []
    best = -1
    start = time.perf_counter()
    for i in range(1, args.steps + 1):
        ids = rng.integers(len(ds["train"]), size=args.batch)
        noisy = rng.random(args.batch) < .5
        x = train_data["text"][ids]
        x[noisy] = train_data["ctc"][ids[noisy]]
        ends = train_data["ends"][ids]
        extra = []
        if args.jitter:
            ends, mask = jitter(ends, boundaries)
            extra.append(mx.array(mask))
        loss, norm = step(mx.array(x), mx.array(ends), schema, mx.array(train_data["y"][ids]), *extra)
        mx.eval(state, loss, norm)
        if not math.isfinite(loss.item() + norm.item()):
            raise ArithmeticError("Non-finite training loss or gradient")
        losses.append(loss.item())
        if i % args.every == 0 or i == args.steps:
            dev = evaluate(net, data["dev"], schema, ds["dev"], ("text", "ctc"))
            score = sum(d["exact"] for d in dev.values()) / (2 * len(ds["dev"]))
            if score > best:
                best = score
                best_step = i
                net.save_weights(str(path / "weights.safetensors"))
            log.append(dict(step=i, loss=sum(losses)/len(losses), dev=score))
            losses.clear()
            print(path.name, i, round(log[-1]["loss"], 4), round(score, 4), flush=True)
    seconds = time.perf_counter() - start
    net.load_weights(str(path / "weights.safetensors"))
    report = dict(lang=lang, config=asdict(cfg), seed=seed, params=net.count(), vocab=vocab,
                  steps=args.steps, batch=args.batch, best_step=best_step, best_dev=best,
                  seconds=seconds, device=mx.device_info()["device_name"], mlx=mx.__version__,
                  log=log, peak_bytes=mx.get_peak_memory())
    for split in ("test", "pairs"):
        report[split] = evaluate(net, data[split], schema, ds[split])
    if args.jitter:
        report["jitter"] = True
    (path / "metrics.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("DONE", path.name, round(seconds,1), {k:v["exact"] for k,v in report["test"].items()}, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jitter", action="store_true", help="Train also on random packet boundaries")
    parser.add_argument("--lang", choices=LANGUAGES, nargs="+", default=list(LANGUAGES))
    parser.add_argument("--variants", choices=VARIANTS, nargs="+", default=list(VARIANTS))
    parser.add_argument("--seeds", type=int, nargs="+", default=[41, 42])
    for name, val in dict(width=64, heads=2, enc=6, dec=4, steps=400, batch=32, every=100).items():
        parser.add_argument("--" + name, type=int, default=val)
    args = parser.parse_args()
    if args.steps <= 20 or min(args.every, args.batch) < 1:
        parser.error("Use more than 20 steps and positive batch/validation intervals")
    cache = {}
    for lang in args.lang:
        ds = dataset(lang)
        vocab = vocabulary(lang, ds["train"])
        cache[lang] = (vocab, ds, {k: arrays(c, vocab, 182+i) for i,(k,c) in enumerate(ds.items())})
    for seed in args.seeds:
        for v in args.variants:
            for lang in args.lang:
                cfg = Config(len(cache[lang][0]), v, args.width, args.heads, args.enc, args.dec)
                train(cfg, args, lang, seed, *cache[lang])
                mx.clear_cache()


if __name__ == "__main__":
    main()
