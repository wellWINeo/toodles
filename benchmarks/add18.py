"""Append extra pair features, preserving the existing query-only row."""
from pathlib import Path
import numpy as np
from benchmarks.coverage18 import coverage
from benchmarks.dev18 import data,natural,CACHE,tokens
from benchmarks.tact10 import fingerprint
from benchmarks.compare8 import digest
from toodles.compact11 import Router,DEFAULT
from toodles.runtime import routing_text


def extend(lang,stage):
    with np.load(CACHE/f"enriched-{lang}.npz") as f:
        d=dict(f)
    dev=data(lang)
    aux=natural(lang)
    assert d["source"]==fingerprint(dev) and d["aux"]==fingerprint(aux)
    rows=dev+aux
    bank=Router(DEFAULT/lang).bank
    text=[routing_text(tokens(r["text"],lang),lang) for r in rows]
    if stage=="coverage":
        cov=np.stack([coverage(q,r["tools"],bank) for q,r in zip(text,rows)])
        assert cov.shape==(len(rows),10,30)
        np.save(CACHE/f"cov-{lang}.npy",cov)
        print(lang,cov.shape,flush=True)
        return
    from benchmarks.contrast18 import features
    cov=np.load(CACHE/f"cov-{lang}.npy")
    contrast=np.array([[features(q,t,lang) for t in r["tools"]] for q,r in zip(text,rows)],np.float32)
    extra=np.pad(np.concatenate((cov,contrast),axis=2),((0,0),(0,1),(0,0)))
    d["x"]=np.concatenate((d["x"],extra),axis=2)
    assert np.isfinite(d["x"]).all()
    np.savez(CACHE/f"full-{lang}.npz",**d,contrast=digest(Path("benchmarks/contrast18.py")),
             coverage=digest(Path("benchmarks/coverage18.py")))
    print(lang,d["x"].shape,flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        extend(lang,"coverage")
        extend(lang,"full")
