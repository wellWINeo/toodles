"""Frozen multilingual MiniLM in MLX, with a shared tokenizer and no PyTorch runtime."""
from pathlib import Path
import json
import os

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from tokenizers import Tokenizer

REPO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REV = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
HUB = Path(os.environ.get("HF_HOME", Path.home()/".cache/huggingface"))/"hub"
DEFAULT = HUB / ("models--" + REPO.replace("/", "--")) / "snapshots" / REV


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


class Semantic:
    """Load BERT weights directly. Padding never participates in attention or pooling."""
    def __init__(self, path=None, bits=16):
        folder = Path(path or os.environ.get("TOODLES_ENCODER", DEFAULT))
        self.tok = Tokenizer.from_file(str(folder/"tokenizer.json"))
        self.tok.no_padding()
        self.tok.enable_truncation(128)
        self.bits = bits
        if (folder/"quantized.safetensors").exists():
            spec = json.loads((folder/"encoder.json").read_text())
            if bits != spec["bits"] or spec["revision"] != REV:
                raise ValueError("Incompatible semantic checkpoint")
            self.params, self.bytes = spec["params"], spec["bytes"]
            state = mx.load(str(folder/"quantized.safetensors"))
            self.w = {k:v for k,v in state.items() if "#" not in k}
            for name in spec["groups"]:
                self.w[name] = tuple(state[f"{name}#{i}"] for i in range(3))
            mx.eval(self.w)
            return
        weights = mx.load(str(folder/"model.safetensors"))
        self.params = sum(v.size for k, v in weights.items() if not k.startswith("pooler") and not k.endswith("ids"))
        self.w = {}
        for k, v in weights.items():
            if k.startswith("pooler") or k.endswith("ids"):
                continue
            val = v.astype(mx.float16 if bits < 32 else mx.float32)
            if bits < 16 and (k.endswith(".dense.weight") or k.endswith("word_embeddings.weight")
                              or ".attention.self." in k and k.endswith(".weight")):
                val = tuple(mx.quantize(val, bits=bits, group_size=64))
            self.w[k] = val
        mx.eval(self.w)
        self.bytes = sum(t.nbytes for v in self.w.values() for t in (v if isinstance(v, tuple) else (v,)))

    def export(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        self.tok.save(str(folder/"tokenizer.json"))
        groups = [k for k, v in self.w.items() if isinstance(v, tuple)]
        state = {k:v for k,v in self.w.items() if k not in groups}
        for key in groups:
            for i, t in enumerate(self.w[key]):
                state[f"{key}#{i}"] = t
        mx.save_safetensors(str(folder/"quantized.safetensors"), state)
        metadata = dict(repo=REPO, revision=REV, bits=self.bits, params=self.params,
                        bytes=self.bytes, groups=groups)
        (folder/"encoder.json").write_text(json.dumps(metadata, indent=2)+"\n")

    def forward(self, ids, valid):
        w = self.w
        def dense(x, key):
            a = w[key + ".weight"]
            if isinstance(a, tuple):
                y = mx.quantized_matmul(x, *a, transpose=True, group_size=64, bits=self.bits)
            else:
                y = x @ a.T
            return y + w[key + ".bias"]

        def norm(x, key):
            return mx.fast.layer_norm(x, w[key+".weight"], w[key+".bias"], 1e-12)

        batch, size = ids.shape
        emb = w["embeddings.word_embeddings.weight"]
        x = (mx.dequantize(*(v[ids] for v in emb), bits=self.bits, group_size=64)
             if isinstance(emb, tuple) else emb[ids])
        x = norm(x + w["embeddings.position_embeddings.weight"][:size] +
                 w["embeddings.token_type_embeddings.weight"][0], "embeddings.LayerNorm")
        for i in range(12):
            prefix = f"encoder.layer.{i}."
            def heads(name):
                return dense(x, prefix+"attention.self."+name).reshape(batch, size, 12, 32).transpose(0, 2, 1, 3)
            z = mx.fast.scaled_dot_product_attention(heads("query"), heads("key"), heads("value"),
                                                     scale=32**-.5, mask=valid[:, None, None, :])
            z = z.transpose(0, 2, 1, 3).reshape(batch, size, 384)
            x = norm(x + dense(z, prefix+"attention.output.dense"), prefix+"attention.output.LayerNorm")
            z = nn.gelu(dense(x, prefix+"intermediate.dense"))
            x = norm(x + dense(z, prefix+"output.dense"), prefix+"output.LayerNorm")
        return x.astype(mx.float32)

    def encode(self, texts, joint=False):
        """Sentence and contextual piece vectors, or cross-encoded pair statistics."""
        if not texts:
            return []
        rows = self.tok.encode_batch(texts) if len(texts)>1 else [
            self.tok.encode(*texts[0]) if joint else self.tok.encode(texts[0])]
        order = sorted(range(len(texts)), key=lambda i: len(rows[i].ids))
        result = [None] * len(texts)
        for start in range(0, len(rows), 128):
            indices = order[start:start+128]
            n = len(indices)
            length = len(rows[indices[-1]].ids)
            ids = np.ones((n, length), np.int32)
            group = np.full((n, length), -2, np.int32)
            for i, index in enumerate(indices):
                enc = rows[index]
                ids[i, :len(enc.ids)] = enc.ids
                group[i, :len(enc.ids)] = [-1 if k is None else k for k in enc.sequence_ids]
            h = np.asarray(self.forward(mx.array(ids), mx.array(group != -2)))
            if joint:
                a, b = [unit((h * (group == k)[:, :, None]).sum(1)) for k in (0, 1)]
                stats = np.column_stack([(a*b).sum(1), (a*unit(h[:,0])).sum(1), (b*unit(h[:,0])).sum(1)])
                for i, ix in enumerate(indices):
                    result[ix] = stats[i].copy()
            else:
                means = unit((h * (group != -2)[:, :, None]).sum(1))
                for i, ix in enumerate(indices):
                    result[ix] = (means[i].copy(), unit(h[i, group[i] == 0]))
        return result
