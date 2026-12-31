"""Original TACT predictions on the same fresh English catalog, no examples."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from time import perf_counter

from benchmarks.compare8 import assess, metrics, percentiles, runner, save
from benchmarks.novel10 import cases
from benchmarks.report9 import both_correct

OUT = Path("results/exp10")


def fingerprint(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def run():
    data = cases("en")
    bind, meta = runner("tact")
    groups = defaultdict(list)
    for row in data:
        groups[fingerprint(row["tools"])].append(row)
    result = []
    for i, batch in enumerate(groups.values()):
        predict = bind("en",batch[0]["tools"])
        if not i:
            predict(batch[0]["text"])
        for row in batch:
            start = perf_counter()
            got = predict(row["text"])
            time_ms = round((perf_counter()-start)*1000,4)
            result.append(dict(id=row["id"], target=row["target"], group=row["group"], prediction=got,
                               ms=time_ms, **assess(row,got)))
        if (i+1)%12 == 0:
            print("TACT",i+1,len(groups),"catalogs",flush=True)
    stats = dict(**metrics(result),both=both_correct(result),
                 query_ms=percentiles([r["ms"] for r in result]))
    save(OUT/"tact-en.json",dict(input_hash=fingerprint(data), meta=meta, summary=stats, results=result))


if __name__=="__main__":
    run()
