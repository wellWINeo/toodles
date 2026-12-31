"""Measure thresholds at a fixed false-call budget across previous tool families."""
import numpy as np
from benchmarks.dev32 import CACHE
from benchmarks.fit32 import TAGS
from benchmarks.fit14 import measure,stats
from benchmarks.cal26 import cut


def thresholds(d,v):
    f=d['fold']
    balanced=max(cut(v,f>=18,116),cut(v,f>=26,48))
    safe=max(cut(v,f>=18,96),cut(v,f>=26,39))
    robust=max(cut(v,f==i,11) for i in range(18,32))
    return dict(strict=min(safe,robust),balanced=balanced,cautious=max(safe,cut(v,f>=26,31)),
                robust=robust,
                pool=cut(v,f>=18,156),raw=0.)


def profile(d,v,t):
    f=d['fold']
    return dict(cut=t,**stats(v,t),by_catalog={str(j):stats(v,t,f==j) for j in np.unique(f)})


def all_profiles(lang):
    d=dict(np.load(CACHE/f"trial-{lang}.npz"))
    f=d["fold"]
    out={}
    for tag in (*TAGS,"old"):
        trials=[]
        for scale in ((0.,) if tag=="old" else (.2,.4,.6,.85,1.15,1.5)):
            for support in ((0.,) if not scale else (0.,.5,1.)):
                z=d['base']
                if scale:
                    a=d[tag]
                    z=z+scale*(np.minimum(a,0.)+support*np.maximum(a,0.))
                v=measure(d,z)
                ts=thresholds(d,v)
                t=ts['strict']
                by=[stats(v,t,f==i) for i in range(18,32)]
                total=(stats(v,t,f>=18)["hits"]+stats(v,t,f>=26)["hits"]+
                       .15*stats(v,t,f<18)["hits"]+.7*min(r['hits'] for r in by)-
                       3*sum(max(0,r["false"]-11) for r in by))
                trials.append(dict(tag=tag,scale=scale,support=support,utility=round(total,4),
                    by=[(r["hits"],r["false"]) for r in by],v=v,cuts=ts))
        win=max(trials,key=lambda r:r["utility"])
        v=win.pop("v")
        ts=win.pop("cuts")
        out[tag]=dict(**win,**{k:profile(d,v,t) for k,t in ts.items()})
    return out


if __name__=="__main__":
    for lang in ("en","ru"):
        for tag,r in all_profiles(lang).items():
            print(lang,tag,r['utility'],r['scale'],r['support'],round(r['strict']['cut'],3),r['by'][-6:])
