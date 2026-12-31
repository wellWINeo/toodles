"""Post-hoc projection of a second STT pass on rejected commands, without gold labels."""
from collections import Counter

import numpy as np

from benchmarks.asr8 import OUT, read, write


def simulate(primary, fallback):
    """Always keep a complete first call. Retry all other statuses once."""
    data = []
    for left,right in zip(primary, fallback, strict=True):
        if left["pcm"] != right["pcm"] or left["uid"] != right["uid"]:
            raise ValueError("Mismatched audio")
        retry = left["predicted"]["status"] != "call"
        result = right if retry else left
        # Sum measured STT tail latencies. Excludes parsing, transport and VAD.
        data.append(dict(key=left["key"], retry=retry, predicted=result["predicted"],
                         estimated_ms=1000*(left["flush"]+(right["flush"] if retry else 0.))))
    return data


def run():
    records = read(OUT/"english.json")["records"]
    output = {}
    for mode in ("wav", "vad"):
        primary = records["kroko-"+mode]
        rows = simulate(primary, records["hybrid-"+mode])
        correct = Counter()
        for pred, sample in zip(rows, primary, strict=True):
            gold = sample["expected"]
            hit = pred["predicted"] == gold
            if gold["status"]=="call":
                correct["calls"] += 1
                correct["hits"] += hit
                correct["gained"] += hit and pred["retry"]
            else:
                correct["negatives"] += 1
                correct["false_calls"] += pred["predicted"]["status"] == "call"
        stats = dict(correct, retry=sum(r["retry"] for r in rows),
                     estimated_ms_p50_p95=np.percentile([r["estimated_ms"] for r in rows], [50,95]).tolist())
        output[mode] = dict(stats=stats, items=rows)
        print(mode, stats)
    write(OUT/"retry.json", output)


if __name__ == "__main__":
    run()
