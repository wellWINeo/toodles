"""Score all ten candidates once per development request, including the 12.1 control."""
from pathlib import Path
import numpy as np
from benchmarks import guard14
from benchmarks.dev15 import CACHE, data, tokens, correctness
from benchmarks.compare8 import digest
from benchmarks.tact10 import fingerprint
from toodles.compact12 import Selector, EXTRA, input_features
from toodles.compact11 import Router, DEFAULT
from toodles.router4 import linear
from toodles.runtime import routing_text
from toodles.typed4 import intent
from benchmarks.report9 import read


def make(lang):
    router=Router(DEFAULT/lang)
    gate=read(EXTRA/f"{lang}.json")
    gate["threshold"]=gate["cuts"]["balanced"]
    rows=data(lang)
    items=[]
    rng=np.random.default_rng(815)
    menus={}
    for row in rows:
        tools=row["tools"]
        key=fingerprint(tools)
        if key not in menus:
            menus[key]=(Selector(router,tools,gate),[guard14.schema(router.bank,t) for t in tools])
        menu,schemas=menus[key]
        text=routing_text(tokens(row["text"],lang),lang)
        q=intent(text,lang)
        clean=guard14.eligible(text,lang)
        assert not clean or q==clean
        x=guard14.augment(menu,q,tools,schemas)
        y=next((i for i,t in enumerate(tools) if t["name"]==row["expected"].get("tool")),-1)
        # Drop a hard competitor from positives. In negatives remove either
        # the leading candidate or a random tool. Recompute all pooled features.
        choices=np.where(np.arange(10)!=y)[0]
        drop=choices[np.argmax(x[choices,0])] if y>=0 or rng.random()<.5 else rng.choice(choices)
        keep=np.delete(np.arange(10),drop)
        alt=x[keep].copy()
        alt[:,1:76]=input_features(menu.menu.features(q)[keep],router)
        alt[:,0]=linear(gate,alt[:,1:76])
        items.append((x,y,row["source"],bool(q),bool(clean),keep,alt,y-int(drop<y)))
    x,y,fold,old,live,keep,alt,other=map(np.asarray,zip(*items))
    print(lang,x.shape,"nine",alt.shape,flush=True)
    np.savez(CACHE/f"dev-{lang}.npz",x=x,y=y,fold=fold,old=old,live=live,keep=keep,alt=alt,
             other=other,cut=gate["threshold"],source=fingerprint(rows))


if __name__=="__main__":
    for lang in ("en","ru"):
        make(lang)
