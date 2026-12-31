"""Cross-fit a support classifier on nested menus and out-of-fold local scores."""
import numpy as np
from benchmarks import fit28,fit26,dev26
from benchmarks.dev30 import CACHE
from benchmarks.fit14 import packed,predictions
from benchmarks.tact10 import fingerprint
from benchmarks.guard14 import evaluate
from benchmarks.evidence22 import gap


from benchmarks.pair30 import columns


def training(lang):
    d=fit28.corpus(lang)
    prior=dict(np.load(fit28.CACHE/f"trial-{lang}.npz"))
    y=d["y"]
    result={}
    for n in (10,2,4,8):
        if n==10:
            ids=np.arange(10)[None,:]+np.zeros((len(y),1),int)
            near,diff=d["near"][:,:10],d["diff"]
        else:
            with np.load(CACHE/f"training-{lang}-{n}.npz") as f:
                assert f["source"]==fingerprint(dev26.data(lang))
                ids,near,diff=f["ids"],f["near"],f["diff"]
        take=np.arange(len(y))[:,None],ids
        x=columns(d["x"][take],near,diff,d["flags"][take],prior["solo"][take],prior["topic"][take])
        labels=ids==y[:,None]
        assert np.all(labels.any(1)==(y>=0))
        result[n]=dict(x=x,labels=labels,valid=d["valid"][take],hits=d["hits"][take],
                       live=d["live"],groups=d["groups"],fold=d["fold"])
    return result

CONFIGS={"fixed":(0.,1.,1.),"nested":(.35,1.,1.),"hard":(.35,2.5,1.),
         "scope":(.35,1.,2.5),"sparse":(1.,1.,1.)}


def train(batches,excluded,key):
    import lightgbm as gbm
    aux,negative,topic=CONFIGS[key]
    inputs,targets,weights=[],[],[]
    for n,d in batches.items():
        factor=1. if n==10 else aux
        if not factor:
            continue
        keep=(~excluded)&d["live"]
        labels=d["labels"][keep]
        z=d["x"][keep]
        score=np.where(labels,-np.inf,z[:,:,0])
        hard=(score==score.max(1,keepdims=True)) & ~labels
        w=np.where(labels,4.,np.where(hard,negative,1.))
        w[d['groups'][keep]=="near"]*=topic
        weights.append(w.ravel()*factor)
        targets.append(labels.ravel().astype(float))
        inputs.append(z.reshape(-1,z.shape[-1]))
    data=np.concatenate(inputs)
    cols=np.r_[0:194,254:data.shape[-1]]
    ds=gbm.Dataset(np.ascontiguousarray(data[:,cols]),label=np.concatenate(targets),weight=np.concatenate(weights))
    model=gbm.train(dict(objective="binary",num_threads=4,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=3001,max_depth=6,num_leaves=13,
                    learning_rate=.073,min_data_in_leaf=23,lambda_l2=2.,max_bin=63,
                    feature_fraction=.73,bagging_fraction=.95,bagging_freq=1),ds,104)
    pack=packed(model,cols)
    np.testing.assert_allclose(evaluate(pack,data[::71]),model.predict(data[::71,cols],raw_score=True,num_threads=2),atol=1.e-6)
    return pack


def fit(lang):
    d=training(lang)
    keep={n:{k:a for k,a in r.items() if k!="x"} for n,r in d.items()}
    for key in CONFIGS:
        z={n:np.zeros_like(r["labels"],dtype=float) for n,r in d.items()}
        for group in fit26.FOLDS:
            mask=np.isin(d[10]["fold"],group)
            model=train(d,mask,key)
            for n,r in d.items():
                z[n][mask]=predictions(model,r["x"][mask])
        for n in z:
            keep[n][key]=z[n]
        print(lang,key,flush=True)
    for n,vals in keep.items():
        np.savez(CACHE/f"cross-{lang}-{n}.npz",**vals)


if __name__=="__main__":
    for lang in ("en","ru"):
        fit(lang)

