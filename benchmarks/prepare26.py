"""Rebuild two-locale training rows with the natural-command training split."""
from pathlib import Path
import numpy as np
from benchmarks import dev20,dev26
from benchmarks.dev26 import CACHE,tokens
from benchmarks.difference24 import features as comparison
from benchmarks.facets24 import features as attributes
from benchmarks.evidence22 import qualifiers,ABORT
from benchmarks.tact10 import fingerprint
from benchmarks.compare8 import digest
from benchmarks.collect22 import extra
from benchmarks.fit20 import corpus
from benchmarks.shrink20 import Router
from benchmarks.slots22 import resolve
from toodles.runtime import routing_text


def build(lang):
    data=dev26.data(lang)
    aux=dev26.natural(lang)
    n=len(dev20.data(lang))
    prior=corpus(lang)
    assert fingerprint(aux)==prior["aux"]
    x,near,active,_,_=extra(lang,n,data,Router(lang))
    def combine(key,v):
        base=prior[key]
        return np.concatenate([base[:n],v,base[n:]])
    rows=data+aux
    queries=[routing_text(tokens(r['text'],lang),lang) for r in rows]
    print(lang,"features",len(rows),flush=True)
    flags=np.stack([qualifiers(q,r["tools"]) for q,r in zip(queries,rows)])
    diff=np.stack([comparison(q,r["tools"],lang) for q,r in zip(queries,rows)])
    side=np.array([[attributes(q,t,lang) for t in r["tools"]] for q,r in zip(queries,rows)],np.float32)
    y=[next((j for j,t in enumerate(r["tools"]) if t["name"]==r["expected"].get("tool")),-1) for r in rows]
    hit,valid=dev26.correctness(data,lang,resolve)
    assert np.array_equal(prior["y"][n:],y[len(data):])
    live=combine("live",active)&[not ABORT.search(q) for q in queries]
    np.savez(CACHE/f"base-{lang}.npz",x=combine("x",x),near=combine("near",np.pad(near,((0,0),(0,1),(0,0)))),
             side=side,flags=flags,diff=diff,live=live,y=y,hits=hit,valid=valid,
             groups=[r.get("group","natural") for r in rows],fold=[r["source"] for r in rows],
             source=fingerprint(data),aux=fingerprint(aux))
    print(lang,"ready",len(data),len(aux),flush=True)


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True,parents=True)
    for lang in ("en","ru"):
        build(lang)

