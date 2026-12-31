"""Menu augmentation for the selector without changing the user or schema features."""
from pathlib import Path
import numpy as np
from benchmarks import fit28,dev26
from benchmarks import novel26,novel27,novel28,novel29
from benchmarks.small28 import submenus
from benchmarks.dev26 import tokens,natural
from benchmarks.alignment20 import align
from benchmarks.difference24 import features
from benchmarks.tact10 import fingerprint
from toodles.runtime import routing_text

OUT=Path("results/exp30")
CACHE=Path(".local/exp30")
HOLD=(novel26,novel27,novel28,novel29)


def data(lang):
    return dev26.data(lang)+[dict(r,source=i) for i,m in enumerate(HOLD,26) for r in m.cases(lang)]


def collect(lang):
    rows=dev26.data(lang)
    for n in (2,4,8):
        menus=[t for m in dev26.DEV.values() for t in submenus(m,lang,n)]
        near,diff=[],[]
        for r,indices in menus:
            q=routing_text(tokens(r['text'],lang),lang)
            near.append(align(q,r["tools"],lang)[1])
            diff.append(features(q,r["tools"],lang))
        np.savez(CACHE/f"training-{lang}-{n}.npz",source=fingerprint(rows),
                 ids=[ids for r,ids in menus],near=near,diff=diff)
        print(lang,n,flush=True)


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True,parents=True)
    for lang in ("en","ru"):
        collect(lang)

