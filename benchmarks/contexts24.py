"""Generate context features only from older catalogs."""
import numpy as np
from pathlib import Path
from benchmarks.dev24 import CACHE,data,tokens
from benchmarks.compare8 import digest
from benchmarks.difference24 import features
from benchmarks.evidence22 import qualifiers,ABORT
from toodles.runtime import routing_text


def build(lang):
    rows=data(lang)
    text=[routing_text(tokens(r['text'],lang),lang) for r in rows]
    local=np.stack([qualifiers(q,r["tools"]) for q,r in zip(text,rows)])
    diff=np.stack([features(q,r["tools"],lang) for q,r in zip(text,rows)])
    print(lang,diff.shape,flush=True)
    np.savez(CACHE/f"compare-{lang}.npz",flags=local,diff=diff,usable=[not ABORT.search(q) for q in text],
             code=digest(Path("benchmarks/difference24.py")))


if __name__=="__main__":
    for lang in ("en","ru"):
        build(lang)
