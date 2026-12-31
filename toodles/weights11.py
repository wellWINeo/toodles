"""Standalone slots checkpoints. Compression is for storage, inference uses FP32."""
import json
from pathlib import Path

import mlx.core as mx

from .model3 import Dynamic

DEFAULT = Path(__file__).resolve().parents[1] / "results/models/compact11"
FILES = ("weights.safetensors", "train.json", "vocab.json")
BITS = {"fp16": 16, "int8": 8, "int4": 4}


def load_decoder(lang, root=DEFAULT):
    """Load (decoder, metadata, CTC vocabulary) without opening the semantic router."""
    if lang not in ("en", "ru"):
        raise ValueError(f"Unknown language {lang}")
    path = Path(root) / lang
    meta = json.loads((path / "train.json").read_text())
    if meta["lang"] != lang or meta["arch"] != "slots" or meta["format"] not in BITS:
        raise ValueError("Incompatible decoder checkpoint")
    bits = BITS[meta["format"]]
    state = mx.load(str(path / "weights.safetensors"))
    weights = []
    for name, value in state.items():
        if name.endswith((".scales", ".offsets")):
            continue
        if bits < 16 and value.ndim == 2:
            value = mx.dequantize(value, state[name + ".scales"], state[name + ".offsets"],
                                  group_size=meta["group_size"], bits=bits, dtype=mx.float32)
        weights.append((name, value.astype(mx.float32)))
    model = Dynamic(meta["arch"], meta["width"], argument_only=True)
    model.load_weights(weights, strict=True)
    model.eval()
    mx.eval(model.parameters())
    vocab = json.loads((path / "vocab.json").read_text())
    return model, meta, vocab
