"""Frozen validation, model × policy. No threshold fitting or access to other menus."""
from collections import defaultdict
from copy import copy
from time import perf_counter
import json

import numpy as np

from benchmarks.ablation9 import Forced
from benchmarks.compare8 import OUT as PREVIOUS, assess, inputs, metrics, percentiles, save
from benchmarks.freeze11 import packages
from benchmarks.live11 import renamed
from benchmarks.novel11 import cases, catalog
from benchmarks.report9 import both_correct, read
from benchmarks.tact10 import fingerprint
from benchmarks.train11 import OUT
from toodles.compact11 import Engine
from toodles.runtime import Engine as Baseline


def run(engine,lang,rows,policy):
    groups = defaultdict(list)
    for row in rows:
        groups[fingerprint(row["tools"])].append(row)
    results,prep = [],[]
    for i,batch in enumerate(groups.values()):
        start = perf_counter()
        session = engine.open(lang,batch[0]["tools"])
        prep.append(1000*(perf_counter()-start))
        if policy not in ("base","oracle"):
            config = getattr(session.selector,"gate",session.selector.router.config)
            session.selector.threshold = config["cuts"][policy]
        if i==0:
            session.predict(batch[0]["text"])
        for row in batch:
            if policy=="oracle":
                if row["expected"]["status"]!="call":
                    continue
                session.selector = Forced(1+next(j for j,t in enumerate(row["tools"]) if t["name"]==row["target"]))
            start = perf_counter()
            got = session.predict(row["text"])
            elapsed = (perf_counter()-start)*1000
            results.append(dict(id=row["id"], target=row["target"], group=row["group"], prediction=got,
                                ms=round(elapsed,4),**assess(row,got)))
    summary = dict(**metrics(results),query_ms=percentiles([r["ms"] for r in results]),
                   bind_ms=percentiles(prep),groups={g:metrics([r for r in results if r["group"]==g])
                                                   for g in sorted({r["group"] for r in results})})
    if any(r["group"]=="missing" for r in results):
        summary["both"]=both_correct(results)
    return dict(input_hash=fingerprint(rows),summary=summary,results=results)


def validate(lang,rows,result):
    assert result["input_hash"]==fingerprint(rows)
    logs = {r["id"]:r for r in result["results"]}
    for r in rows:
        data = logs[r["id"]]
        assert all(data[k]==v for k,v in assess(r,data["prediction"]).items())
    assert len(rows)==len(logs)==len(result["results"])


def paired(lang,rows,left,right,source=catalog):
    from benchmarks.report9 import paired as counts
    validate(lang,rows,left)
    validate(lang,rows,right)
    a,b = ({r["id"]:r for r in t["results"]} for t in (left,right))
    names = [t["name"] for t in source(lang)]
    pairs = len(names)//2
    rng = np.random.default_rng(811)
    sampled = rng.integers(pairs,size=(10000,pairs))
    result = counts(a,b)
    for key in ("hit","false"):
        n = sum(r["positive"]==(key=="hit") for r in a.values())
        deltas = np.zeros(pairs)
        for r in rows:
            i = names.index(r["target"])//2
            deltas[i] += int(b[r["id"]][key])-int(a[r["id"]][key])
        ci = np.percentile(deltas[sampled].sum(1)/n*100,[2.5,97.5])
        result[key].update(diff_pp=round(float(deltas.sum()/n*100),3),per_pair=deltas.tolist(),
                           interval_pp=np.round(ci,3).tolist())
    return result


def display(lang,key,stats):
    print(lang,key,*[stats.get(k) for k in ("hits","selected","neg_false","neg_attempt","both","query_ms")],flush=True)


def main():
    frozen = read(OUT/"manifest.json")
    assert frozen["packages"]==packages()
    net = Engine()
    results = {}
    for lang in ("en","ru"):
        sample = cases(lang)
        stats = {}
        original = {}
        if lang=="en":
            original["TACT"] = read(OUT/"tact-en.json")
        for arm in ("mid","low","high","zero","open","oracle","renamed","reverse","base"):
            data = sample
            if arm=="renamed":
                data = [dict(r,**dict(zip(("tools","expected"),renamed(r["tools"],r["expected"])))) for r in sample]
            elif arm=="reverse":
                data = [dict(r,tools=r["tools"][::-1]) for r in sample]
            policy = "mid" if arm in ("renamed","reverse") else arm
            result = run(Baseline(normalize_timers=True) if arm=="base" else net,lang,data,policy)
            if arm!="oracle":
                validate(lang,data,result)
            if arm not in ("renamed","reverse","oracle"):
                original[arm] = result
            if arm=="reverse":
                ref={r["id"]:r["prediction"] for r in original["mid"]["results"]}
                assert all(ref[r["id"]]==r["prediction"] for r in result["results"])
            save(OUT/f"{lang}-{arm}.json",result)
            stats[arm] = result["summary"]
            display(lang,arm,result["summary"])
        if lang=="en":
            stats["TACT"] = original["TACT"]["summary"]
        diffs = {k+"→"+v:paired(lang,sample,original[k],original[v])
                 for k in ("base","TACT") if k in original for v in ("mid","low","high","zero","open")}
        results[lang] = dict(stats=stats,paired=diffs)
        save(OUT/"summary.json",results)
    for split in ("massive","official"):
        sample = inputs(split)
        stats = {}
        for arm in ("mid","low","high","zero","open"):
            result = run(net,"en",sample,arm)
            save(OUT/f"{split}-{arm}.json",result)
            stats[arm] = result["summary"]
            display("en/"+split,arm,result["summary"])
        for arm in ("tact","toodles"):
            trial = read(PREVIOUS/f"{arm}-{split}.json")
            validate("en",sample,dict(trial,input_hash=fingerprint(sample)))
            stats[arm] = trial["summary"]
        results[split]=dict(stats=stats)
    save(OUT/"summary.json",results)


if __name__=="__main__":
    main()
