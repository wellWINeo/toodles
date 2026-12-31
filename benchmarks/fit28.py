"""An expert verifier for unsupported requests addressed to the right domain."""
from pathlib import Path
import numpy as np
from benchmarks import dev26,fit26
from benchmarks.guard14 import evaluate
from benchmarks.fit14 import packed,predictions
from benchmarks.tact10 import fingerprint
from benchmarks.pair26 import adjust,ROOT

CACHE=Path(".local/exp28")
OUT=Path("results/exp28")
TAGS=("topic","paired","selective","context","mixed")


def corpus(lang):
    rows=dev26.data(lang)
    with np.load(dev26.CACHE/f"base-{lang}.npz") as f:
        assert fingerprint(rows)==f["source"]
        d={k:f[k][:len(rows)] for k in f.files if f[k].ndim>0}
    target=np.array([next((i for i,t in enumerate(r['tools']) if t['name']==r['target']),-1) for r in rows])
    assert np.all(target[np.isin(d["groups"],("near","call"))]>=0)
    d["target"]=target
    d["family"]=np.array([r["target"] for r in rows])
    return d


def design(d):
    return np.concatenate([d["x"][:,:-1],d["flags"],d["near"][:,:-1],d["diff"]],axis=-1)


def train(d,x,mask,tag):
    import lightgbm as gbm
    mask=mask & np.isin(d['groups'],("call","near"))
    ii=np.nonzero(mask)[0]
    jj=d["target"][ii]
    y=d['y'][ii]>=0
    assert (d['y'][ii[y]]==jj[y]).all()
    # Pair all supported/unsupported requests referring to the same action.
    keys=list(zip(d["family"][ii],d["fold"][ii]))
    groups={}
    for i,k in enumerate(keys):
        groups.setdefault(k,[[],[]])[int(y[i])].append(i)
    links=np.array([(a,b) for neg,pos in groups.values() for a in pos for b in neg])
    assert len(links)==4*int(y.sum())
    cols={"topic":np.arange(431),"paired":np.arange(431),
          "selective":np.r_[1:57,76:136,211,213:227,276:431],
          "context":np.arange(x.shape[-1]),"mixed":np.arange(x.shape[-1])}[tag]
    data=np.ascontiguousarray(x[ii,jj][:,cols])
    ds=gbm.Dataset(data,label=y.astype(float))
    a,b=links.T
    def objective(raw,ds):
        prob=1./(1.+np.exp(-np.clip(raw,-40.,40.)))
        weights=1.+1.*(~y)
        g=(prob-y)*weights
        h=prob*(1.-prob)*weights
        if tag in ("paired","mixed","selective"):
            w=.35
            p=1./(1.+np.exp(-np.clip(1.5+raw[b]-raw[a],-40.,40.)))
            np.add.at(g,b,w*p)
            np.add.at(g,a,-w*p)
            np.add.at(h,a,w*p*(1.-p))
            np.add.at(h,b,w*p*(1.-p))
        return g,h
    model=gbm.train(dict(objective=objective,num_threads=4,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=2801,max_depth=5,num_leaves=10,
                    learning_rate=.075,min_data_in_leaf=14,lambda_l2=2.,max_bin=63,
                    feature_fraction=.69,bagging_fraction=.9,bagging_freq=1),ds,110)
    pack=packed(model,cols)
    np.testing.assert_allclose(evaluate(pack,x[ii,jj]),model.predict(data,raw_score=True,num_threads=2),atol=1.e-6)
    return pack


def priors(d,lang):
    with np.load(ROOT/f"{lang}.npz") as f:
        lo=np.load(dev26.CACHE/f"{lang}-local.npy")
        z=(1.-f["mix"])*lo
        for tag,w in zip(f["tags"],f["weights"],strict=True):
            z+=w*np.load(dev26.CACHE/f"{lang}-{tag}.npy")
        base=adjust(d['x'],z,d['flags'],d['side'],d['diff'],f['penalties'])-f['strict']
        solo=adjust(d['x'],lo,d['flags'],d['side'],None,f['local_penalty'])-f['single_strict']
    return base,solo


def fit(lang):
    d=corpus(lang)
    x=design(d)
    base,solo=priors(d,lang)
    keep={k:d[k] for k in ("hits","valid","y","live","fold","groups")}
    for tag in TAGS:
        z=np.zeros_like(base)
        for group in fit26.FOLDS:
            held=np.isin(d["fold"],group)
            model=train(d,x,~held,tag)
            z[held]=predictions(model,x[held])
        keep[tag]=z
        print(lang,tag,flush=True)
    np.savez(CACHE/f"trial-{lang}.npz",**keep,base=base,solo=solo)


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True,parents=True)
    for lang in ("en","ru"):
        fit(lang)

