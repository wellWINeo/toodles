"""Cross-fit the decision head on earlier catalogs using out-of-fold component scores."""
from pathlib import Path
import numpy as np
from benchmarks.dev22 import DEV,CACHE,data,tokens
from benchmarks.tact10 import fingerprint
from benchmarks.evidence22 import qualifiers,inputs,ABORT
from benchmarks.fit14 import packed,predictions
from benchmarks.guard14 import evaluate
from toodles.runtime import routing_text

CONFIGS={"scores":(41,1.,1.),"intent":(102,1.,1.),"verify":(143,1.,1.),
         "full":(513,1.,1.),"focus":(513,2.,2.)}


def get(lang):
    with np.load(CACHE/f"stack-{lang}.npz") as f:
        d=dict(f)
    rows=data(lang)
    assert d["source"]==fingerprint(rows)
    text=[routing_text(tokens(r['text'],lang),lang) for r in rows]
    flags=np.stack([qualifiers(q,r["tools"]) for q,r in zip(text,rows)])
    d["live"]&=np.array([not ABORT.search(q) for q in text])
    d["flags"]=flags
    d["u"]=inputs(d["past"],d["values"],d["single"],d["x"],d["near"],d["legacy"],flags)
    assert d["u"].shape[-1]==513
    return d


def train(d,mask,key):
    import lightgbm as gbm
    dim,fresh,hard=CONFIGS[key]
    mask=mask & d["live"]
    y=d["y"][mask]
    x=d["u"][mask,:,:dim]
    labels=np.arange(x.shape[1])==y[:,None]
    weight=np.where(d["fold"][mask]>=18,fresh,1.)[:,None]*np.ones(labels.shape)
    weight[labels]*=4.
    weight[(~labels)&(np.maximum(d["past"][mask],d["values"][mask])>-1.5)]*=hard
    data=np.ascontiguousarray(x.reshape(-1,dim))
    ds=gbm.Dataset(data,label=labels.ravel().astype(float),weight=weight.ravel())
    model=gbm.train(dict(objective="binary",num_threads=3,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=2200,max_depth=5,num_leaves=10,
                    learning_rate=.066,min_data_in_leaf=14,lambda_l2=2.,max_bin=63,
                    feature_fraction=.69,bagging_fraction=.86,bagging_freq=1),ds,100)
    pack=packed(model,np.arange(dim))
    np.testing.assert_allclose(evaluate(pack,data[::23]),model.predict(data[::23],raw_score=True,num_threads=2),atol=1.e-6)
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

