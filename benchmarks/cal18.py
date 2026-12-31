"""Cross-fitted calibration on previous catalogs. No external test imports."""
from pathlib import Path
import numpy as np
from benchmarks.compare8 import digest
from benchmarks.dev18 import CACHE,DEV,OUT
from benchmarks.fit14 import measure,stats,threshold
from benchmarks.fit18 import VARIANTS
from benchmarks.pair18 import margin
from benchmarks.report9 import read


def target(lang):
    # Cross-fitted Compact 15 on 8,10-14 plus its independent scores on 15-17.
    a=read(Path(f"results/exp15/dev-{lang}.json"))["chosen"]["strict"]["hits"]
    b=read(Path("results/exp15/summary.json"))[lang]["stats"]["strict"]["hits"]
    c=read(Path("results/exp16/combined.json"))[lang]["stats"]["prev"]["hits"]
    return a+b+c


def dev(lang):
    with np.load(CACHE/f"dev-{lang}.npz") as f:
        d={k:f[k] for k in f.files if k!="x"}
    with np.load(CACHE/f"full-{lang}.npz") as f:
        for name in ("contrast","coverage"):
            assert f[name]==digest(Path(f"benchmarks/{name}18.py")),name
        d["x"]=f["x"][f["fold"]>0]
    assert d["slots"]==digest(Path("benchmarks/slots18.py"))
    assert (d["y"]<0).sum()==1904
    return d


def grid():
    for old in ((0.,0.,0.),(.5,1.,1.),(1.,1.,2.),(1.5,2.,2.),(2.,2.,2.)):
        for residual in (0.,.5,1.,1.5):
            for clash in (0.,.5,1.,1.5,2.,2.5):
                yield (*old,residual,clash)


def profile(d,v,cut):
    return dict(cut=cut,**stats(v,cut),by_catalog={str(k):stats(v,cut,d["fold"]==k) for k in DEV})


def calibrate(d,scores,goal):
    v=measure(d,scores)
    best=np.sort(v["score"][v["hit"]])[::-1]
    worst=max(threshold({k:a[d["fold"]==fold] for k,a in v.items()},
                        int((v["negative"]&(d["fold"]==fold)).sum())//20) for fold in DEV)
    cuts={"pool":threshold(v,95),"strict":threshold(v,76),"cautious":threshold(v,57),
          "robust":worst,"raw":0.}
    if len(best)>=goal and np.isfinite(best[goal-1]):
        cuts["recall"]=float(best[goal-1])
    return {k:profile(d,v,cut) for k,cut in cuts.items()}


def objective(row,mode="strict"):
    a=row[mode]
    return a["hits"],-a["false"],-a["attempt"],-sum(row["penalties"])


def trials(lang,d,tag):
    raw=np.load(CACHE/f"{tag}.npy")
    goal=target(lang)
    for p in grid():
        modes=calibrate(d,margin(d["x"],raw,p),goal)
        yield dict(tag=tag,penalties=p,**modes)


def report(lang):
    d=dev(lang)
    print(lang,"target",target(lang))
    for variant in ("enriched","full"):
        for tag in VARIANTS:
            key=f"{variant}-{lang}-{tag}"
            if not (CACHE/f"{key}.npy").exists():
                continue
            batch=list(trials(lang,d,key))
            a=max(batch,key=objective)
            print(lang,variant,tag,batch[0]["strict"]["hits"],"→",
                  [a[k]["hits"] for k in ("pool","strict","cautious","robust")],
                  a.get("recall",{}).get("false"),a["penalties"],flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        report(lang)

