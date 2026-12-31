"""Cross-fit the support of the requested operation on disjoint catalog pairs."""
import numpy as np
from benchmarks import actions32, dev32, fit26
from benchmarks.fit14 import packed,predictions
from benchmarks.dev32 import CACHE
from benchmarks.guard14 import evaluate
from benchmarks.tact10 import fingerprint
from toodles.runtime import routing_text

FOLDS=(*fit26.FOLDS,(26,27),(28,29),(30,31))
# Original same-schema pairs. Mine only within training folds, using the earlier
# model's score for the associated tool. Never expose the row group to inference.
TAGS=("plain","mined","matched","focus","binary")


def prepare(lang):
    rows=dev32.data(lang)
    idx=[]
    x=[]
    for r in rows:
        t=routing_text(dev32.tokens(r['text'],lang),lang)
        idx.append(next((i for i,s in enumerate(r["tools"]) if s["name"]==r["target"]),-1))
        x.append([actions32.features(t,s,lang) for s in r["tools"]])
    np.savez(CACHE/f"actions-{lang}.npz",source=fingerprint(rows),x=np.array(x,np.float32),
             target=idx,family=[r["target"] for r in rows])
    print(lang,len(rows),len(x[0][0]),flush=True)


def corpus(lang):
    d=dev32.corpus(lang)
    with np.load(CACHE/f"actions-{lang}.npz") as f:
        assert fingerprint(dev32.data(lang))==f['source']
        d.update({k:f[k] for k in ("x","target","family")})
    return d


def train(d,mask,tag):
    import lightgbm as gbm
    idx=np.where(mask & np.isin(d["groups"],("near","call")))[0]
    j=d["target"][idx]
    y=d['y'][idx]>=0
    assert (j>=0).all() and (j[y]==d['y'][idx][y]).all()
    z=d["x"][idx,j]
    hard=d['base'][idx,j]>-1.
    families={}
    for i,k in enumerate(zip(d["fold"][idx],d['family'][idx])):
        families.setdefault(k,[[],[]])[int(y[i])].append(i)
    links=[(a,b) for neg,pos in families.values() for a in pos for b in neg]
    assert len(links)==4*int(y.sum())
    a,b=np.array(links).T
    cols=np.arange(67 if tag=="focus" else z.shape[-1])
    weight=np.where(y,1.,2.)
    if tag in ("mined","matched"):
        weight[~y & hard]*=2.5
    ds=gbm.Dataset(np.ascontiguousarray(z[:,cols]),label=y.astype(float))
    def objective(raw,ds):
        prob=1./(1.+np.exp(-np.clip(raw,-40.,40.)))
        g=(prob-y)*weight
        h=prob*(1.-prob)*weight
        if tag in ("matched","focus"):
            p=1./(1.+np.exp(-np.clip(1.25+raw[b]-raw[a],-40.,40.)))
            w=.35
            np.add.at(g,b,w*p)
            np.add.at(g,a,-w*p)
            np.add.at(h,a,w*p*(1.-p))
            np.add.at(h,b,w*p*(1.-p))
        return g,h
    model=gbm.train(dict(objective=objective,num_threads=4,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=3201,max_depth=5,num_leaves=10,
                    learning_rate=.07,min_data_in_leaf=14,lambda_l2=2.,max_bin=63,
                    feature_fraction=.71,bagging_fraction=.9,bagging_freq=1),ds,120)
    pack=packed(model,cols)
    np.testing.assert_allclose(evaluate(pack,z),model.predict(z[:,cols],raw_score=True,num_threads=2),atol=1.e-6)
    return pack


def fit(lang):
    prepare(lang)
    d=corpus(lang)
    keep={k:d[k] for k in ("hits","valid","y","live","fold","groups","base")}
    for tag in TAGS:
        if tag=="binary":
            keep[tag]=np.where(keep["plain"]>=0,1.,-1.)
            continue
        z=np.full_like(d['base'],np.nan)
        for group in FOLDS:
            held=np.isin(d["fold"],group)
            model=train(d,~held,tag)
            z[held]=predictions(model,d["x"][held])
        assert np.isfinite(z).all()
        keep[tag]=z
        print(lang,tag,flush=True)
    np.savez(CACHE/f"trial-{lang}.npz",**keep)


if __name__=="__main__":
    for lang in ("en","ru"):
        fit(lang)
