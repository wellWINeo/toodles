"""Train menu-independent scalar scorers using within-query contrastive losses."""
import numpy as np
from benchmarks.dev16 import CACHE,DEV
from benchmarks.fit14 import packed,predictions
from benchmarks.guard14 import evaluate

# Same number of trees and the same candidate representation in the controls.
CONFIGS={
    "binary": ("binary",1.,False),
    "contrast": ("contrast",1.,False),
    "explicit": ("explicit",1.,False),
    "masked": ("masked",1.,False),
    "only-dev": ("masked",0.,False),
    "expanded": ("masked",1.,True),
    "full-binary": ("binary",1.,True),
    "full-fixed": ("contrast",1.,True),
    "full-explicit": ("explicit",1.,True),
    "no-aux": ("masked",0.,True),
    "semantic": ("masked",1.,"sem"),
    "semantic-bce": ("binary",1.,"sem"),
    "semantic-fixed": ("contrast",1.,"sem"),
    "semantic-null": ("explicit",1.,"sem"),
    "semantic-dev": ("masked",0.,"sem"),
    "semantic-mix": ("masked",.25,"sem"),
}
BASIC=np.r_[0:183]
FULL=np.arange(212)


def softmax(z):
    p=np.exp(z-z.max(axis=1,keepdims=True))
    return p/p.sum(axis=1,keepdims=True)


def derivatives(z,y,kind):
    """Last column is no_call. y=-1 means no_call. Diagonal of exact Hessian."""
    n,m=z.shape
    target=np.zeros_like(z)
    target[np.arange(n),y]=1.
    if kind=="binary":
        # Independent binary pairs, with a fixed score of zero for no_call.
        p=1./(1.+np.exp(-np.clip(z,-40.,40.)))
        weights=1.+5.*target
        weights[:,-1]=0.
        return (p-target)*weights,p*(1.-p)*weights
    if kind=="contrast":
        z=z.copy()
        z[:,-1]=0.
    p=softmax(z)
    g,h=p-target,p*(1.-p)
    if kind=="contrast":
        g[:,-1]=0.
        h[:,-1]=0.
    if kind=="masked":
        # A second InfoNCE positive: if we hide the gold tool, the correct
        # response to the very same query is now the explicit null candidate.
        keep=np.where(y>=0)[0]
        other=z[keep].copy()
        other[np.arange(len(keep)),y[keep]]=-np.inf
        prob=softmax(other)
        h[keep]+=.7*prob*(1.-prob)
        prob[:,-1]-=1.
        g[keep]+=.7*prob
    return g,h


def train(d,mask,tag):
    import lightgbm as gbm
    kind,aux,full=CONFIGS[tag]
    cols=np.arange(227) if full=="sem" else FULL if full else BASIC
    mask=mask & ((d["fold"]>0) | (aux>0))
    x=d["x"][mask]
    y=d["y"][mask]
    weights=np.where(d["fold"][mask]==0,aux,1.)[:,None]
    data=x.reshape(-1,x.shape[2])
    matrix=data[:,cols].copy(order="C")
    target=np.zeros(x.shape[:2])
    target[np.arange(len(y)),y]=1.
    ds=gbm.Dataset(matrix,label=target.ravel())
    def objective(raw,ds):
        g,h=derivatives(raw.reshape(target.shape),y,kind)
        return (g*weights).ravel(),(h*weights).ravel()
    params=dict(objective=objective,num_threads=4,force_col_wise=True,verbosity=-1,
                deterministic=True,seed=1616,max_depth=6,num_leaves=12,
                learning_rate=.082,min_data_in_leaf=14,lambda_l2=1.,max_bin=63,
                feature_fraction=.73,boost_from_average=False)
    m=gbm.train(params,ds,112)
    model=packed(m,cols)
    check=m.predict(matrix[::29],raw_score=True,num_threads=2)
    np.testing.assert_allclose(evaluate(model,data[::29]),check,atol=1e-6)
    return model


def fit(lang,only=""):
    with np.load(CACHE/f"enriched-{lang}.npz") as f:
        d=dict(f)
    dev=d["fold"]!=0
    for tag in CONFIGS:
        if not tag.startswith(only):
            continue
        results=np.zeros(d["x"].shape[:2])
        for fold in DEV:
            held=d["fold"]==fold
            model=train(d,~held,tag)
            results[held]=predictions(model,d["x"][held])
        if CONFIGS[tag][0] in ("binary","contrast"):
            results[:,-1]=0.
        np.save(CACHE/f"{lang}-{tag}.npy",results[dev])
        print(lang,tag,"finished",flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        fit(lang)

