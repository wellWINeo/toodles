"""Generate each training row once, with and without a learned null candidate."""
import numpy as np
from benchmarks.dev18 import CACHE,data,natural,tokens
from benchmarks.tact10 import fingerprint
from benchmarks.pair16 import Encoder
from toodles.compact11 import Router, DEFAULT
from toodles.runtime import routing_text


def make(lang):
    router=Router(DEFAULT/lang)
    dev=data(lang)
    aux=natural(lang)
    rows=dev+aux
    matrices=[]
    labels=[]
    active=[]
    menus={}
    for i,r in enumerate(rows):
        tools=r["tools"]
        key=fingerprint(tools)
        if key not in menus:
            menus[key]=Encoder(router,tools)
        text=routing_text(tokens(r["text"],lang),lang)
        x,live,_=menus[key].encode(text)
        matrices.append(x)
        active.append(live)
        labels.append(next((i for i,t in enumerate(tools) if t["name"]==r["expected"].get("tool")),-1))
        if i==len(dev):
            print(lang,"development encoded",i,flush=True)
    x=np.array(matrices)
    assert np.isfinite(x).all()
    np.savez(CACHE/f"pairs-{lang}.npz",x=x,y=labels,live=active,fold=[r["source"] for r in rows],
             source=fingerprint(dev),aux=fingerprint(aux))
    print(lang,x.shape,flush=True)


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True,parents=True)
    for lang in ("en","ru"):
        make(lang)
