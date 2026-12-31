"""Generate development-only data for agreement calibration. Keep previous held-out predictions."""
from pathlib import Path
import numpy as np
from benchmarks import dev15,dev20,dev22
from benchmarks.dev22 import CACHE,tokens
from benchmarks.compare8 import save
from benchmarks.report9 import read
from benchmarks.tact10 import fingerprint
from benchmarks.pair18 import margin
from benchmarks.guard14 import evaluate
from benchmarks.shrink20 import Router
from benchmarks.pair16 import Encoder
from benchmarks.semantics16 import semantic
from benchmarks.coverage18 import coverage
from benchmarks.contrast18 import features
from benchmarks.alignment20 import align,LATE_CANCEL
from toodles.runtime import routing_text
from toodles.compact12 import input_features
from benchmarks.slots20 import resolve
from benchmarks import guard15,pair20


def model(file):
    with np.load(file) as f:
        return dict(f)


def extra(lang,n,data,router):
    cfg=model(pair20.ROOT/f"{lang}.npz")
    engines={}
    tscores=[]
    active=[]
    local=[]
    near=[]
    for r in data[n:]:
        ts=r['tools']
        key=fingerprint(ts)
        if key not in engines:
            engines[key]=Encoder(router,ts)
        text=routing_text(tokens(r['text'],lang),lang)
        x,on,q=engines[key].encode(text)
        ex,comp,_=align(text,ts,lang)
        f=np.column_stack([semantic(text,ts),coverage(text,ts,router.bank),
                           [features(text,t,lang) for t in ts],ex]).astype(np.float32)
        tscores.append(np.column_stack([x,np.pad(f,((0,1),(0,0)))]))
        near.append(comp)
        active.append(on and not LATE_CANCEL.search(text))
    x=np.stack(tscores)
    ctx=np.concatenate([x,np.pad(near,((0,0),(0,1),(0,0)))],axis=2)
    from benchmarks.fit14 import predictions
    def branch(prefix,t):
        return predictions({k[len(prefix):]:v for k,v in cfg.items() if k.startswith(prefix)},t)
    return x,np.array(near),active,branch("local_",x),branch("contrast_",ctx)


def legacy(x,lang,router,m,live):
    cfg=model(guard15.ROOT/f"{lang}.npz")
    # bind uses descriptions in both slots. Recreate pooled recurrence for 15.
    b=x[m:,:-1,3:39]
    y=np.concatenate((b,b[:,:,:18],b[:,:,21:22],b[:,:,25:31],x[m:,:-1,39:57]),axis=2)
    old=x[:,:-1,:211].copy()
    old[m:,:,1:76]=np.array([input_features(row,router) for row in y])
    with np.load(dev15.CACHE/f"calibrated-{lang}.npz") as f:
        assert np.array_equal(old[:m,:,3:57][live[:m]],f["x"][:,:,3:57][live[:m]])
        old[:m]=f["x"]
    from benchmarks.fit14 import predictions
    def branch(prefix):
        return predictions({k[len(prefix):]:v for k,v in cfg.items() if k.startswith(prefix)},old[m:])
    a,b=branch("orig_"),branch("aug_")
    with np.load(dev15.CACHE/f"scores-{lang}.npz") as f:
        a=np.concatenate((f["all-0"],a))
        b=np.concatenate((f["all-1"],b))
    return old,a,b


def build(lang):
    data=dev22.data(lang)
    m,n=len(dev15.data(lang)),len(dev20.data(lang))
    cfg=model(pair20.ROOT/f"{lang}.npz")
    general=model(guard15.ROOT/f"{lang}.npz")
    router=Router(lang)
    x2,near2,active,base2,rel2=extra(lang,n,data,router)
    with np.load(dev20.CACHE/f"base-{lang}.npz") as f,np.load(dev20.CACHE/f"extra-{lang}.npz") as g:
        x1=np.concatenate((f['x'][:n],np.pad(g['local'][:n],((0,0),(0,1),(0,0)))),axis=2)
        x=np.concatenate((x1,x2))
        live=np.r_[(f["live"] & g["active"])[:n],active]
        near=np.concatenate((g['near'][:n],near2))
    def merge(tag,last):
        with np.load(dev20.CACHE/f"fit-{lang}-{tag}.npz") as f:
            return np.concatenate((f["z"][:n],last))
    base,rel=merge("paired",base2),merge("relative",rel2)
    mix=cfg["mix"]
    values=margin(x,(1-mix)*base+mix*rel,cfg["penalties"])-cfg["strict"]
    single=margin(x,base,cfg["penalties"])-cfg["single_strict"]
    assert np.isfinite(values).all()
    old,a,b=legacy(x,lang,router,m,live)
    w=general["mix"]
    past=(1.-w)*a+w*b-general["p"]*x[:,:-1,183].astype(float)-general["s"]*x[:,:-1,211]-general["strict"]
    y=[next((j for j,t in enumerate(r["tools"]) if t["name"]==r["expected"].get("tool")),-1) for r in data]
    hit,valid=dev22.correctness(data,lang,resolve)
    print(lang,len(data),x.shape,int(hit.sum()),flush=True)
    np.savez(CACHE/f"stack-{lang}.npz",x=x[:,:-1],past=past,values=values,single=single,
             legacy=old[:,:,57:76],z=base,rel=rel,near=near,live=live,y=y,hits=hit,valid=valid,
             fold=[r["source"] for r in data],source=fingerprint(data))


if __name__=="__main__":
    for lang in ("en","ru"):
        build(lang)
