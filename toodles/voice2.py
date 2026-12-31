"""Replay real speech against experiment 2 checkpoints under three packet schedules.

Exact matches count supported requests only. False calls count complete final
calls on unsupported requests. Changes compare final decisions on all requests.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from .adapter import text_matrix

FIELDS = ("lang", "arm", "seed", "n", "exact", "negatives", "false_calls",
          "double_exact", "double_changed", "single_exact", "single_changed",
          "greedy_exact", "double_false_calls", "single_false_calls", "greedy_false_calls")


def score(model, examples):
    from .rechunk import replay

    rows = []
    for name, reference, expected, packets in examples:
        # Packets are cumulative revisions. The last of each pair includes both.
        greedy = model.start()
        for _, transcript, _ in packets:
            answer = greedy.advance(text_matrix(transcript, model.vocab))
        rows.append(dict(name=name, reference=reference, transcript=transcript,
                         packets=len(packets), expected=expected,
                         ctc=replay(model, packets, 1), double=replay(model, packets, 2),
                         single=replay(model, packets, len(packets)), greedy=answer))
    return rows


def summarize(identity, config, rows):
    variant = config["variant"]
    invariant = variant in ("base", "slots") or (
        variant == "adaptive" and config.get("reset") and config.get("full_first"))
    positives = [r for r in rows if r["expected"]["status"] == "call"]
    negatives = [r for r in rows if r["expected"]["status"] != "call"]
    counts = dict(identity, n=len(positives), negatives=len(negatives))
    for key in ("ctc", "double", "single", "greedy"):
        prefix = "" if key == "ctc" else key + "_"
        counts[prefix + "exact"] = sum(r[key] == r["expected"] for r in positives)
        counts[prefix + "false_calls"] = sum(r[key]["status"] == "call" for r in negatives)
        if key in ("double", "single"):
            changed = [r["name"] for r in rows if r[key] != r["ctc"]]
            if invariant and changed:
                raise AssertionError(f"{identity}: {key} changed decisions for {changed}")
            counts[prefix + "changed"] = len(changed)
    return counts


def fingerprint(path, examples):
    """Invalidate a completed run on changes to code, weights or replayed inputs."""
    digest = hashlib.sha256()
    for module in ("voice2", "evaluate", "rechunk", "adapter", "data", "infer", "model"):
        digest.update(Path(__file__).with_name(module + ".py").read_bytes())
    digest.update(path.read_bytes())
    digest.update(path.with_name("weights.safetensors").read_bytes())
    for name, reference, expected, packets in examples:
        digest.update(json.dumps([name, reference, expected, len(packets)]).encode())
        for _, text, matrix in packets:
            digest.update(json.dumps([text, matrix.shape]).encode())
            digest.update(matrix.tobytes())
    return digest.hexdigest()


def run(root, out, force=False):
    from .evaluate import cases_for_speech
    from .infer import Recognizer

    paths = sorted(root.glob("*/metrics.json"))
    if not paths:
        raise ValueError(f"No checkpoints in {root}")
    recordings, summaries, details = {}, [], []
    for path in paths:
        meta = json.loads(path.read_text())
        identity = {k: meta[k] for k in ("lang", "arm", "seed")}
        key = meta["lang"], tuple(meta["vocab"])
        if key not in recordings:
            recordings[key] = list(cases_for_speech(meta["lang"], meta["vocab"]))
            if not recordings[key] or any(not packets for *_, packets in recordings[key]):
                raise ValueError(f"Missing speech packets for {meta['lang']}")
        examples = recordings[key]
        signature = fingerprint(path, examples)
        cache = path.with_name("voice.json")
        saved = json.loads(cache.read_text()) if cache.exists() and not force else {}
        reuse = saved.get("signature") == signature
        rows = saved["rows"] if reuse else score(Recognizer(path.parent), examples)
        summary = summarize(identity, meta["config"], rows)
        if not reuse:
            # Only publish complete, checked results. Never resume mid-utterance.
            tmp = cache.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(signature=signature, rows=rows), ensure_ascii=False))
            tmp.replace(cache)
        summaries.append(summary)
        details.extend({**identity, **row} for row in rows)
        print(path.parent.name, "cached" if reuse else "scored", summary, flush=True)

    out.mkdir(parents=True, exist_ok=True)
    with (out / "voice.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(summaries)
    with (out / "voice.jsonl").open("w") as stream:
        for row in details:
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=stream)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local/exp2"))
    parser.add_argument("--out", type=Path, default=Path("results/exp2"))
    parser.add_argument("--force", action="store_true", help="Ignore per-checkpoint voice.json caches")
    args = parser.parse_args()
    run(args.root, args.out, args.force)
