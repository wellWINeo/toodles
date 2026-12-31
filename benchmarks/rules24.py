"""Measure impact of the added qualifier prior independently of calibration."""
from pathlib import Path
import numpy as np
from benchmarks.dev24 import CACHE,data,tokens,DEV
from benchmarks.compare8 import digest
from benchmarks.facets24 import features
from benchmarks.fit24 import get
from benchmarks.cal24 import all_profiles,penalties,evidence
from benchmarks.fit14 import measure,stats
from toodles.runtime import routing_text


def build(lang):
    rows=data(lang)
    text=[routing_text(tokens(r['text'],lang),lang) for r in rows]
    local=np.stack([[features(q,t,lang)[0] for t in r['tools']] for q,r in zip(text,rows)])
    np.savez(CACHE/f"pen-{lang}.npz",pen=local,code=digest(Path("benchmarks/facets24.py")))
    return local


def test(lang):
    local=build(lang)
    d=get(lang)
    trial=all_profiles(lang,d)
    best=max(trial.values(),key=lambda r:r["utility"])
    print(lang,best["tag"],best["strict"]["cut"],flush=True)
    head=sum(np.load(CACHE/f"{lang}-{k}.npy")*w for k,w in best["weights"].items())
    w=best["weight"]
    value=(1.-w)*head+w*d["values"]-best["penalty"]*penalties(d["flags"])+best["bonus"]*evidence(d["diff"])
    for p in (0.,.35,.7,1.,1.5):
        v=measure(d,value-p*local)
        for mode in ("strict","pool","cautious"):
            by=[stats(v,best[mode]["cut"],d["fold"]==j) for j in range(18,24)]
            print(lang,p,mode,[(r["selected"],r["false"]) for r in by],flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        test(lang)
