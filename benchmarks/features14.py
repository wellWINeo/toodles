"""Score all ten candidates once per development request, including the 12.1 control."""
from pathlib import Path
import numpy as np
from benchmarks import guard14,slots14
from benchmarks.dev14 import CACHE, data, tokens, correctness
from benchmarks.compare8 import digest
from benchmarks.tact10 import fingerprint
from toodles.compact12 import Selector, EXTRA
from toodles.compact11 import Router, DEFAULT
from toodles.fields12 import resolve
from toodles.runtime import routing_text
from toodles.typed4 import intent
from benchmarks.report9 import read


def make(lang):
    router=Router(DEFAULT/lang)
    gate=read(EXTRA/f"{lang}.json")
    gate["threshold"]=gate["cuts"]["balanced"]
    rows=data(lang)
    items=[]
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
        items.append((x,y,row["source"],bool(q),bool(clean)))
    x,y,fold,old,live=map(np.asarray,zip(*items))
    hits,valid=correctness(rows,lang,slots14.resolve)
    prior,orig=correctness(rows,lang,resolve)
    print(lang,x.shape,"oracle",prior.sum(),hits.sum(),"finite",np.isfinite(x).all(),flush=True)
    np.savez(CACHE/f"dev-{lang}.npz",x=x,y=y,fold=fold,old=old,live=live,hits=hits,
             valid=valid,prior=prior,orig=orig,cut=gate["threshold"],source=fingerprint(rows),
             polarity=digest(Path("benchmarks/polarity14.py")),slots=digest(Path("benchmarks/slots14.py")))


if __name__=="__main__":
    for lang in ("en","ru"):
        make(lang)
