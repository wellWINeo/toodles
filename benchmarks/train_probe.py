"""Time a shared encoder/decoder on synthetic, already extracted speech features.

This FP32 compute probe uses no STT, real utterances, TACT code or trained weights.
Run each configuration in its own process for independent peak memory readings.
"""
import argparse
import json
import math
import statistics
import time
from functools import partial

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten


class Probe(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        d = cfg.width
        self.project = nn.Linear(cfg.features, d)
        self.tokens = nn.Embedding(cfg.vocab, d)
        self.position = nn.Embedding(cfg.frames + cfg.schema + cfg.target, d)
        self.encoder = nn.TransformerEncoderLayer(d, d // 64, 2 * d, activation=nn.gelu)
        self.decoder = nn.TransformerDecoderLayer(d, d // 64, 2 * d, activation=nn.gelu)
        self.norm = nn.LayerNorm(d)
        self.cfg = cfg

    def __call__(self, speech, schema, target):
        memory = mx.concatenate([self.project(speech), self.tokens(schema)], axis=1)
        length = memory.shape[1]
        memory = memory + self.position(mx.arange(length))
        for _ in range(self.cfg.enc):
            memory = self.encoder(memory, None)
        x = self.tokens(target[:, :-1]) + self.position(length + mx.arange(self.cfg.target))
        for _ in range(self.cfg.dec):
            x = self.decoder(x, memory, "causal", None)
        logits = self.tokens.as_linear(self.norm(x))
        return nn.losses.cross_entropy(logits, target[:, 1:], reduction="mean")


def measure(cfg):
    mx.random.seed(42)
    net = Probe(cfg)
    opt = optim.AdamW(learning_rate=0.0002)
    opt.init(net.trainable_parameters())
    state = [net.state, opt.state]
    loss_grad = nn.value_and_grad(net, lambda model, *args: model(*args))

    @partial(mx.compile, inputs=state, outputs=state)
    def step(*inputs):
        loss, gradients = loss_grad(net, *inputs)
        opt.update(net, gradients)
        return loss

    # Rotate through preloaded batches, excluding feature preparation from timing.
    batches = [
        (mx.random.normal((cfg.batch, cfg.frames, cfg.features)),
         mx.random.randint(0, cfg.vocab, (cfg.batch, cfg.schema)),
         mx.random.randint(0, cfg.vocab, (cfg.batch, cfg.target + 1)))
        for _ in range(4)
    ]
    mx.eval(state, batches)
    times, losses = [], []
    for i in range(cfg.steps + cfg.warmup):
        start = time.perf_counter()
        loss = step(*batches[i % len(batches)])
        mx.eval(state, loss)
        times.append(time.perf_counter() - start)
        losses.append(loss.item())
    if not all(map(math.isfinite, losses)):
        raise ArithmeticError("Non-finite loss")
    steady = times[cfg.warmup:]
    return dict(config=vars(cfg), device=mx.device_info(), mlx=mx.__version__,
                parameters=sum(w.size for _, w in tree_flatten(net.trainable_parameters())),
                peak_bytes=mx.get_peak_memory(), median_ms=statistics.median(steady) * 1000,
                examples_per_second=cfg.batch / statistics.mean(steady),
                seconds=times, loss_first=losses[0], loss_last=losses[-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in dict(width=256, batch=16, features=512, frames=64, schema=64,
                              target=32, vocab=4096, enc=6, dec=4, warmup=5, steps=50).items():
        parser.add_argument("--" + name, type=int, default=default)
    args = parser.parse_args()
    if min(vars(args).values()) < 1 or args.width % 64:
        parser.error("Use positive values and a width divisible by 64.")
    print(json.dumps(measure(args), indent=2))
