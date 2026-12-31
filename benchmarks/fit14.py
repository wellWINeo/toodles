"""Cross-fit on old catalogs and export a portable model. No test-set import."""
from pathlib import Path
import numpy as np
from benchmarks.compare8 import save, digest
from benchmarks.dev14 import CACHE, DEV, OUT
from benchmarks.guard14 import ROOT, evaluate
from toodles.router4 import fit,linear

# Candidate and descriptor features with and without the legacy margin channels.
BASE=76
FEATURES={
    "prior":np.arange(1,BASE),
    "lex":np.r_[1:BASE,136:183],
    "local":np.r_[1:57,BASE:183],
    "all":np.arange(1,183),
    "risk":np.arange(1,211),
    "risklex":np.r_[1:BASE,136:211],
    "independent":np.r_[1:57,BASE:211],
    "small":np.r_[1:3,4,5,7,9,10,14,15,28,29,30,31,34,35,39:57,76:106,136:183],
}
VARIANTS=[(f"{kind}-{name}",name,kind) for name in FEATURES for kind in ("log","boost","hard")]


def packed(model,cols):
    nodes,roots=[],[]
    def add(tree,i):
        if "leaf_value" in tree:
            nodes[i]=(-1,0,tree["leaf_value"])
            return 0
        assert tree["decision_type"]=="<="
        left=len(nodes)
        nodes.extend([None,None])
        nodes[i]=(tree["split_feature"],left,tree["threshold"])
        return 1+max(add(tree["left_child"],left),add(tree["right_child"],left+1))
    depth=0
    for tree in model.dump_model()["tree_info"]:
        roots.append(len(nodes))
        nodes.append(None)
        depth=max(depth,add(tree["tree_structure"],roots[-1]))
    f,l,v=zip(*nodes)
    assert len(nodes)<32767
    return dict(feat=np.array(f,np.int16),left=np.array(l,np.int16),value=np.array(v,np.float64),
                roots=np.array(roots,np.int16),depth=np.array(depth),cols=cols.astype(np.int16))


def train(x,y,cols,kind):
    data=x[:,:,cols].reshape(-1,len(cols))
    labels=y[:,None]==np.arange(x.shape[1])
    target=labels.ravel().astype(float)
    if kind=="log":
        m=fit(data,target)
        return dict(cols=cols.astype(np.int16),coef=np.array(m["w"]),offset=np.array(m["b"]))
    import lightgbm as gbm
    hard=kind=="hard"
    # Focus on competing actions by upweighting high-scoring wrong candidates.
    weights=np.where(labels,6.,np.where(x[:,:,1]>-2.,2.,.38) if hard else 1.)
    dataset=gbm.Dataset(data,label=target,weight=weights.ravel())
    model=gbm.train(dict(objective="binary",num_threads=3,force_col_wise=True,verbosity=-1,
                    deterministic=True,seed=1414,max_depth=5,num_leaves=12 if hard else 8,
                    learning_rate=.066,min_data_in_leaf=14,lambda_l2=2.,max_bin=63,
                    feature_fraction=.69,bagging_fraction=.86,bagging_freq=1),dataset,105)
    package=packed(model,cols)
    test=model.predict(data[::11],raw_score=True,num_threads=2)
    result=evaluate(package,x.reshape(-1,x.shape[-1])[::11])
    np.testing.assert_allclose(result,test,atol=1e-6)
    return package


def predictions(model,x):
    return np.vstack([evaluate(model,batch.reshape(-1,x.shape[2])).reshape(-1,x.shape[1])
                      for batch in np.array_split(x,8) if len(batch)])


def measure(d,scores,*,old=False,original=False):
    y=d["y"]
    visible=d["old" if old else "live"]
    visible=visible & ((scores==scores.max(1,keepdims=True)).sum(1)==1)
    top=scores.argmax(1)
    take=np.arange(len(y)),top
    value=np.where(visible,scores[take],-np.inf).astype(np.float64)
    return dict(score=value,hit=d["prior" if original else "hits"][take],
                chosen=(top==y),false=(y<0)&d["orig" if original else "valid"][take],negative=y<0)


def stats(v,cut,mask=True):
    ok=(v["score"]>=cut)&mask
    def n(a):return int(np.sum(a&ok))
    return dict(hits=n(v["hit"]),selected=n(v["chosen"]),false=n(v["false"]),attempt=n(v["negative"]))


def threshold(v,budget):
    # Reject the first excess error and the entire score tie.
    neg=np.sort(v["score"][v["false"]])[::-1]
    return float(np.nextafter(float(neg[budget]),np.inf))


def report(d,v,cut):
    return dict(cut=cut,**stats(v,cut),by_catalog={str(k):stats(v,cut,d["fold"]==k) for k in DEV})


def calibrate(d,v,target):
    keep=np.sort(v["score"][v["hit"]])[::-1]
    assert np.isfinite(keep[target-1]),"Not enough reachable positives"
    return {name:report(d,v,cut) for name,cut in [
        ("strict",threshold(v,50)),("cautious",threshold(v,30)),("recall",float(keep[target-1]))]}


def crossfit(d,cols,kind):
    x=d["x"]
    scores=np.zeros(x.shape[:2])
    for fold in DEV:
        held=d["fold"]==fold
        idx=(~held)&d["live"]
        m=train(x[idx],d["y"][idx],cols,kind)
        scores[held]=predictions(m,x[held])
    return scores


def describe(tag,res):
    print(tag," | ".join(f"{k} {v['hits']}+{v['false']} ({v['attempt']})" for k,v in res.items()),flush=True)


def develop(lang):
    with np.load(CACHE/f"dev-{lang}.npz") as f:
        d=dict(f)
    for k in ("slots","polarity"):
        assert d[k]==digest(Path(f"benchmarks/{k}14.py"))
    assert int((d["y"]<0).sum())==1008
    old=measure(d,d["x"][:,:,0],old=True,original=True)
    ref=report(d,old,float(d["cut"]))
    target=ref["hits"]
    print(lang,"12.1",ref,flush=True)
    refit=measure(d,d["x"][:,:,0])
    comparisons={"12.1":calibrate(d,old,target),"slots":calibrate(d,refit,target)}
    for k,v in comparisons.items():describe(k,v)
    scores={}
    sweep=[]
    for tag,key,kind in VARIANTS:
        scores[tag]=crossfit(d,FEATURES[key],kind)
        comparisons[tag]=calibrate(d,measure(d,scores[tag]),target)
        describe(tag,comparisons[tag])
        for penalty in (0.,.5,1.,1.5,2.,2.5,3.):
            v=measure(d,scores[tag]-penalty*d["x"][:,:,183].astype(float))
            sweep.append(dict(tag=tag,penalty=penalty,**stats(v,threshold(v,50))))
    best=max(sweep,key=lambda r:(r["hits"],-r["false"],-r["attempt"],-r["penalty"]))
    print(lang,"winner",best,flush=True)
    chosen=measure(d,scores[best["tag"]]-best["penalty"]*d["x"][:,:,183].astype(float))
    np.savez(CACHE/f"scores-{lang}.npz",**scores)
    summary=dict(baseline=ref,slots=report(d,refit,float(d["cut"])),oracle=int(d["hits"].sum()),
                 oracle_before=int(d["prior"].sum()),trials=comparisons,
                 sweep=sweep,best=best,chosen=calibrate(d,chosen,target))
    save(OUT/f"dev-{lang}.json",summary)
    return summary


if __name__=="__main__":
    for lang in ("en","ru"):
        develop(lang)
