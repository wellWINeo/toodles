"""Score paired packet schedules for the second experiment. No test-time tuning."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import time

import mlx.core as mx
import numpy as np

from .corpus2 import dataset
from .data import arrays, result, vocabulary
from .exp2 import ARMS, SEEDS, SPLITS, fingerprint
from .infer import Recognizer
from .model import predictions
from .train import metrics

SCHEDULES = ("aligned", "single", "two", "random3", "five", "word")


def schedules(ends, seed):
    """Inactive padding is always at the left. Every actual revision adds words."""
    length = ends[:, -1]
    rng = np.random.default_rng(seed)
    two = np.stack([rng.integers(1, length), length], 1)
    a = rng.integers(1, length)
    b = rng.integers(1, length-1)
    b += b >= a
    three = np.stack([np.minimum(a, b), np.maximum(a, b), length], 1)
    def even(k):
        count = np.minimum(k, length)
        slots = np.maximum(0, count[:, None] + np.arange(1-k, 1))
        return (length[:, None] * slots // count[:, None]).astype(np.int32)
    return dict(aligned=ends, single=ends[:, -1:], two=two.astype(np.int32),
                random3=three.astype(np.int32), five=even(5), word=even(int(length.max())))


def prepare(lang):
    ds = dataset(lang)
    vocab = vocabulary(lang, ds["train"])
    result_set = {}
    for split in ("test", "transfer"):
        cases = ds[split]
        data = arrays(cases, vocab, SPLITS[split])
        result_set[split] = cases, data, schedules(data["ends"], SPLITS[split]+1900)
    return vocab, {k: fingerprint(c) for k, c in ds.items()}, result_set


def predict(net, ids, x, ends):
    batches, depths = [], []
    for i in range(0, len(x), 64):
        sl = slice(i, i+64)
        scores, depth = net(mx.array(x[sl]), mx.array(ends[sl]), ids, return_depths=True)
        batches.append(np.asarray(predictions(scores)).astype(np.int8))
        if net.cfg.variant == "adaptive":
            depths.append(np.rint(np.asarray(depth)).astype(np.int8))
    if depths:
        depth = np.concatenate(depths)
    else:
        depth = np.full_like(ends, net.cfg.refinements or 0, dtype=np.int8)
    return np.concatenate(batches), depth


def check_stream(model, x, ends, pred, depth):
    """Compare the deployed path against batched evaluation, including early exit."""
    for i in (0, 1):
        turn = model.start()
        for j, end in enumerate(ends[i]):
            if not end:
                continue
            got = turn.advance(x[i, :end])
            if got != result(pred[i, j]) or (turn.depths[-1] or 0) != depth[i, j]:
                raise AssertionError((model.net.cfg, i, j, got, result(pred[i, j]), depth[i, j]))


def decisions(expected, final):
    # Compare normalized decisions, including no_call and incomplete arguments.
    target = [result(y) for y in expected]
    outputs = [[result(p) for p in row] for row in final]
    hits = np.array([[p == y for p, y in zip(row, target, strict=True)] for row in outputs])
    changed = np.array([any(v != item[0] for v in item[1:]) for item in zip(*outputs, strict=True)])
    calls = np.array([[p["status"] == "call" for p in row] for row in outputs])
    return hits, changed, calls


def score(model, bundle, split):
    cases, data, cuts = bundle
    ids = mx.array(model.ids)
    # Omit trailing pads for batched scoring. Online checks use full padding.
    width = int(data["ends"].max())
    x = data["ctc"][:, :width]
    final, hist = [], {}
    report = {"n": len(cases)}
    store = {}
    for name in SCHEDULES:
        ends = cuts[name]
        pred, depth = predict(model.net, ids, x, ends)
        if split == "test":
            check_stream(model, x, ends, pred, depth)
        active = depth[ends > 0]
        hist[name] = np.bincount(active.astype(int), minlength=5).tolist()
        final.append(pred[:, -1])
        if name == "aligned":
            aligned = pred
            report["depth"] = round(float(active.mean()), 5)
    final = np.stack(final)
    hits, changed, calls = decisions(data["y"][:, -1], final)
    report.update({name: int(h.sum()) for name, h in zip(SCHEDULES, hits, strict=True)})
    cfg = model.net.cfg
    if cfg.variant in ("base", "slots") or (cfg.variant == "adaptive" and cfg.reset):
        if changed.any():
            raise AssertionError(f"Reset model changed under regrouping {cfg}, {np.where(changed)[0]}")
    corrected = np.array([case.kind == "correct" for case in cases])
    negative = data["y"][:, -1, 0] == 0
    strict = hits.all(0)
    drafts = np.all(aligned[:, :2] == data["y"][:, :2], axis=(1, 2))
    report.update(robust=int(strict.sum()), changed=int(changed.sum()), drafts=int(drafts.sum()),
                  robust_corrected=int(strict[corrected].sum()),
                  any_false_calls=int(calls[:, negative].any(0).sum()))
    aux = metrics(data["y"], aligned, cases)
    assert report["aligned"] == aux["exact"]
    for k in ("trajectory","corrected","corrections","false_calls","negatives","cancel_calls",
              "cancels","eligible","field_changes"):
        report[k] = aux[k]
    # Supplementary clean and hard controls, with the original aligned cuts.
    for mode in ("text","hard"):
        p, _ = predict(model.net, ids, data[mode][:, :width], cuts["aligned"])
        report[mode] = metrics(data["y"], p, cases)["exact"]
    store.update(final=final, aligned=aligned, hits=hits, changed=changed, calls=calls, drafts=drafts)
    return report, hist, store


def benchmark(model, data, count=48):
    ms, steps = [], []
    for i in range(-4, count):
        turn = model.start()
        for end in data["ends"][i]:
            start = time.perf_counter_ns()
            turn.advance(data["ctc"][i, :end])
            elapsed = (time.perf_counter_ns()-start)/1e6
            if i >= 0:
                ms.append(round(elapsed, 5))
                steps.append(turn.depths[-1] or 0)
    return dict(ms=ms, depths=steps)


def signature(path):
    digest = hashlib.sha256()
    for module in ("model", "evaluate2", "adapter", "data", "infer", "corpus2", "train"):
        digest.update(Path(__file__).with_name(module + ".py").read_bytes())
    for name in ("weights.safetensors", "metrics.json"):
        digest.update((path/name).read_bytes())
    digest.update(json.dumps(SPLITS).encode())
    return digest.hexdigest()


def measure(path, bundle, timings):
    vocab, fingerprints, data = bundle
    meta = json.loads((path/"metrics.json").read_text())
    if meta["vocab"] != vocab or meta["corpus"] != fingerprints:
        raise ValueError(f"Corpus changed for {path}")
    sha = signature(path)
    state_path = path/"scores2.json"
    detail_path = path/"responses2.npz"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    model = None
    if state.get("signature") != sha or not detail_path.exists():
        model = Recognizer(path)
        scores, hist, outputs = {}, {}, {}
        start = time.perf_counter()
        for k, value in data.items():
            scores[k], hist[k], stored = score(model, value, k)
            outputs.update({k+"_"+field: arr for field,arr in stored.items()})
        np.savez_compressed(detail_path, **outputs)
        state = dict(signature=sha, scores=scores, hist=hist)
        print(path.name, "robust", scores["test"]["robust"], scores["transfer"]["robust"],
              "elapsed", round(time.perf_counter()-start,2), flush=True)
    if timings and "timing" not in state:
        model = model or Recognizer(path)
        state["timing"] = benchmark(model, data["test"][1])
    tmp = path / "scores2.tmp"
    tmp.write_text(json.dumps(state)+"\n")
    tmp.replace(state_path)
    return meta, state


def collect(root, out, *, timings=True, allow_partial=False):
    found = {p.parent.name: p.parent for p in root.glob("*/metrics.json")}
    keys = [f"{lang}-{arm}-{seed}" for seed in SEEDS for arm in ARMS for lang in ("ru", "en")]
    if not found or (not allow_partial and set(found) != set(keys)):
        raise ValueError(f"Expected {len(keys)} runs, found {len(found)}")
    out.mkdir(parents=True, exist_ok=True)
    prepared, rows, details, answers = {}, [], {}, {}
    for key in keys:
        if key not in found:
            continue
        path = found[key]
        lang = key.split("-")[0]
        if lang not in prepared:
            prepared[lang] = prepare(lang)
        meta, state = measure(path, prepared[lang], timings)
        assert f"{meta['lang']}-{meta['arm']}-{meta['seed']}" == key
        scores = state["scores"]
        row = {k: meta[k] for k in ("lang", "arm", "seed", "params", "seconds")}
        row.update(scores["test"])
        row.update({"transfer_"+k: v for k,v in scores["transfer"].items()})
        if timings:
            ts = state["timing"]
            row.update(p50_ms=round(float(np.median(ts["ms"])),4),
                       p95_ms=round(float(np.percentile(ts["ms"],95)),4),
                       timed_depth=round(float(np.mean(ts["depths"])),4))
        rows.append(row)
        details[key] = {**state, "training": {k:v for k,v in meta.items() if k != "vocab"}}
        with np.load(path/"responses2.npz", allow_pickle=False) as responses:
            for field in responses.files:
                answers[key+"_"+field] = responses[field]
    prefix = "partial-" if allow_partial or not timings else ""
    with (out / (prefix+"runs.csv")).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (out / (prefix+"detail.json")).write_text(json.dumps(details, ensure_ascii=False)+"\n")
    np.savez_compressed(out / (prefix+"responses.npz"), **answers)
    print("evaluated",len(rows),flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(".local/exp2"))
    p.add_argument("--out", type=Path, default=Path("results/exp2"))
    p.add_argument("--partial", action="store_true", help="Check available runs without timing on a busy GPU")
    args = p.parse_args()
    collect(args.root, args.out, timings=not args.partial, allow_partial=args.partial)
