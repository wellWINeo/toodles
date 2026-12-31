"""Agreement head and transfer calibration on previous out-of-fold predictions."""
from benchmarks.fit14 import measure,stats,threshold
from benchmarks.fit22 import CONFIGS,get
from benchmarks.dev22 import DEV,CACHE
import numpy as np


from benchmarks.pair22 import score,penalties


def cutoffs(v,fold):
    def cut(mask,n):
        return threshold({k:w[mask] for k,w in v.items()},n)
    return dict(strict=cut(fold>=18,34),pool=cut(fold>=18,44),cautious=cut(fold>=18,25),
                robust=max(cut(fold==j,11) for j in (18,19,20,21)),
                broad=cut(fold>=15,59),raw=0.)


def profile(d,v,cut):
    return dict(cut=cut,**stats(v,cut),by_catalog={str(k):stats(v,cut,d["fold"]==k) for k in DEV})


def trials(d,head,tag):
    a,b=d["past"],d["values"]
    f=d["fold"]
    bad=penalties(d["flags"])
    for weight in (0.,.15,.35,.55,.75):
        for mix in ((.25,.5,.75,1.) if tag!="blend" else (0.,)):
            if mix==1. and weight:
                continue
            for penalty in (0.,.65,1.3,2.,3.):
                value=score(a,b,head,weight,mix,bad,penalty)
                v=measure(d,value)
                cuts=cutoffs(v,f)
                s=cuts["strict"]
                by=[stats(v,s,f==j) for j in (18,19,20,21)]
                recent=stats(v,s,f>=18)
                middle=stats(v,s,(f>=15)&(f<18))
                # Optimise tool selection, independent of in-sample field successes.
                total=(recent["selected"]+.5*min(r["selected"] for r in by)+
                       .45*middle["selected"]+.12*stats(v,s)["selected"]-
                       2.*sum(max(0,r["false"]-10) for r in by))
                yield dict(tag=tag,weight=weight,mix=mix,penalty=penalty,utility=round(total,4),
                           recent=recent,by=[(r["selected"],r["false"]) for r in by],
                           **{k:profile(d,v,c) for k,c in cuts.items()})


def all_profiles(lang,d):
    heads={k:np.load(CACHE/f"{lang}-{k}.npy") for k in CONFIGS if (CACHE/f"{lang}-{k}.npy").exists()}
    if len(heads)==len(CONFIGS):
        heads["average"]=sum(heads.values())/len(heads)
    heads["blend"]=np.zeros_like(d["past"])
    return {k:max(trials(d,v,k),key=lambda r:(r["utility"],-r["penalty"])) for k,v in heads.items()}


if __name__=="__main__":
    for lang in ("en","ru"):
        for k,r in all_profiles(lang,get(lang)).items():
            print(lang,k,r["weight"],r["mix"],r["penalty"],r["utility"],r["by"],r["recent"]["selected"],flush=True)

