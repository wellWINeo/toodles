"""Evaluate saved models. Pick representative checkpoints by validation only."""
import argparse
import csv
import json
from pathlib import Path
import time

import mlx.core as mx
import numpy as np

from .adapter import recording, text_matrix
from .data import LANGUAGES, NONE, arrays, dataset, result
from .infer import Recognizer
from .model import predictions
from .train import evaluate


def benchmark(model, data, n=48):
    """Synchronous Metal, batch 1. Excludes speech detection, STT and schema encoding."""
    timings = {"final_only": [], "draft": [], "last": []}
    depths = []
    for i in range(-4, n):
        def step(turn, j):
            start = time.perf_counter_ns()
            answer = turn.advance(data["ctc"][i, :data["ends"][i, j]])
            duration = (time.perf_counter_ns() - start) / 1e6
            return answer, duration
        turn = model.start()
        _, first = step(turn, 0)
        step(turn, 1)
        _, last = step(turn, 2)
        _, once = step(model.start(), 2)
        if i >= 0:
            timings["draft"].append(first)
            timings["last"].append(last)
            timings["final_only"].append(once)
            if model.net.cfg.variant == "adaptive":
                for depth in turn.depths:
                    depths.append(depth)
    report = {name: [round(float(t), 4) for t in values] for name, values in timings.items()}
    if depths:
        report["depths"] = np.bincount(depths, minlength=3).tolist()
    return report


def cases_for_speech(lang, vocab):
    if lang == "en":
        # All twelve recordings, including the four unsupported requests. The latter
        # are scored separately as unsafe if they generate a complete call.
        refs = json.loads(Path("speech/en/commands.json").read_text())
        rooms = {227: (1, 1), 860: (2, 2), 5582: (1, 2), 6329: (1, 2),
                 7376: (1, 2), 8347: (3, 2), 9801: (2, 2), 9820: (1, 2)}
        for stem, sample in refs.items():
            row = int(stem.split("-")[1])
            y = (3, 0, 0, *rooms[row]) if row in rooms else NONE
            path = Path(".local/en") / (stem + ".npz")
            yield stem, sample["reference"], result(y), list(recording(path, vocab, lang))
    else:
        for folder in ("shots", "golos"):
            root = Path(".local/ru") / folder
            for sample in json.loads((root / "manifest.json").read_text()):
                path = root / sample["file"]
                yield folder+"-"+path.stem, sample.get("reference"), result(sample.get("label", NONE)), list(recording(path, vocab, lang))


def speech(model, examples):
    rows = []
    for name, ref, expected, packets in examples:
        soft, hard = model.start(), model.start()
        trace = []
        for t, transcript, x in packets:
            current = soft.advance(x)
            greedy = hard.advance(text_matrix(transcript, model.vocab))
            if transcript and (not trace or trace[-1]["text"] != transcript):
                trace.append({"t": round(t, 3), "text": transcript, "prediction": current})
        oracle = model.start().advance(text_matrix(ref, model.vocab)) if ref else None
        rows.append(dict(name=name, reference=ref, expected=expected, transcript=transcript,
                         ctc=current, greedy=greedy, reference_prediction=oracle, trace=trace))
    return rows


def alternate(model, data, cases):
    # Final decisions with no drafts, then two other cuts of exactly the same input.
    ends = data["ends"][:, -1:]
    reshaped = np.concatenate([np.ones_like(ends), ends-1, ends], 1)
    results = {}
    for key, boundaries in (("single", ends), ("shifted", reshaped)):
        hits = 0
        for i in range(0, len(cases), 64):
            sl = slice(i, i + 64)
            scores, _ = model.net(mx.array(data["ctc"][sl]), mx.array(boundaries[sl]),
                                  mx.array(model.ids))
            for label, pred in zip(data["y"][sl, -1], np.asarray(predictions(scores))[:, -1], strict=True):
                hits += int(result(label) == result(pred))
        results[key] = hits
    return results


def validate_checkpoint(model, data, cases, saved):
    # Rebuild test tensors, re-run the weights and check the reported results.
    assert evaluate(model.net, data, mx.array(model.ids), cases) == saved["test"]
    scores, _ = model.net(mx.array(data["ctc"][:4]), mx.array(data["ends"][:4]), mx.array(model.ids))
    expected = np.asarray(predictions(scores))
    for i in range(4):
        turn = model.start()
        for j, end in enumerate(data["ends"][i]):
            if turn.advance(data["ctc"][i, :end]) != result(expected[i, j]):
                raise AssertionError(f"Incremental/batch mismatch {i}, {j}")


def run(root, out, with_audio):
    out.mkdir(parents=True, exist_ok=True)
    stats, summary, audio = {}, [], {}
    for lang in LANGUAGES:
        paths = sorted(root.glob(lang+"-*/metrics.json"))
        if not paths:
            raise ValueError(f"No {lang} checkpoints in {root}")
        split = dataset(lang)
        vocab = json.loads(paths[0].read_text())["vocab"]
        data = arrays(split["test"], vocab, 184)
        recordings = list(cases_for_speech(lang, vocab)) if with_audio else []
        for path in paths:
            name = path.parent.name
            saved = json.loads(path.read_text())
            model = Recognizer(path.parent)
            assert model.vocab == vocab
            validate_checkpoint(model, data, split["test"], saved)
            check = alternate(model, data, split["test"])
            latency = benchmark(model, data)
            stats[name] = dict(metrics=saved, ms=latency)
            m = saved["test"]
            row = dict(name=name, lang=lang, seed=saved["seed"], variant=model.net.cfg.variant,
                       params=saved["params"], best_dev=saved["best_dev"], best_step=saved["best_step"],
                       seconds=round(saved["seconds"], 2), peak_mib=round(saved["peak_bytes"]/2**20, 1),
                       **{k: v["exact"] for k, v in m.items()}, **check,
                       trajectory=m["ctc"]["trajectory"], corrected=m["ctc"]["corrected"],
                       corrections=m["ctc"]["corrections"], false_calls=m["ctc"]["false_calls"],
                       negatives=m["ctc"]["negatives"], cancel_calls=m["ctc"]["cancel_calls"],
                       cancels=m["ctc"]["cancels"], pairs=saved["pairs"]["text"]["exact"])
            for part in ("last", "final_only", "draft"):
                for p in (50, 95):
                    row[f"{part}_p{p}_ms"] = round(float(np.percentile(latency[part], p)), 3)
            if recordings:
                cases = speech(model, recordings)
                audio[name] = cases
                pos = [c for c in cases if c["expected"]["status"] == "call"]
                neg = [c for c in cases if c["expected"]["status"] != "call"]
                for key in ("ctc", "greedy", "reference_prediction"):
                    row["real_" + key] = sum(c[key] == c["expected"] for c in pos)
                row["real_n"] = len(pos)
                row["real_false"] = sum(c["ctc"]["status"] == "call" for c in neg)
                row["real_neg"] = len(neg)
            summary.append(row)
            print(name, row["ctc"], row["shifted"], row["last_p95_ms"], row.get("real_ctc"), flush=True)
    with (out / "runs.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
    for name, content in (("detail", stats), ("speech", audio)):
        if content:
            (out / (name+".json")).write_text(json.dumps(content, ensure_ascii=False, separators=(",",":"))+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(".local/main"))
    p.add_argument("--out", type=Path, default=Path("results/main"))
    p.add_argument("--speech", action="store_true")
    args = p.parse_args()
    run(args.root, args.out, args.speech)
