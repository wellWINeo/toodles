"""Secondary paired check on opaque names, with unchanged descriptions for both systems."""
from benchmarks import novel12
from benchmarks.compare8 import runner, assess, metrics, save, percentiles
from benchmarks.live11 import renamed
from benchmarks.report9 import both_correct
from benchmarks.tact10 import fingerprint
from collections import defaultdict
from pathlib import Path
from time import perf_counter


def run():
    data = [dict(r,**dict(zip(("tools","expected"),renamed(r["tools"],r["expected"]))))
            for r in novel12.cases("en")]
    bind,meta = runner("tact")
    groups=defaultdict(list)
    for r in data:
        groups[fingerprint(r["tools"])].append(r)
    results=[]
    for i,group in enumerate(groups.values()):
        predict=bind("en",group[0]["tools"])
        if not i:
            predict(group[0]["text"])
        for r in group:
            start=perf_counter()
            got=predict(r["text"])
            results.append(dict(id=r["id"],group=r["group"],target=r["target"],prediction=got,
                                ms=round(1000*(perf_counter()-start),4),**assess(r,got)))
    summary=dict(**metrics(results),both=both_correct(results),query_ms=percentiles([r["ms"] for r in results]))
    print(summary)
    save(Path("results/exp12/tact-renamed.json"),dict(meta=meta,results=results,summary=summary,input_hash=fingerprint(data)))


if __name__=="__main__":
    run()
