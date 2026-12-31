"""Cross-fit score models with and without hard menu perturbations."""
import numpy as np
from benchmarks.dev15 import CACHE, DEV
from benchmarks.fit14 import FEATURES, packed, predictions
from benchmarks.guard14 import evaluate

CONFIGS={f"{subset}-{j}":(FEATURES[subset],weight)
         for subset in ("risklex","risk","all") for j,weight in enumerate((0.,.25,1.))}
LOCAL=np.r_[3:57,76:211]


def train(d,mask,cols,w):
    import lightgbm as gbm
    def rows(x,y):
        labels=y[:,None]==np.arange(x.shape[1])
        return x[mask].reshape(-1,x.shape[-1]),labels[mask].ravel()
    x,y=rows(d["x"],d["y"])
    weight=np.ones(len(y))
    if w:
        alt,labels=rows(d["alt"],d["other"])
        x=np.concatenate((x,alt))
        y=np.concatenate((y,labels))
        weight=np.r_[weight,np.full(len(labels),w)]
    weight[y]*=6.
    dataset=gbm.Dataset(x[:,cols],label=y.astype(float),weight=weight)
    model=gbm.train(dict(objective="binary",num_threads=3,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=1515,max_depth=5,num_leaves=10,
                    learning_rate=.066,min_data_in_leaf=14,lambda_l2=2.,max_bin=63,
                    feature_fraction=.69,bagging_fraction=.86,bagging_freq=1),dataset,112)
    package=packed(model,cols)
    test=model.predict(x[::13,cols],raw_score=True,num_threads=2)
    np.testing.assert_allclose(evaluate(package,x[::13]),test,atol=1e-6)
    return package


def develop(lang):
    with np.load(CACHE/f"dev-{lang}.npz") as f:
        d=dict(f)
    results={}
    for tag,(cols,w) in {**CONFIGS,"solo":(LOCAL,0.)}.items():
        a,b=[np.zeros(d[k].shape[:2]) for k in ("x","alt")]
        for fold in DEV:
            held=d["fold"]==fold
            model=train(d,(~held)&d["live"],cols,w)
            a[held]=predictions(model,d["x"][held])
            b[held]=predictions(model,d["alt"][held])
        results[tag]=a
        results[tag+"-alt"]=b
        print(lang,tag,flush=True)
    np.savez(CACHE/f"scores-{lang}.npz",**results)


if __name__=="__main__":
    for lang in ("en","ru"):
        develop(lang)

