"""Generate additional pair and comparison features for training and withheld old catalogs."""
from pathlib import Path
import numpy as np
from benchmarks.alignment20 import align,LATE_CANCEL,ROOT
from benchmarks.dev20 import CACHE,data,natural,tokens
from benchmarks.compare8 import digest
from benchmarks.tact10 import fingerprint
from toodles.runtime import routing_text


def extend(lang):
    dev=data(lang)
    aux=natural(lang)
    with np.load(CACHE/f"base-{lang}.npz") as f:
        assert f["source"]==fingerprint(dev) and f["aux"]==fingerprint(aux)
    rows=dev+aux
    local,near,other,active=[],[],[],[]
    for i,r in enumerate(rows):
        if i%1500==0:print(lang,i,flush=True)
        text=routing_text(tokens(r['text'],lang),lang)
        x,a,b=align(text,r['tools'],lang,training=True)
        local.append(x)
        near.append(a)
        other.append(b)
        active.append(not LATE_CANCEL.search(text))
    np.savez(CACHE/f"extra-{lang}.npz",local=local,near=near,other=other,active=active,
             code=digest(Path("benchmarks/alignment20.py")),lex=digest(ROOT/f"{lang}.xz"))


if __name__=="__main__":
    for lang in ("en","ru"):
        extend(lang)
