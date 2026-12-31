"""Combine frozen score margins with independently retrieved positive and negative examples."""
import numpy as np
from benchmarks import dev32, pair32, fit32
from benchmarks.dev36 import CACHE
from benchmarks.tact10 import fingerprint
from benchmarks.fit14 import packed,predictions,measure,stats
from benchmarks.cal26 import cut
from benchmarks.guard14 import evaluate

TAGS=("yes","plain","hard","random","support")


def corpus(lang):
    d=dict(np.load(dev32.CACHE/f"trial-{lang}.npz"))
    with np.load(pair32.ROOT/f"{lang}.npz") as m:
        assert str(m["tag"])=="mined" and float(m["support"])==1.
        old=d["base"]+d["mined"]*m["scale"]-m["strict"]
    with np.load(CACHE/f"retrieved-{lang}.npz") as f:
        assert f["source"]==fingerprint(dev32.data(lang))
        x=f["x"]
    return dict(x=np.concatenate((old[...,None],x),axis=-1).astype(np.float32),old=old,
                **{k:d[k] for k in ("hits","valid","y","live","fold","groups")})


def train(d,mask,tag):
    import lightgbm as gbm
    mask=mask & d["live"]
    y=d['y'][mask]
    z=d["x"][mask]
    labels=np.arange(z.shape[1])[None,:]==y[:,None]
    weight=np.where(labels,6.,1.)
    if tag in ("hard","random","support","yes"):
        s=d['old'][mask] if tag!='random' else np.random.default_rng(3601).random(labels.shape)
        top=np.where(labels,-np.inf,s).argmax(1)
        weight[np.arange(len(y)),top]=3.
    cols=np.arange(1 if tag=="support" else 0,49 if tag=="yes" else z.shape[-1])
    flat=z.reshape(-1,z.shape[-1])
    ds=gbm.Dataset(np.ascontiguousarray(flat[:,cols]),label=labels.ravel().astype(float),weight=weight.ravel())
    model=gbm.train(dict(objective="binary",num_threads=4,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=3601,max_depth=5,num_leaves=11,
                    learning_rate=.073,min_data_in_leaf=18,lambda_l2=2.,max_bin=63,
                    feature_fraction=.81,bagging_fraction=.9,bagging_freq=1),ds,110)
    pack=packed(model,cols)
    np.testing.assert_allclose(evaluate(pack,flat[::53]),model.predict(flat[::53,cols],raw_score=True,num_threads=2),atol=1.e-6)
    return pack


def calibrate(d,z):
    f=d['fold']
    trials=[]
    for scale in (0.,.2,.5,1.):
        v=measure(d,z+d['old']*scale)
        t=max(cut(v,f>=18,96),cut(v,f>=26,40))
        by=[stats(v,t,f==i) for i in range(18,32)]
        utility=stats(v,t,f>=18)['hits']+stats(v,t,f>=26)['hits']-2*sum(max(0,r['false']-11) for r in by)
        trials.append(dict(weight=scale,threshold=t,utility=utility,by=by,**stats(v,t,f>=18)))
    return max(trials,key=lambda t:t['utility'])


def fit(lang):
    d=corpus(lang)
    trials={}
    for tag in TAGS:
        z=np.full_like(d['old'],np.nan)
        for group in fit32.FOLDS:
            held=np.isin(d["fold"],group)
            model=train(d,~held,tag)
            z[held]=predictions(model,d["x"][held])
        assert np.isfinite(z).all()
        trials[tag]=v=calibrate(d,z)
        print(lang,tag,v['hits'],v['false'],v['weight'],v['threshold'],flush=True)
    return trials


if __name__=="__main__":
    from benchmarks.compare8 import save
    from benchmarks.dev36 import OUT
    OUT.mkdir(exist_ok=True,parents=True)
    for lang in ('en','ru'):
        save(OUT/f"dev-{lang}.json",fit(lang))
