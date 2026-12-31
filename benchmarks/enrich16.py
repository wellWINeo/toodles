"""Append semantic channels. The null row never sees descriptions."""
import numpy as np
from benchmarks.dev16 import data,natural,CACHE,tokens
from benchmarks.semantics16 import semantic
from benchmarks.tact10 import fingerprint
from toodles.runtime import routing_text


def extend(lang):
    with np.load(CACHE/f"pairs-{lang}.npz") as f:
        d=dict(f)
    dev=data(lang)
    aux=natural(lang)
    assert d["source"]==fingerprint(dev) and d["aux"]==fingerprint(aux)
    rows=dev+aux
    extra=np.zeros((len(rows),11,15),np.float32)
    for i,r in enumerate(rows):
        text=routing_text(tokens(r["text"],lang),lang)
        extra[i,:-1]=semantic(text,r["tools"])
    d["x"]=np.concatenate((d["x"],extra),axis=2)
    np.savez(CACHE/f"enriched-{lang}.npz",**d)
    print(lang,d["x"].shape,flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        extend(lang)
