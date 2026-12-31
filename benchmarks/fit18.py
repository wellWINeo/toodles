"""Online hard negative mining. Model scores are independent at inference."""
import numpy as np
from benchmarks.dev18 import CACHE,DEV
from benchmarks.fit14 import packed,predictions
from benchmarks.fit16 import derivatives
from benchmarks.guard14 import evaluate

# Selection rule, k, additional loss weight, required logit gap.
VARIANTS={
    "base":("none",1,0.,0.),
    "random":("random",1,1.,1.),
    "random2":("random",2,1.,1.),
    "randomneg":("randomneg",1,1.,1.),
    "top1":("hard",1,1.,1.),
    "top2":("hard",2,1.,1.),
    "light":("hard",1,.35,1.),
    "strong":("hard",1,2.,1.5),
    "reject":("reject",1,1.,1.),
}
ROUNDS=120
WARMUP=16


def mine(scores,y,mode,k,rng):
    """Select wrong tools only. no_call stays a possible winner, never a mined tool."""
    n,m=scores.shape
    assert 0<k<m-1
    wrong=np.arange(m-1)!=y[:,None]
    values=rng.random(wrong.shape) if mode.startswith("random") else scores[:,:-1]
    raw=np.where(wrong,values,-np.inf)
    boundary=np.partition(raw,-k,axis=1)[:,[-k]]
    winners=raw>boundary
    ties=raw==boundary
    # Split the remaining weight at the kth score without an index tie-break.
    weights=(winners+ties*((k-winners.sum(1))/ties.sum(1))[:,None])/k
    if mode in ("reject","randomneg"):
        weights[y>=0]=0.
    return weights


def gradient(z,y,weights,gap):
    """Additional logistic ranking loss versus gold tool or learned rejection logit."""
    ids=np.arange(len(y)),y
    delta=z[:,:-1]-z[ids][:,None]+gap
    p=1./(1.+np.exp(-np.clip(delta,-40.,40.)))
    g,h=np.zeros_like(z),np.zeros_like(z)
    g[:,:-1]=p*weights
    h[:,:-1]=p*(1.-p)*weights
    g[ids]=-g.sum(1)
    h[ids]=h.sum(1)
    return g,h


def train(d,mask,tag,columns):
    import lightgbm as gbm
    mode,k,beta,gap=VARIANTS[tag]
    x=d["x"][mask,:,:columns]
    y=d["y"][mask]
    usable=d["live"][mask]
    data=np.ascontiguousarray(x.reshape(-1,columns))
    target=np.zeros(x.shape[:2])
    target[np.arange(len(y)),y]=1.
    ds=gbm.Dataset(data,label=target.ravel())
    rng=np.random.default_rng(1801)
    step=0
    selections=np.zeros((len(y),x.shape[1]-1),bool)
    stats=[]
    def objective(raw,ds):
        nonlocal step
        z=raw.reshape(target.shape)
        g,h=derivatives(z,y,"explicit")
        if step>=WARMUP and beta:
            weights=mine(z,y,mode,k,rng)*usable[:,None]
            selections[:] |= weights>0
            dg,dh=gradient(z,y,weights,gap)
            g+=beta*dg
            h+=beta*dh
            if step in (WARMUP,ROUNDS//2,ROUNDS-1):
                losses=(z[:,:-1]-z[np.arange(len(y)),y][:,None]+gap)>0
                stats.append(dict(step=step+1,units=int(round(weights.sum())),
                                  violated=round(float((losses*weights).sum()/max(1.,weights.sum())),5)))
        step+=1
        return g.ravel(),h.ravel()
    params=dict(objective=objective,num_threads=4,force_col_wise=True,verbosity=-1,
                deterministic=True,seed=1818,max_depth=6,num_leaves=12,
                learning_rate=.082,min_data_in_leaf=14,lambda_l2=1.,max_bin=63,
                feature_fraction=.73,boost_from_average=False)
    m=gbm.train(params,ds,ROUNDS)
    assert step==ROUNDS
    model=packed(m,np.arange(columns))
    check=m.predict(data[::29],raw_score=True,num_threads=2)
    np.testing.assert_allclose(evaluate(model,data[::29]),check,atol=1e-6)
    return model,dict(distinct_row_candidate_pairs=int(selections.sum()),steps=stats)


def fit(lang,extra=False,tags=None):
    key="full" if extra else "enriched"
    with np.load(CACHE/f"{key}-{lang}.npz") as f:
        d=dict(f)
    cols=d["x"].shape[2] if extra else 212
    for tag in tags or VARIANTS:
        results=np.zeros(d["x"].shape[:2])
        for fold in DEV:
            held=d["fold"]==fold
            model,_=train(d,~held,tag,cols)
            results[held]=predictions(model,d["x"][held])
        np.save(CACHE/f"{key}-{lang}-{tag}.npy",results[d["fold"]!=0])
        print(key,lang,tag,flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        fit(lang,False,("base","random","top1"))
        fit(lang,True)

