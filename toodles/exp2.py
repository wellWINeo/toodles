"""Factor comparisons with paired initialization, sample order and packet schedules."""
import argparse
from dataclasses import asdict, replace
from functools import partial
import hashlib
import json
import math
from pathlib import Path
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from .corpus2 import dataset
from .data import LANGUAGES, arrays, schema_ids, vocabulary
from .model import Config, Network, objective

ARMS = ("base", "reset", "carry", "reset_new", "carry_new",
        "reset1", "carry1", "reset2", "carry2", "reset4", "carry4",
        "reset_auto", "carry_auto", "base_final", "reset_final", "carry_final", "carry_half")
SEEDS = (71, 72)
STEPS, BATCH = 320, 32
SPLITS = {"train": 7312, "dev": 7313, "test": 7314, "transfer": 7315}


def config(arm, size):
    if arm not in ARMS:
        raise ValueError(arm)
    cfg = Config(size, "base", 256, 4)
    if arm.startswith("base"):
        return cfg
    reset = arm.startswith("reset")
    if arm.endswith("_auto"):
        return replace(cfg, variant="adaptive", reset=reset, full_first=True)
    if arm.endswith("_new"):
        return replace(cfg, variant="recent", reset=reset)
    depth = int(arm[-1]) if arm[-1].isdigit() else 0
    return replace(cfg, variant="slots" if reset else "recurrent",
                   refinements=depth, fixed_gate=arm=="carry_half")


def fingerprint(cases):
    return hashlib.sha256(json.dumps([asdict(c) for c in cases], ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def packets(ends, rng):
    """Left-pad with inactive rounds. Each example has unit total loss weight."""
    p = rng.random(len(ends))
    cuts = ends.copy()
    # Two distinct random boundaries, each strictly between zero and the end.
    length = cuts[:, -1]
    a = rng.integers(1, length)
    b = rng.integers(1, length - 1)
    b += b >= a
    cuts[p < .50, 0] = np.minimum(a, b)[p < .50]
    cuts[p < .50, 1] = np.maximum(a, b)[p < .50]
    cuts[p < .30, 0] = 0
    cuts[p < .30, 1] = a[p < .30]
    cuts[p < .15, 1] = 0
    weights = np.zeros_like(ends, np.float32)
    weights[:, -1] = 1
    weights[p >= .5] = 1 / 3
    return cuts, weights


def prepare(lang):
    ds = dataset(lang)
    vocab = vocabulary(lang, ds["train"])
    data = {k: arrays(ds[k], vocab, SPLITS[k]) for k in ("train", "dev")}
    return vocab, data, {k: fingerprint(c) for k, c in ds.items()}


def calibrate(net, data, schema):
    """Match mean executed refinement count on dev, without dev labels."""
    x, ends = map(mx.array, (data["ctc"], data["ends"]))
    cfg = net.cfg
    history = []
    left, right = 0., 1.
    for _ in range(12):
        threshold = (left + right) / 2
        net.cfg = replace(cfg, stop_threshold=threshold)
        _, depth = net(x, ends, schema, return_depths=True)
        mean = float(depth.mean().item())
        history.append((threshold, mean))
        if mean < 1:
            left = threshold
        else:
            right = threshold
    threshold, _ = min(history, key=lambda pair: abs(pair[1] - 1))
    net.cfg = replace(cfg, stop_threshold=threshold)
    return history


def train(root, lang, arm, seed, cache):
    path = root / f"{lang}-{arm}-{seed}"
    vocab, data, digests = cache
    if (path / "metrics.json").exists():
        old = json.loads((path / "metrics.json").read_text())
        expected = config(arm, len(vocab))
        if expected.variant == "adaptive":
            threshold, _ = min(old["calibration"], key=lambda pair: abs(pair[1] - 1))
            expected = replace(expected, stop_threshold=threshold)
        if (old["corpus"] != digests or old["steps"] != STEPS or old["batch"] != BATCH
                or (old["lang"], old["arm"], old["seed"]) != (lang, arm, seed)
                or old["vocab"] != vocab or old["config"] != asdict(expected)
                or not (path / "weights.safetensors").exists()):
            raise ValueError(f"Incompatible previous run in {path}")
        return
    path.mkdir(parents=True, exist_ok=True)
    mx.reset_peak_memory()
    mx.random.seed(seed)
    net = Network(config(arm, len(vocab)))
    schedule = optim.join_schedules([optim.linear_schedule(.000025, .0005, 20),
        optim.cosine_decay(.0005, STEPS-20, end=.000075)], [20])
    opt = optim.AdamW(schedule, betas=[.9, .95], weight_decay=.01, bias_correction=True)
    opt.init(net.trainable_parameters())
    state = [net.state, opt.state]
    schema = mx.array(schema_ids(lang, vocab))
    mx.eval(state, schema)
    grad_fn = nn.value_and_grad(net, objective)
    adaptive = arm.endswith("_auto")

    @partial(mx.compile, inputs=state, outputs=state)
    def step(x, ends, schema, y, weights):
        loss, grads = grad_fn(net, x, ends, schema, y, weights, 1. if adaptive else None)
        grads, norm = optim.clip_grad_norm(grads, max_norm=1.)
        opt.update(net, grads)
        return loss, norm

    rng = np.random.default_rng([seed, 370])
    tr = data["train"]
    length = int(tr["ends"].max())
    log, losses = [], []
    counts = np.zeros(4, int)
    start = time.perf_counter()
    for i in range(1, STEPS+1):
        ids = rng.integers(len(tr["ends"]), size=BATCH)
        soft = rng.random(BATCH) < .5
        x = tr["text"][ids, :length]
        x[soft] = tr["ctc"][ids[soft], :length]
        ends, weights = packets(tr["ends"][ids], rng)
        annotated = weights[:, 0] > 0
        counts += np.bincount(np.where(annotated, 3, (ends > 0).sum(1)-1), minlength=4)
        if arm.endswith("_final"):
            weights[:, :2], weights[:, -1] = 0, 1
        loss, norm = step(mx.array(x), mx.array(ends), schema, mx.array(tr["y"][ids]), mx.array(weights))
        mx.eval(state, loss, norm)
        if not math.isfinite(loss.item() + norm.item()):
            raise ArithmeticError(f"Nonfinite loss or gradient for {path.name} at step {i}")
        losses.append(loss.item())
        if i % 80 == 0:
            log.append(dict(step=i, loss=sum(losses)/len(losses)))
            losses.clear()
    seconds = time.perf_counter() - start
    net.eval()
    calibration = calibrate(net, data["dev"], schema) if adaptive else []
    report = dict(lang=lang, arm=arm, seed=seed, vocab=vocab, config=asdict(net.cfg),
                  seconds=seconds, steps=STEPS, batch=BATCH, params=net.count(), log=log,
                  calibration=calibration, corpus=digests, packets=counts.tolist(),
                  device=mx.device_info()["device_name"], mlx=mx.__version__, peak_bytes=mx.get_peak_memory())
    net.save_weights(str(path / "weights.safetensors"))
    tmp = path / "metrics.tmp"
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    tmp.replace(path / "metrics.json")
    print(path.name, round(seconds, 2), "loss",round(log[-1]["loss"],4), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local/exp2"))
    parser.add_argument("--arms", choices=ARMS, nargs="+", default=ARMS)
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    parser.add_argument("--lang", choices=LANGUAGES, nargs="+", default=LANGUAGES)
    args = parser.parse_args()
    cache = {lang: prepare(lang) for lang in args.lang}
    for seed in args.seeds:
        for arm in args.arms:
            for lang in args.lang:
                train(args.root, lang, arm, seed, cache[lang])
                mx.clear_cache()


if __name__ == "__main__":
    main()
