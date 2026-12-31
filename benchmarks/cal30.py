"""Calibrate contextual evidence separately for sparse and full menus."""
import numpy as np
from benchmarks import fit28,pair28,dev26
from benchmarks.fit30 import CONFIGS
from benchmarks.dev30 import CACHE
from benchmarks.fit14 import measure,stats
from benchmarks.cal26 import cut,profile


def dev(lang,n):
    d=dict(np.load(CACHE/f"cross-{lang}-{n}.npz"))
    d["y"]=np.where(d["labels"].any(1),d["labels"].argmax(1),-1)
    if n==10:
        src=dict(np.load(fit28.CACHE/f"trial-{lang}.npz"))
        with np.load(pair28.ROOT/f"{lang}.npz") as m:
            assert str(m["tag"])=="topic"
            d["base"]=pair28.score(src["base"],src["solo"],src["topic"],m["scale"],100.,m["extra"],m["guard"])
    return d


def summarize(d,z,n):
    v=measure(d,z)
    f=d["fold"]
    wide=n==10
    s=max(cut(v,f>=18,65 if wide else 52),cut(v,f>=24,17 if wide else 14))
    by=[stats(v,s,f==j) for j in range(18,26)]
    total=(stats(v,s,f>=18)["hits"]+.35*stats(v,s,f>=24)["hits"]+.2*stats(v,s,f<18)["hits"]
           +.45*min(r["hits"] for r in by)-2*sum(max(0,r["false"]-11) for r in by))
    cuts=dict(strict=s,pool=cut(v,f>=18,89),cautious=max(s,cut(v,f>=18,43)),
              robust=max(cut(v,f==j,11) for j in range(18,26)),latest=cut(v,f>=24,22),raw=0.)
    return dict(utility=round(total,4),by=[(r["hits"],r["false"]) for r in by],
                **{name:profile(d,v,t) for name,t in cuts.items()})


def all_profiles(lang):
    datasets={n:dev(lang,n) for n in (2,4,8,10)}
    out={}
    for tag in CONFIGS:
        tables={n:summarize(d,d[tag],n) for n,d in datasets.items() if n!=10}
        d=datasets[10]
        trials=[]
        for w in (0.,.10,.25,.40):
            v=(1.-w)*d["base"]+w*(d[tag]-2.)
            trials.append(dict(weight=w,**summarize(d,v,10)))
        big=max(trials,key=lambda r:r["utility"])
        utility=big["utility"]+.2*sum(t["utility"] for t in tables.values())
        out[tag]=dict(tag=tag,small=tables,large=big,weight=big["weight"],utility=round(utility,4),
                      **{k:big[k] for k in ("strict","pool","cautious","robust","latest","raw")})
    return out


if __name__=="__main__":
    for lang in ("en","ru"):
        for tag,r in all_profiles(lang).items():
            print(lang,tag,r["weight"],r["utility"],round(r["strict"]["cut"],3),r["large"]["by"])

