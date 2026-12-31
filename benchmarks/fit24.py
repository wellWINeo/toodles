"""Calibrate support for the requested action, including pair-specific contrasts."""
from pathlib import Path
import numpy as np
from benchmarks.dev24 import DEV,CACHE,data
from benchmarks.tact10 import fingerprint
from benchmarks.compare8 import digest
from benchmarks.fit14 import packed,predictions
from benchmarks.guard14 import evaluate
from benchmarks.evidence22 import inputs

# Contrast channels, weight of missing actions, of unsupported follow-ups, recent domains.
CONFIGS={"uncoupled":(0,1.,1.,1.),"direct":(1,1.,1.,1.),"scope":(1,.15,3.,1.),
         "presence":(1,3.,.5,1.),"recent":(1,1.,2.,3.),"lean":(2,1.,1.,2.)}


def get(lang):
    with np.load(CACHE/f"stack-{lang}.npz") as f:
        d=dict(f)
    rows=data(lang)
    assert d["source"]==fingerprint(rows)
    with np.load(CACHE/f"compare-{lang}.npz") as f:
        assert f["code"]==digest(Path("benchmarks/difference24.py"))
        d["live"]&=f["usable"]
        d["flags"]=f["flags"]
        d["diff"]=f["diff"]
    d["groups"]=np.array([r["group"] for r in rows])
    z=inputs(d["past"],d["values"],d["single"],d["x"],d["near"],d["legacy"],d["flags"])
    d["u"]=np.concatenate((d["diff"],z),axis=2)
    return d


def train(d,mask,key):
    import lightgbm as gbm
    mode,missing,near,fresh=CONFIGS[key]
    # Select variables by type. All similarity inputs describe dynamic schemas.
    sel=[np.arange(48,191),np.arange(191),np.r_[0:48,48:89,89:102,150:172]][mode]
    mask=mask & d["live"]
    y=d["y"][mask]
    x=d["u"][mask][:,:,sel]
    labels=np.arange(x.shape[1])==y[:,None]
    weight=np.where(d["fold"][mask]>=20,fresh,1.)[:,None]*np.ones(labels.shape)
    weight[d["groups"][mask]=="missing"]*=missing
    weight[d["groups"][mask]=="near"]*=near
    weight[labels]*=4.
    data=np.ascontiguousarray(x.reshape(-1,len(sel)))
    ds=gbm.Dataset(data,label=labels.ravel().astype(float),weight=weight.ravel())
    model=gbm.train(dict(objective="binary",num_threads=4,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=2401,max_depth=5,num_leaves=12,
                    learning_rate=.073,min_data_in_leaf=22,lambda_l2=2.,max_bin=63,
                    feature_fraction=.73,bagging_fraction=.9,bagging_freq=1),ds,100)
    pack=packed(model,sel)
    sample=d["u"][mask][::31].reshape(-1,d["u"].shape[-1])
    np.testing.assert_allclose(evaluate(pack,sample),model.predict(sample[:,sel],raw_score=True,num_threads=2),atol=1.e-6)
    return pack


def fit(lang,d,key):
    raw=np.zeros_like(d["values"])
    for fold in DEV:
        held=d["fold"]==fold
        result=train(d,~held,key)
        raw[held]=predictions(result,d["u"][held])
    np.save(CACHE/f"{lang}-{key}.npy",raw)
    print(lang,key,flush=True)


if __name__=="__main__":
    both={l:get(l) for l in ("en","ru")}
    for key in CONFIGS:
        for l,d in both.items():
            fit(l,d,key)

