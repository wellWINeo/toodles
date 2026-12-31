"""Reproduce the 276-dimensional pair representation for development only."""
from pathlib import Path
import numpy as np
from benchmarks.dev20 import CACHE,data,natural,tokens
from benchmarks.pair16 import Encoder
from benchmarks.semantics16 import semantic
from benchmarks.coverage18 import coverage
from benchmarks.contrast18 import features
from benchmarks.tact10 import fingerprint
from toodles.runtime import routing_text
from toodles.compact11 import Router,DEFAULT


def prepare(lang):
    dev=data(lang)
    aux=natural(lang)
    menus={}
    rows=dev+aux
    router=Router(DEFAULT/lang)
    xx,labels,live=[],[],[]
    for i,r in enumerate(rows):
        if i%1000==0:
            print(lang,i,flush=True)
        ts=r['tools']
        key=fingerprint(ts)
        if key not in menus:
            menus[key]=Encoder(router,ts)
        q=routing_text(tokens(r['text'],lang),lang)
        x,active,_=menus[key].encode(q)
        extra=np.column_stack([semantic(q,ts),coverage(q,ts,router.bank),
                               [features(q,t,lang) for t in ts]]).astype(np.float32)
        xx.append(np.column_stack([x,np.pad(extra,((0,1),(0,0)))]))
        labels.append(next((i for i,t in enumerate(ts) if t['name']==r['expected'].get('tool')),-1))
        live.append(active)
    np.savez(CACHE/f"base-{lang}.npz",x=np.stack(xx),y=labels,live=live,
             fold=[r["source"] for r in rows],source=fingerprint(dev),aux=fingerprint(aux))


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True,parents=True)
    for lang in ("en","ru"):
        prepare(lang)
