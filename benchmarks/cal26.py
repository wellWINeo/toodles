"""Calibrate only against older requests, with separate control and release arms."""
import numpy as np
from benchmarks.fit14 import measure,stats,threshold
from benchmarks.fit26 import VARIANTS
from benchmarks.pair26 import adjust
from benchmarks.dev26 import CACHE,DEV


def read_dev(lang):
    with np.load(CACHE/f"base-{lang}.npz") as f:
        n=len(f["hits"])
        d={k:f[k][:n] for k in ("hits","valid","y","live","fold","flags","side","diff","x")}
    assert np.count_nonzero(d["y"]<0)==3696
    return d


def cut(v,mask,limit):
    return threshold({k:w[mask] for k,w in v.items()},limit)


def profile(d,v,threshold):
    return dict(cut=threshold,**stats(v,threshold),by_catalog={
        str(j):stats(v,threshold,d["fold"]==j) for j in DEV})


def detail(d,trial):
    v=trial.pop("scores")
    f=d["fold"]
    cuts=dict(strict=trial.pop("cut"),pool=cut(v,f>=18,89),cautious=cut(v,f>=18,54),
              robust=max(cut(v,f==j,11) for j in range(18,26)),latest=cut(v,f>=24,22),raw=0.)
    return dict(**trial,**{k:profile(d,v,t) for k,t in cuts.items()})


def sweep(d,z,tag,weights):
    f=d["fold"]
    for a,b in [(0.,0.),(.75,1.),(1.5,1.5)]:
        for c in (0.,.75,1.5):
            for e in ((0.,) if tag=="local" else (0.,1.5,3.)):
                for p in (0.,.3,.65):
                    coeff=(a,b,c,p,e)
                    values=adjust(d["x"],z,d["flags"],d["side"],d["diff"],coeff)
                    v=measure(d,values)
                    # Keep a guard against lowering cutoffs through vocabulary coverage
                    # alone. The most recent pair postdates the attribute vocabulary.
                    before=measure(d,values+p*d["side"][...,0]) if p else v
                    t=max(cut(v,f>=18,79),cut(before,f>=18,92),cut(v,f>=24,22))
                    recent=stats(v,t,f>=18)
                    by=[stats(v,t,f==i) for i in range(18,26)]
                    latest=stats(v,t,f>=24)
                    value=(recent["hits"]+.20*stats(v,t,f<18)["hits"]+.50*latest["hits"]
                           +.50*min(r["hits"] for r in by)-sum(max(0,r["false"]-11) for r in by))
                    yield dict(weights=weights,tag=tag,penalties=coeff,utility=round(value,4),
                               recent=recent,by=[(r["hits"],r["false"]) for r in by],cut=t,scores=v)


def all_profiles(lang,d):
    heads={k:np.load(CACHE/f"{lang}-{k}.npy") for k in VARIANTS if (CACHE/f"{lang}-{k}.npy").exists()}
    groups={k:{k:1.} for k in heads}
    for key,pair in [("blend",("plain","hard","close")),("mined",("hard","reject","close")),
                     ("dual",("plain","close")),("mixed",("hard","properties"))]:
        if all(k in heads for k in pair):
            groups[key]={k:1./len(pair) for k in pair}
    out={}
    for tag,group in groups.items():
        w=[0.] if tag=="local" else [.2] if tag in VARIANTS else [.1,.25,.4]
        trials=[]
        for alpha in w:
            weights={k:(1.-alpha)*val for k,val in group.items()}
            if alpha:
                weights["local"]=alpha
            z=sum(heads[k]*v for k,v in weights.items())
            top=max(sweep(d,z,tag,weights),key=lambda r:(r["utility"],-sum(r["penalties"])))
            trials.append(detail(d,top))
        out[tag]=max(trials,key=lambda r:r["utility"])
    return out


if __name__=="__main__":
    for lang in ("en","ru"):
        for tag,r in all_profiles(lang,read_dev(lang)).items():
            print(lang,tag,r["utility"],r["penalties"],r["by"],flush=True)

