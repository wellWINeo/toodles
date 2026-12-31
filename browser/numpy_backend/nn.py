"""Inference-only layers for the frozen 128-wide, 64-dim/head slot decoder."""
from functools import lru_cache

import numpy as np

from .utils import tree_flatten


class Module:
    def parameters(self):
        return dict(tree_flatten(self))

    def load_weights(self, weights, *, strict):
        required = self.parameters()
        supplied = dict(weights)
        if not strict or supplied.keys() != required.keys():
            raise ValueError("Unexpected decoder weights")
        for key, param in required.items():
            w = supplied[key]
            if w.shape != param.shape or w.dtype != param.dtype:
                raise ValueError(f"Bad decoder parameter {key}")
            param[...] = w

    def eval(self):
        # The frozen model has no layer with separate train/eval modes.
        return self


class Linear(Module):
    def __init__(self, inputs, outputs, bias=True):
        self.weight = np.empty((outputs, inputs), np.float32)
        self.bias = np.empty(outputs, np.float32) if bias else None

    def __call__(self, x):
        y = x @ self.weight.T
        return y + self.bias if self.bias is not None else y


class RMSNorm(Module):
    def __init__(self, width):
        self.weight = np.empty(width, np.float32)

    def __call__(self, x):
        return x / np.sqrt((x * x).mean(axis=-1, keepdims=True) + 1e-5) * self.weight


class Embedding(Module):
    def __init__(self, count, width):
        self.weight = np.empty((count, width), np.float32)

    def __call__(self, ids):
        return self.weight[ids]


@lru_cache(maxsize=4)
def rotations(length, width):
    freqs = 10000.0 ** (-np.arange(0, width, 2, dtype=np.float32) / width)
    phase = np.arange(length, dtype=np.float32)[:, None] * freqs
    return np.cos(phase), np.sin(phase)


class RoPE(Module):
    def __init__(self, width, *, traditional):
        if width != 64 or not traditional:
            raise ValueError("Expected 64-dimensional interleaved rotary embeddings")

    def __call__(self, x):
        c, s = rotations(*x.shape[-2:])
        p, q = x[..., ::2], x[..., 1::2]
        return np.stack((p * c - q * s, p * s + q * c), axis=-1).reshape(x.shape)


def relu(x):
    return np.maximum(x, 0)
