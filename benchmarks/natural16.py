"""Diagnostic holdback within the natural training split. No evaluation split reads."""
import numpy as np
from benchmarks.dev16 import CACHE
from benchmarks.fit16 import train,CONFIGS,predictions
from benchmarks.cal16 import dev,score,sweep,objective


def holdback(lang):
    with np.load(CACHE/f"enriched-{lang}.npz") as f:
        d=dict(f)
    devs=d["fold"]>0
    hold=~devs & (np.arange(len(devs))%4==0)
    x,y=d["x"][hold],d["y"][hold]
    choices=list(sweep(lang,dev(lang)))
    runs={}
    for tag in ("no-aux","semantic","only-dev","semantic-dev","semantic-null","semantic-mix","expanded","masked","explicit"):
        best=max((r for r in choices if r["tag"]==tag),key=objective)
        model=train(d,~hold,tag)
        raw=predictions(model,x)
        runs[tag]=raw
        a=score(x,raw,best["p"],best["s"],best["u"])
        pred=np.where(d["live"][hold] & (a.max(1)>=best["strict"]["cut"]),a.argmax(1),-1)
        print(lang,tag,((pred==y)&(y>=0)).sum(),"/",(y>=0).sum(),((pred>=0)&(y<0)).sum(),"/",(y<0).sum(),flush=True)
    np.savez(CACHE/f"holdback-{lang}.npz",**runs,x=x,y=y,live=d["live"][hold])


if __name__=="__main__":
    for lang in ("en","ru"):
        holdback(lang)
