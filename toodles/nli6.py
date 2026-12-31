"""Frozen NLI router, raw and with the pre-existing field compatibility score.

Place config.json, tokenizer.json and model.safetensors from REPO at REV in
.local/nli. No Transformers runtime, remote code or model updates.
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
from .router4 import decision
from .typed4 import intent, describe, cues, compatibility
from . import real4

REPO = "MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli"
REV = "0a71e92a985b6e1ad1828cf67ce9c459639c1dca"
HASH = {
    "config.json": "79862295be1538a947e0f56d495ef8d658c3eaebcfb42c7ad96229d195ca745d",
    "tokenizer.json": "098c131bb4423163db239755e309facaa6850059f850f9f3d88a78344a4b631c",
    "model.safetensors": "91b323ccf247ec1e3b5925d566230bae7c52de8147e6062b42e250089a3fc80b",
}


class NLI:
    def __init__(self, path=Path(".local/nli")):
        path = Path(path)
        for name, digest in HASH.items():
            with (path / name).open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"Expected {REPO}@{REV} file {name}")
        cfg = json.loads((path / "config.json").read_text())
        if cfg["id2label"] != {"0": "entailment", "1": "neutral", "2": "contradiction"}:
            raise ValueError("Unexpected NLI label order")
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
        for i in range(6):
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
        return dense(h, "classifier.out_proj").astype(mx.float32)

    def predict(self, pairs: list[tuple[str, str]]) -> np.ndarray:
        """Raw entailment, neutral and contradiction logits per pair, in input order."""
        output = np.empty((len(pairs), 3), dtype=np.float32)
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


def score_groups(net, lang, cases, path):
    # Both arms use identical queries and hypotheses, differing only by a
    # fixed additive compatibility score. A veto overrides both methods.
    groups = []
    for case in cases:
        query = intent(case.text, lang)
        descriptions = [describe(tool) for tool in case.tools]
        groups.append((query, descriptions))
    pairs = list(dict.fromkeys((q, d) for q, descs in groups if q for d, _, _ in descs))
    lookup = dict(zip(pairs, net.predict(pairs), strict=True))
    sizes = np.asarray([len(d) for _, d in groups], np.int32)
    raw = np.full((len(cases), max(32, int(sizes.max())), 3), -np.inf, np.float32)
    roles = np.zeros(raw.shape[:2], np.float64)
    scores = {"nli": [], "nli_roles": []}
    for i, (q, descs) in enumerate(groups):
        k = len(descs)
        if q:
            observed = cues(q, lang)
            raw[i, :k] = [lookup[q, d] for d, _, _ in descs]
            roles[i, :k] = [compatibility(observed, spec) for _, _, spec in descs]
            base = raw[i, :k, 0] - raw[i, :k, 2]
        else:
            base = np.full(k, -np.inf)
        scores["nli"].append(base)
        scores["nli_roles"].append(base + roles[i, :k])
    np.savez_compressed(path, logits=raw, sizes=sizes, roles=roles)
    return scores


def benchmark(net, lang, train, thresholds):
    pool = [c for c in train if len(c.tools) == 32 and c.labels[-1].get("tool")]
    descriptions = [describe(t) for t in pool[0].tools]
    ms = {m: [] for m in thresholds}
    for i in range(-4, 40):
        text = pool[i % len(pool)].text
        for method in list(ms)[::1 if i % 2 else -1]:
            start = time.perf_counter_ns()
            q = intent(text, lang)
            if q:
                logits = net.predict([(q, d) for d, _, _ in descriptions])
                scores = logits[:, 0] - logits[:, 2]
                if method == "nli_roles":
                    observed = cues(q, lang)
                    scores = scores + [compatibility(observed, spec) for _, _, spec in descriptions]
                decision(scores, thresholds[method])
            if i >= 0:
                ms[method].append((time.perf_counter_ns() - start) / 1e6)
    return ms


def run():
    net = NLI()
    cache = Path(".local/nli/cache")
    cache.mkdir(parents=True, exist_ok=True)
    output = dict(repo=REPO, revision=REV, bits=16, bytes=net.bytes, parameters=net.params,
                  device=mx.device_info()["device_name"], mlx=mx.__version__,
                  logits=["entailment", "neutral", "contradiction"])
    for lang in ("ru", "en"):
        ds, held = corpus3.dataset(lang), holdout4.samples(lang)
        model, stats = {}, {}
        for key, cases in (("calibration", held["calibration"]), ("challenge", held["challenge"]),
                           ("known", ds["test"]), ("unseen", ds["unseen"]), ("domains", ds["domains"]),
                           ("real_dev", real4.dataset(lang)["dev"])):
            scores = score_groups(net, lang, cases, cache / f"{lang}-{key}.npz")
            if key == "calibration":
                exp4.calibrate(model, scores, cases)
            stats[key] = exp4.evaluate(model, scores, cases)
            if key == "calibration" and any(s["false"]*20 > s["neg"] for s in stats[key].values()):
                raise ValueError("Exceeded calibration limit")
            print(lang, key, stats[key], flush=True)
        ms = benchmark(net, lang, ds["train"], model["thresholds"])
        latency = {m: np.percentile(t, [50, 95]).tolist() for m, t in ms.items()}
        output[lang] = dict(thresholds=model["thresholds"], stats=stats, ms=ms, p50_p95_ms=latency)
        print(lang, latency, flush=True)
    root = Path("results/exp6")
    root.mkdir(exist_ok=True, parents=True)
    (root / "nli.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    run()
