"""Evaluate without seeing the external catalog. One scalar cutoff per language."""
import numpy as np
from pathlib import Path
from benchmarks.pair16 import score
from benchmarks.dev16 import CACHE,DEV,OUT
from benchmarks.fit14 import measure,stats,threshold
from benchmarks.fit16 import CONFIGS
from benchmarks.compare8 import digest,save

TARGET={"en":433,"ru":340}
LIMIT=72  # floor(1456 * .05)


def dev(lang):
    with np.load(CACHE/f"dev-{lang}.npz") as f:
        d={k:f[k] for k in f.files if k!="x"}
    with np.load(CACHE/f"enriched-{lang}.npz") as f:
        d["x"]=f["x"][f["fold"]>0]
    assert d["slots"]==digest(Path("benchmarks/slots16.py"))
    assert (d["y"]<0).sum()==1456
    return d


def profile(d,v,cut):
    return dict(cut=cut,**stats(v,cut),by_catalog={str(k):stats(v,cut,d["fold"]==k) for k in DEV})


def calibrate(d,scores,target):
    v=measure(d,scores)
    best=np.sort(v["score"][v["hit"]])[::-1]
    worst=max(threshold({k:a[d["fold"]==fold] for k,a in v.items()},
                        int((v["negative"]&(d["fold"]==fold)).sum())//20) for fold in DEV)
    result={"strict":threshold(v,60),"pool":threshold(v,LIMIT),"cautious":threshold(v,40),
            "robust":worst,"raw":0.}
    if np.isfinite(best[target-1]):
        result["recall"]=float(best[target-1])
    return {k:profile(d,v,cut) for k,cut in result.items()}


def sweep(lang,d):
    for tag in CONFIGS:
        path=CACHE/f"{lang}-{tag}.npy"
        if not path.exists():
            continue
        raw=np.load(path)
        for p in (0.,.5,1.,1.5,2.,2.5):
            for s in (0.,1.,2.):
                for u in (0.,.5,1.,1.5,2.,2.5):
                    modes=calibrate(d,score(d["x"],raw,p,s,u),TARGET[lang])
                    yield dict(tag=tag,p=p,s=s,u=u,**modes)


def objective(row):
    a=row["strict"]
    return a["hits"],-a["false"],-a["attempt"],-row["p"],-row["s"],-row["u"]


def report(lang):
    d=dev(lang)
    trials=list(sweep(lang,d))
    for tag in CONFIGS:
        local=[r for r in trials if r["tag"]==tag]
        if not local: continue
        a=max(local,key=objective)
        print(lang,tag,local[0]["strict"]["hits"],"→",a["strict"]["hits"],a["strict"]["false"],
              a.get("recall",{}).get("false"),a["p"],a["s"],a["u"],"raw",a["raw"]["hits"],a["raw"]["false"])
    return trials


if __name__=="__main__":
    for lang in ("en","ru"):
        report(lang)

