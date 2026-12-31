"""Frozen mMARCO reranker on the stage-four router protocol.

Place config.json, tokenizer.json and model.safetensors from REPO at REV in
.local/mmarco. No Transformers runtime, remote code or model updates.
"""
import hashlib
import json
from pathlib import Path
import time

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from tokenizers import Tokenizer

from . import corpus3, exp4, holdout4
from .router4 import clean, decision, veto

REPO = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
REV = "1427fd652930e4ba29e8149678df786c240d8825"
HASH = {
    "config.json": "cc2cfe51aa3fd759d21d21acf5dfd6994aa67a3c9210636d22e143699d336c77",
    "tokenizer.json": "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626",
    "model.safetensors": "5daeca2481a76b5976a2bdc32f0a78532b6716da4f8cd3ff59460ef8d2f359b4",
}


class Reranker:
    def __init__(self, path=Path(".local/mmarco")):
        path = Path(path)
        for name, digest in HASH.items():
            with (path / name).open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"Expected {REPO}@{REV} file {name}")
        cfg = json.loads((path / "config.json").read_text())
        self.pad = cfg["pad_token_id"]
        self.eps = cfg["layer_norm_eps"]
        self.tok = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.tok.no_padding()
        self.tok.enable_truncation(cfg["max_position_embeddings"] - self.pad - 1)
        self.w = {k.removeprefix("roberta."): v.astype(mx.float16)
                  for k, v in mx.load(str(path / "model.safetensors")).items()
                  if not k.endswith("position_ids")}
        mx.eval(self.w)
        self.params = sum(v.size for v in self.w.values())
        self.bytes = sum(v.nbytes for v in self.w.values())

    def _forward(self, ids):
        w = self.w
        batch, size = ids.shape
        valid = ids != self.pad

        def dense(x, key):
            return x @ w[key + ".weight"].T + w[key + ".bias"]

        def norm(x, key):
            return mx.fast.layer_norm(x, w[key + ".weight"], w[key + ".bias"], self.eps)

        # XLM-R reserves index 1 for padding. Pair sequences have two separators
        # and share the single token type. Pool just the initial <s> vector.
        positions = self.pad + mx.cumsum(valid.astype(mx.int32), axis=1) * valid
        x = norm(w["embeddings.word_embeddings.weight"][ids]
                 + w["embeddings.token_type_embeddings.weight"][0]
                 + w["embeddings.position_embeddings.weight"][positions], "embeddings.LayerNorm")
        for i in range(12):
            prefix = f"encoder.layer.{i}."

            def heads(name):
                z = dense(x, prefix + "attention.self." + name)
                return z.reshape(batch, size, 12, 32).transpose(0, 2, 1, 3)

            z = mx.fast.scaled_dot_product_attention(
                heads("query"), heads("key"), heads("value"), scale=32**-.5,
                mask=valid[:, None, None, :])
            z = z.transpose(0, 2, 1, 3).reshape(batch, size, 384)
            x = norm(x + dense(z, prefix + "attention.output.dense"), prefix + "attention.output.LayerNorm")
            z = nn.gelu(dense(x, prefix + "intermediate.dense"))
            x = norm(x + dense(z, prefix + "output.dense"), prefix + "output.LayerNorm")
        h = mx.tanh(dense(x[:, 0], "classifier.dense"))
        return dense(h, "classifier.out_proj")[:, 0].astype(mx.float32)

    def scores(self, pairs: list[tuple[str, str]]) -> np.ndarray:
        """One raw logit per pair, in input order."""
        output = np.empty(len(pairs), dtype=np.float32)
        if not pairs:
            return output
        rows = [e.ids for e in self.tok.encode_batch(pairs)]
        order = sorted(range(len(rows)), key=lambda i: len(rows[i]))
        for start in range(0, len(rows), 128):
            indices = order[start:start+128]
            ids = np.full((len(indices), len(rows[indices[-1]])), self.pad, np.int32)
            for i, index in enumerate(indices):
                ids[i, :len(rows[index])] = rows[index]
            output[indices] = np.asarray(self._forward(mx.array(ids)))
        if not np.isfinite(output).all():
            raise ArithmeticError("Nonfinite reranker logits")
        return output


def score_groups(net, lang, cases):
    groups = []
    for case in cases:
        query = clean(case.text, lang)
        groups.append([] if veto(query, lang) else [(query, t["description"]) for t in case.tools])
    pairs = list(dict.fromkeys(pair for g in groups for pair in g))
    logits = dict(zip(pairs, net.scores(pairs), strict=True))
    return {"mmarco": [np.array([logits[p] for p in g]) if g else np.full(len(c.tools), -np.inf)
                       for g, c in zip(groups, cases, strict=True)]}


def benchmark(net, lang, train, threshold):
    # Same 32 descriptions, 4 warmups and 40 timed train commands as exp4.
    pool = [c for c in train if len(c.tools) == 32 and c.labels[-1].get("tool")]
    descriptions = [t["description"] for t in pool[0].tools]
    elapsed = []
    for i in range(-4, 40):
        text = pool[i % len(pool)].text
        start = time.perf_counter_ns()
        q = clean(text, lang)
        if not veto(q, lang):
            decision(net.scores([(q, d) for d in descriptions]), threshold)
        if i >= 0:
            elapsed.append((time.perf_counter_ns() - start) / 1e6)
    return elapsed


def run():
    net = Reranker()
    cache = Path(".local/mmarco/cache")
    cache.mkdir(parents=True, exist_ok=True)
    output = dict(repo=REPO, revision=REV, bits=16, bytes=net.bytes, parameters=net.params,
                  device=mx.device_info()["device_name"], mlx=mx.__version__)
    for lang in ("ru", "en"):
        ds = corpus3.dataset(lang)
        held = holdout4.samples(lang)
        model, stats = {}, {}
        for key, cases in (("calibration", held["calibration"]), ("challenge", held["challenge"]),
                           ("known", ds["test"]), ("unseen", ds["unseen"]), ("domains", ds["domains"])):
            scores = score_groups(net, lang, cases)
            logits = np.full((len(cases), 32), -np.inf, dtype=np.float32)
            for i, vector in enumerate(scores["mmarco"]):
                logits[i, :len(vector)] = vector
            np.savez_compressed(cache / f"{lang}-{key}.npz", logits=logits,
                                sizes=np.array([len(c.tools) for c in cases], np.int32))
            if key == "calibration":
                exp4.calibrate(model, scores, cases)
            stats[key] = exp4.evaluate(model, scores, cases)["mmarco"]
            print(lang, key, stats[key], flush=True)
        cutoff = model["thresholds"]["mmarco"]
        ms = benchmark(net, lang, ds["train"], cutoff)
        p50, p95 = np.percentile(ms, [50, 95])
        output[lang] = dict(threshold=cutoff, stats=stats, ms=ms, p50_ms=float(p50), p95_ms=float(p95))
        print(lang, "threshold", cutoff, "ms", p50, p95, flush=True)
    exp4.ROOT.mkdir(parents=True, exist_ok=True)
    (exp4.ROOT / "mmarco.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    run()
