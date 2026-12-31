"""Frozen E5-small comparison. Run with python -m toodles.e5_6.

Put the three pinned artifacts listed below in .local/e5. No remote model
code, hidden evaluation splits or changes to the production router are used.
"""
import hashlib
import json
from pathlib import Path
import time

import mlx.core as mx
import numpy as np

from . import corpus3, exp4, holdout4, real4, router4, typed4
from .semantic4 import Semantic

REPO = "intfloat/multilingual-e5-small"
REV = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
HASH = {
    "config.json": "69137736cab8b8903a07fe8afaafdda25aac55415a12a55d1bffa9f581abf959",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    "model.safetensors": "1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477",
}
VARIANTS = ("cosine", "cosine_roles", "late", "late_roles")
COS_SCALE = 100.0  # E5's published cosine score scale before adding compatibility


class E5(Semantic):
    def __init__(self, path=Path(".local/e5")):
        for name, digest in HASH.items():
            with (path / name).open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"Check {REPO}@{REV} file {name}")
        # The tokenizer uses XLM-R pieces, but the checkpoint is BertModel:
        # absolute positions 0..n-1, no RoBERTa offset. Padding is masked.
        config = json.loads((path / "config.json").read_text())
        expected = dict(model_type="bert", hidden_size=384, num_hidden_layers=12,
                        num_attention_heads=12, layer_norm_eps=1e-12,
                        position_embedding_type="absolute")
        if any(config[key] != value for key, value in expected.items()):
            raise ValueError("Unexpected E5 architecture")
        if (path / "quantized.safetensors").exists():
            raise ValueError("Use original E5 safetensors for in-memory quantization")
        super().__init__(path, bits=4)
        self.tok.enable_truncation(512)
        self.skip = {p: len(self.tok.encode(p, add_special_tokens=False).ids)
                     for p in ("query:", "passage:")}

    def vectors(self, texts, prefix):
        # Mean pooling includes nonpadding specials and prefixes, as in E5.
        # Per-piece matches exclude both. Keep separate indexes for q == d.
        unique = list(dict.fromkeys(texts))
        rows = self.encode([prefix + " " + s for s in unique])
        return {s: (mean, pieces[self.skip[prefix]:]) for s, (mean, pieces)
                in zip(unique, rows, strict=True)}


def features(q, d, query, passage):
    a, u = query
    b, v = passage
    return [*router4.pair_features(q, d, {}, lexical=True), a @ b, *router4.align(u, v)]


def train(net, cases, lang):
    pairs = router4.train_pairs(cases, lang)
    queries = net.vectors((q for q, _ in pairs), "query:")
    passages = net.vectors((d for _, d in pairs), "passage:")
    x = np.asarray([features(q, d, queries[q], passages[d]) for q, d in pairs])
    y = np.array(list(pairs.values()), np.int32)
    return dict(lang=lang, pairs=len(y), positive=int(y.sum()), late=router4.fit(x, y))


def scores(q, descs, query, passages, model, variants=VARIANTS):
    if not q:
        return {k: np.full(len(descs), -np.inf) for k in variants}
    values = {}
    if "late" in variants or "late_roles" in variants:
        f = np.asarray([features(q, d, query, passages[d]) for d, _, _ in descs])
        values["late"] = router4.linear(model["late"], f)
        values["cosine"] = f[:, 8]
    else:
        values["cosine"] = np.asarray([query[0] @ passages[d][0] for d, _, _ in descs])
    if "cosine_roles" in variants or "late_roles" in variants:
        observed = typed4.cues(q, model["lang"])
        match = np.array([typed4.compatibility(observed, spec) for _, _, spec in descs])
        values["cosine_roles"] = COS_SCALE * values["cosine"] + match
        if "late_roles" in variants:
            values["late_roles"] = values["late"] + match
    return values


def score_many(net, cases, model):
    rows = [(typed4.intent(c.text, model["lang"]), [typed4.describe(t) for t in c.tools]) for c in cases]
    queries = net.vectors((q for q, _ in rows if q), "query:")
    descriptions = net.vectors((d for _, descs in rows for d, _, _ in descs), "passage:")
    result = {k: [] for k in VARIANTS}
    for q, descs in rows:
        out = scores(q, descs, queries.get(q), descriptions, model)
        for k in VARIANTS:
            result[k].append(out[k])
    return result


def benchmark(net, model, train_cases):
    examples = [c for c in train_cases if len(c.tools) == 32 and c.labels[-1].get("tool")]
    descs = [typed4.describe(t) for t in examples[0].tools]
    passages = net.vectors((d for d, _, _ in descs), "passage:")
    times = {key: [] for key in VARIANTS}
    for i in range(-4, 40):
        text = examples[i % len(examples)].text
        for key in np.random.default_rng(i + 4).permutation(VARIANTS):
            start = time.perf_counter_ns()
            q = typed4.intent(text, model["lang"])
            query = net.vectors([q], "query:")[q] if q else None
            values = scores(q, descs, query, passages, model, (key,))
            router4.decision(values[key], model["thresholds"][key])
            if i >= 0:
                times[key].append((time.perf_counter_ns() - start) / 1e6)
    return times


def run():
    net = E5()
    output = dict(repo=REPO, revision=REV, sha256=HASH, bits=net.bits, bytes=net.bytes,
                  parameters=net.params, device=mx.device_info()["device_name"], mlx=mx.__version__,
                  cosine_scale_for_roles=COS_SCALE, calibration_limit=.05, excluded_prefix_pieces=net.skip,
                  timing="40 warmed single commands, 32 cached descriptions. typed4 time includes all its variants.")
    for lang in ("ru", "en"):
        ds, held = corpus3.dataset(lang), holdout4.samples(lang)
        baseline = json.loads((exp4.ROOT / f"{lang}-typed.json").read_text())
        start = time.perf_counter()
        model = train(net, ds["train"], lang)
        model["training_seconds"] = time.perf_counter() - start
        stats = {}
        for key, cases in (("calibration", held["calibration"]), ("challenge", held["challenge"]),
                           ("known", ds["test"]), ("unseen", ds["unseen"]), ("domains", ds["domains"]),
                           ("real_dev", real4.dataset(lang)["dev"])):
            results = score_many(net, cases, model)
            if key == "calibration":
                exp4.calibrate(model, results, cases)
            metrics = exp4.evaluate(model, results, cases)
            metrics["typed4_roles"] = baseline["stats"][key]["roles"]
            for row in metrics.values():
                assert row["pos"] + row["neg"] == len(cases)
                if key == "calibration":
                    assert row["false"] <= .05 * row["neg"]
            stats[key] = metrics
            print(lang, key, [(m, v["hits"], v["false"]) for m, v in metrics.items()], flush=True)
        ms = benchmark(net, model, ds["train"])
        ms["typed4_all"] = baseline["ms"]
        latency = {m: dict(zip(("p50", "p95"), np.percentile(t, [50, 95]).tolist())) for m, t in ms.items()}
        print(lang, latency, flush=True)
        output[lang] = dict(model=model, stats=stats, latency_ms=latency, ms=ms,
                            typed4_threshold=baseline["model"]["thresholds"]["roles"])
    path = Path("results/exp6/e5.json")
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    run()
