"""Original TACT on the frozen English queries for experiment 34."""
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from benchmarks.compare8 import assess, metrics, percentiles, runner, save
from benchmarks.natural34 import cases
from benchmarks.report9 import both_correct
from benchmarks.tact10 import fingerprint

OUT = Path("results/exp34/natural-tact-en.json")


def run(rows=None, path=OUT):
    if rows is None:
        rows = cases("en")
    bind, meta = runner("tact")
    groups = defaultdict(list)
    for row in rows:
        groups[fingerprint(row["tools"])].append(row)
    results = []
    for i, batch in enumerate(groups.values()):
        predict = bind("en", batch[0]["tools"])
        if not i:
            predict(batch[0]["text"])
        for row in batch:
            start = perf_counter()
            got = predict(row["text"])
            elapsed = round((perf_counter() - start) * 1000, 4)
            results.append(dict(id=row["id"], target=row["target"], group=row["group"],
                                prediction=got, ms=elapsed, **assess(row, got)))
        if (i + 1) % 16 == 0:
            print("TACT", i + 1, len(groups), "catalogs", flush=True)
    stats = dict(**metrics(results), both=both_correct(results),
                 query_ms=percentiles([r["ms"] for r in results]))
    save(path, dict(input_hash=fingerprint(rows), meta=meta, summary=stats, results=results))


if __name__ == "__main__":
    run()
