"""Cross-catalog selection with explicit stress on recent domains and transfer."""
from benchmarks.fit14 import measure,stats,threshold
from benchmarks.fit24 import CONFIGS,get
from benchmarks.dev24 import DEV,CACHE
import numpy as np


from benchmarks.pair24 import penalties,evidence


def cutoffs(v,fold):
    def cut(mask,n):
        return threshold({k:w[mask] for k,w in v.items()},n)
    return dict(strict=cut(fold>=18,51),pool=cut(fold>=18,67),cautious=cut(fold>=18,37),
                robust=max(cut(fold==j,11) for j in range(18,24)),
                latest=cut(fold>=22,22),raw=0.)


def profile(d,v,cut):
    return dict(cut=cut,**stats(v,cut),by_catalog={str(k):stats(v,cut,d["fold"]==k) for k in DEV})


def trials(d,head,tag,weights):
    f=d["fold"]
    bad=penalties(d["flags"])
    gain=evidence(d["diff"])
    for weight in (0.,.20,.40):
        for penalty in (0.,.75,1.5,2.5):
            for bonus in ((0.,) if tag=="uncoupled" else (0.,.65,1.5,3.)):
                value=(1.-weight)*head+weight*d["values"]-penalty*bad+bonus*gain
                v=measure(d,value)
                cuts=cutoffs(v,f)
                s=cuts["strict"]
                by=[stats(v,s,f==j) for j in range(18,24)]
                recent=stats(v,s,f>=18)
                middle=stats(v,s,(f>=15)&(f<18))
                total=(recent["selected"]+.5*min(r["selected"] for r in by)+
                       .35*middle["selected"]+.1*stats(v,s)["selected"]-
                       1.5*sum(max(0,r["false"]-11) for r in by))
                yield dict(tag=tag,weight=weight,weights=weights,penalty=penalty,bonus=bonus,
                           utility=round(total,4),recent=recent,
                           by=[(r["selected"],r["false"]) for r in by],
                           **{k:profile(d,v,c) for k,c in cuts.items()})


def all_profiles(lang,d):
    heads={k:np.load(CACHE/f"{lang}-{k}.npy") for k in CONFIGS}
    params={k:{k:1.} for k in heads}
    params["average"]={k:.25 for k in ("direct","scope","presence","recent")}
    params["dual"]={"direct":.5,"recent":.5}
    params["joint"]={"lean":.5,"scope":.25,"direct":.25}
    return {k:max(trials(d,sum(heads[t]*w for t,w in weights.items()),k,weights),
                  key=lambda r:(r["utility"],-r["penalty"]-r["bonus"])) for k,weights in params.items()}


if __name__=="__main__":
    for lang in ("en","ru"):
        for k,r in all_profiles(lang,get(lang)).items():
            print(lang,k,r["weight"],r["penalty"],r["bonus"],r["utility"],r["by"],r["recent"]["selected"],flush=True)

