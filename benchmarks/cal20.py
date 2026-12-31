"""Cross-fitted operating points. Only previous catalogs are inputs."""
import numpy as np
from benchmarks.dev20 import CACHE,DEV
from benchmarks.fit14 import measure,stats,threshold
from benchmarks.pair18 import margin
from benchmarks.fit20 import VARIANTS


def dev(lang):
    with np.load(CACHE/f"dev-{lang}.npz") as f:
        d=dict(f)
    assert (d["y"]<0).sum()==2352
    return d


def raw(lang,tag,n):
    with np.load(CACHE/f"fit-{lang}-{tag}.npz") as f:
        return f["z"][:n],f["other"][:n]


def penalties():
    for old in ((0,0,0),(.5,1,1),(1,1,2),(2,2,2)):
        for residual in (0.,.75,1.5):
            for clash in (0.,.65,1.5,2.5):
                yield (*old,residual,clash)


def counts(v,cut,fold):
    return dict(cut=cut,**stats(v,cut),by_catalog={str(k):stats(v,cut,fold==k) for k in DEV})


def operating(d,z,p):
    f=d["fold"]
    value=margin(d["x"],z,p)
    v=measure(d,value)
    cuts=dict(strict=threshold(v,85),pool=threshold(v,117),cautious=threshold(v,59),raw=0.)
    cuts["robust"]=max(threshold({k:a[f==j] for k,a in v.items()},
                                 int((v["negative"]&(f==j)).sum())//20) for j in DEV)
    recent=f>=16
    cuts["recent"]=threshold({k:a[recent] for k,a in v.items()},33)
    return {k:counts(v,cut,f) for k,cut in cuts.items()}


def profiles(d,z,alt,tag,weight):
    f=d["fold"]
    result=[]
    for p in penalties():
        v=measure(d,margin(d["x"],z,p))
        cut=threshold(v,85)
        base=stats(v,cut)
        other=stats(measure(d,margin(d["x"],alt,p)),cut)
        recent=stats(v,cut,f>=16)
        utility=base["hits"]+.18*other["hits"]+.35*recent["hits"]-.70*recent["false"]
        result.append(dict(weights=weight,tag=tag,penalties=p,ordinary=base,other=other,
                           latest=recent,utility=round(utility,5)))
    best=max(result,key=lambda r:(r["utility"],-sum(r["penalties"])))
    return dict(**best,**operating(d,z,best["penalties"]))


def evaluate(lang):
    d=dev(lang)
    trials={}
    n=len(d["y"])
    q={}
    for tag in VARIANTS:
        if not (CACHE/f"fit-{lang}-{tag}.npz").exists():
            continue
        q[tag]=raw(lang,tag,n)
        trials[tag]=profiles(d,*q[tag],tag,{tag:1.})
    if "paired" in q:
        for tag in ("drop","relative"):
            if tag in q:
                for w in (.25,.5,.75,.9):
                    key=tag+str(w)
                    weights={"paired":1.-w,tag:w}
                    z,alt=[sum(q[k][j]*v for k,v in weights.items()) for j in (0,1)]
                    trials[key]=profiles(d,z,alt,key,weights)
    return trials


def show(lang,rows):
    for k,r in rows.items():
        print(lang,k,r["utility"],[r[t]["hits"] for t in ("pool","strict","recent","cautious","robust")],
              (r["latest"]["hits"],r["latest"]["false"]),r["other"]["hits"],r["penalties"],flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        show(lang,evaluate(lang))
