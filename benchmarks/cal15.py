"""Calibrate from cross-fitted predictions. Do not import external test examples."""
import numpy as np
from benchmarks import slots15,scope15
from benchmarks.dev15 import CACHE,DEV,OUT,data,correctness,tokens
from benchmarks.fit14 import measure,stats,threshold
from benchmarks.fit15 import CONFIGS
from benchmarks.compare8 import save
from benchmarks.tact10 import fingerprint
from benchmarks.guard14 import eligible
from toodles.runtime import routing_text
from toodles.fields12 import resolve


def inputs(lang):
    with np.load(CACHE/f"dev-{lang}.npz") as f:
        d=dict(f)
    rows=data(lang)
    assert d["source"]==fingerprint(rows)
    text=[routing_text(tokens(r["text"],lang),lang) for r in rows]
    d["scope"]=np.vstack([scope15.costs(eligible(t,lang),r["tools"]) for t,r in zip(text,rows)])
    d["allowed"]=d["live"] & np.array([not scope15.CANCEL.search(t) for t in text])
    d["hits"],d["valid"]=correctness(rows,lang,slots15.resolve)
    d["prior"],d["orig"]=correctness(rows,lang,resolve)
    return d


def score(d,raw,p,s):
    return raw-p*d["x"][:,:,183].astype(float)-s*d["scope"]


def profile(d,v,cut,alt):
    return dict(cut=cut,**stats(v,cut),alt=stats(alt,cut),
                by_catalog={str(k):stats(v,cut,d["fold"]==k) for k in DEV})


def calibrate(d,raw,other,p,s,target):
    ix=np.arange(len(d["y"]))[:,None],d["keep"]
    aux={k:d[k][ix] for k in ("hits","valid","scope")}
    aux.update(x=d["alt"],y=d["other"],live=d["allowed"])
    v=measure(dict(d,live=d["allowed"]),score(d,raw,p,s))
    alt=measure(aux,score(aux,other,p,s))
    robust=max(threshold({k:a[d["fold"]==f] for k,a in v.items()},
                         int((v["negative"]&(d["fold"]==f)).sum())//20) for f in DEV)
    preserve=float(np.sort(v["score"][v["hit"]])[::-1][target-1])
    cuts=dict(strict=threshold(v,43),robust=robust,recall=preserve,cautious=threshold(v,30),pool=threshold(v,61))
    return {k:profile(d,v,cut,alt) for k,cut in cuts.items()}


def develop(lang):
    d=inputs(lang)
    np.savez(CACHE/f"calibrated-{lang}.npz",**d)
    with np.load(CACHE/f"scores-{lang}.npz") as f:
        scores=dict(f)
    old=measure(d,d["x"][:,:,0],old=True,original=True)
    ref=stats(old,float(d["cut"]))
    print(lang,"12.1",ref,"oracle",d["prior"].sum(),d["hits"].sum(),flush=True)
    trials=[]
    for tag in CONFIGS:
        for p in (0.,.5,1.,1.5,2.,2.5):
            for s in (0.,1.,2.):
                modes=calibrate(d,scores[tag],scores[tag+"-alt"],p,s,ref["hits"])
                trials.append(dict(tag=tag,p=p,s=s,**modes))
    for mode in ("strict","robust","cautious","pool"):
        best=max(trials,key=lambda t:t[mode]["hits"]+.2*t[mode]["alt"]["hits"])
        a=best[mode]
        print(mode,best["tag"],best["p"],best["s"],a["hits"],a["false"],a["alt"],[t["false"] for t in a["by_catalog"].values()],flush=True)
    save(CACHE/f"trials-{lang}.json",dict(baseline=ref,oracle_before=int(d["prior"].sum()),
         oracle=int(d["hits"].sum()),old_cut=threshold(old,61),trials=trials))


if __name__=="__main__":
    for lang in ("en","ru"):
        develop(lang)

