"""Append the latest two catalogs to the calibration corpus without reading tests."""
import numpy as np
from benchmarks import dev15,dev20,dev24,guard15,pair20
from benchmarks.dev24 import CACHE
from benchmarks.collect22 import extra,legacy,model
from benchmarks.pair18 import margin
from benchmarks.shrink20 import Router
from benchmarks.slots22 import resolve
from benchmarks.tact10 import fingerprint


def build(lang):
    data=dev24.data(lang)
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
    hit,valid=dev24.correctness(data,lang,resolve)
    print(lang,len(data),x.shape,int(hit.sum()),flush=True)
    np.savez(CACHE/f"stack-{lang}.npz",x=x[:,:-1],past=past,values=values,single=single,
             legacy=old[:,:,57:76],z=base,rel=rel,near=near,live=live,y=y,hits=hit,valid=valid,
             fold=[r["source"] for r in data],source=fingerprint(data))


if __name__=="__main__":
    for lang in ("en","ru"):
        build(lang)
