"""Paired Metal runs, trained on prefixes of clean text only."""
import argparse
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

from .codec3 import Batch, text_rows
from .corpus3 import dataset
from .model3 import ARCHES, Dynamic


def loss_fn(net, banks, inputs, labels):
    return net(net.prepare(*banks), *inputs, labels=labels)


def train(root, lang, arch, width, seed, data, y, steps=480):
    path = root / f"{lang}-{arch}-{width}-{seed}"
    path.mkdir(parents=True, exist_ok=True)
    mx.reset_peak_memory()
    mx.random.seed(seed)
    net = Dynamic(arch, width)
    rate = .0005 * 256 / width
    opt = optim.AdamW(optim.join_schedules([
        optim.linear_schedule(rate / 20, rate, 24),
        optim.cosine_decay(rate, max(steps-24, 1), end=rate * .15)], [24]),
        betas=[.9, .95], weight_decay=.01, bias_correction=True)
    opt.init(net.trainable_parameters())
    state = [net.state, opt.state]
    banks = tuple(map(mx.array, data.banks))
    mx.eval(state, banks)
    grad_fn = nn.value_and_grad(net, loss_fn)

    @partial(mx.compile, inputs=state, outputs=state)
    def step(banks, inputs, labels):
        loss, grads = grad_fn(net, banks, inputs, labels)
        grads, norm = optim.clip_grad_norm(grads, max_norm=1.)
        opt.update(net, grads)
        return loss, norm

    rng = np.random.default_rng(seed)
    batch = 32
    log, losses = [], []
    digest = hashlib.sha256()
    start = time.perf_counter()
    for i in range(1, steps+1):
        ids = rng.integers(len(y)//3, size=batch)*3 + np.minimum(2, rng.integers(5, size=batch))
        digest.update(ids.tobytes())
        inputs = tuple(mx.array(x[ids]) for x in data.inputs)
        loss, norm = step(banks, inputs, mx.array(y[ids]))
        mx.eval(state, loss, norm)
        if not math.isfinite(loss.item() + norm.item()):
            raise ArithmeticError("Non-finite training loss or gradient")
        losses.append(loss.item())
        if i % 120 == 0 or i == steps:
            seconds = time.perf_counter() - start
            log.append(dict(step=i, loss=sum(losses)/len(losses)))
            print(path.name, i, round(log[-1]["loss"], 4), round(seconds, 2), flush=True)
            losses.clear()
    net.save_weights(str(path / "weights.safetensors"))
    report = dict(lang=lang, arch=arch, width=width, seed=seed, params=net.count(),
                  steps=steps, batch=batch, train_s=round(seconds, 4), order=digest.hexdigest(),
                  device=mx.device_info()["device_name"], mlx=mx.__version__,
                  log=log, peak_bytes=mx.get_peak_memory())
    (path / "train.json").write_text(json.dumps(report, indent=2) + "\n")


def prepare_data(lang):
    cases = dataset(lang)["train"]
    data = Batch(list(text_rows(cases, drafts=True)), lang)
    y = data.targets(label for c in cases for label in c.labels)
    ids, cats, pos, op = data.inputs
    nt = int((ids > 0).sum(1).max())
    nc = max(map(len, data.choices))
    data.inputs = ids[:, :nt], cats, pos[:, :nc], op[:, :nc]
    return data, y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local/exp3"))
    parser.add_argument("--steps", type=int, default=480)
    parser.add_argument("--seeds", nargs="+", type=int, default=[81, 82])
    parser.add_argument("--widths", nargs="+", type=int, default=[256, 512])
    parser.add_argument("--langs", nargs="+", choices=["ru", "en"], default=["ru", "en"])
    args = parser.parse_args()
    pairs = {lang: prepare_data(lang) for lang in args.langs}
    for seed in args.seeds:
        for width in args.widths:
            for lang in args.langs:
                for arch in ARCHES:
                    path = args.root / f"{lang}-{arch}-{width}-{seed}" / "train.json"
                    if path.exists():
                        if json.loads(path.read_text())["steps"] != args.steps:
                            raise ValueError(f"{path} exists with different training budget")
                        continue
                    train(args.root, lang, arch, width, seed, *pairs[lang], args.steps)


if __name__ == "__main__":
    main()
