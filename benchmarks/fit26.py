"""Cross-fit the two stages on pairs of entire previous catalogs, with natural commands."""
import numpy as np
from benchmarks import dev26
from benchmarks.dev26 import CACHE
from benchmarks.fit14 import packed,predictions
from benchmarks.fit16 import derivatives
from benchmarks.fit18 import mine,gradient
from benchmarks.fit20 import pair_loss
from benchmarks.guard14 import evaluate
from benchmarks.tact10 import fingerprint


# Context, selection policy, mining strength, weight for near misses, natural split, attribute flags.
VARIANTS={
    "local":(0,"hard",.65,1.,1.,False),
    "plain":(1,"none",0.,1.,1.,False),
    "hard":(1,"hard",.65,1.,1.,False),
    "random":(1,"random",.65,1.,1.,False),
    "close":(1,"hard",.65,3.,1.,False),
    "reject":(1,"reject",1.3,1.,1.,False),
    "noaux":(1,"hard",.65,1.,0.,False),
    "properties":(1,"hard",.65,1.,1.,True),
}
FOLDS=((8,10,11,12),(13,14,15),(16,17),(18,19),(20,21),(22,23),(24,25))


def links(rows,lang):
    # Match the schema shared by a positive and its near negative in each catalog.
    loc={}
    for i,r in enumerate(rows):
        if r['group']=="call":
            j=next(j for j,t in enumerate(r["tools"]) if t["name"]==r["target"])
            loc.setdefault((r["source"],r["target"]),[]).append((i,j))
    sets={}
    for key,v in dev26.DEV.items():
        names=[t["name"] for t in v.catalog(lang)]
        sets[key]={n:names[i^1] for i,n in enumerate(names)}
    pairs=[]
    for i,r in enumerate(rows):
        if r["group"] not in ("call","near"):
            continue
        key,name=r["source"],r["target"]
        if r["group"]=="call":
            name=sets[key][name]
        for j,t in enumerate(r["tools"]):
            if t["name"]==name:
                pairs.extend((a,b,i,j) for a,b in loc[key,name])
    return np.array(pairs,dtype=np.int32)


def corpus(lang):
    with np.load(CACHE/f"base-{lang}.npz") as f:
        d=dict(f)
    rows=dev26.data(lang)
    assert d['source']==fingerprint(rows) and d['aux']==fingerprint(dev26.natural(lang))
    d["links"]=links(rows,lang)
    assert np.all(d['fold'][d['links'][:,0]]==d['fold'][d['links'][:,2]])
    return d


def design(d,key):
    context,_,_,_,_,props=VARIANTS[key]
    def pad(x):
        return np.pad(x,((0,0),(0,1),(0,0)))
    parts=[d['x'],pad(d['flags'])]
    if context:
        parts.extend([d['near'],pad(d['diff'])])
    if props:
        parts.append(pad(d['side']))
    return np.concatenate(parts,axis=2)


def train(d,x,mask,tag):
    import lightgbm as gbm
    _,mode,beta,near,aux,_=VARIANTS[tag]
    mask=mask & ((d['fold']!=0) | (aux>0))
    keep=d["links"]
    keep=keep[mask[keep[:,0]] & mask[keep[:,2]]]
    ids=np.cumsum(mask)-1
    selected=keep.copy()
    selected[:,[0,2]]=ids[keep[:,[0,2]]]
    y=d['y'][mask]
    usable=d['live'][mask]
    weights=np.where(d['groups'][mask]=="near",near,1.)[:,None]
    n,m,c=len(y),x.shape[1],x.shape[2]
    data=np.ascontiguousarray(x[mask].reshape(-1,c))
    labels=y[:,None]==np.r_[np.arange(m-1),-1]
    ds=gbm.Dataset(data,label=labels.ravel().astype(float))
    rng=np.random.default_rng(2601)
    step=0
    selected_once=np.zeros((n,m-1),bool)
    def objective(raw,ds):
        nonlocal step
        z=raw.reshape(-1,m)
        g,h=derivatives(z,y,"explicit")
        g*=weights
        h*=weights
        dg,dh=pair_loss(z,selected)
        g+=.65*dg
        h+=.65*dh
        if beta and step>=16:
            w=mine(z,y,mode,1,rng)*usable[:,None]
            selected_once[:]|=w>0
            dg,dh=gradient(z,y,w,1.)
            g+=beta*dg
            h+=beta*dh
        step+=1
        return g.ravel(),h.ravel()
    params=dict(objective=objective,num_threads=4,force_col_wise=True,verbosity=-1,
                deterministic=True,seed=2601,max_depth=6,num_leaves=14,
                learning_rate=.080,min_data_in_leaf=14,lambda_l2=1.3,max_bin=63,
                feature_fraction=.69,boost_from_average=False)
    m=gbm.train(params,ds,112)
    model=packed(m,np.arange(c))
    ref=m.predict(data[::53],raw_score=True,num_threads=2)
    np.testing.assert_allclose(evaluate(model,data[::53]),ref,atol=1.e-6)
    return model,int(selected_once.sum())


def fit(lang,d,tag):
    x=design(d,tag)
    z=np.zeros(x.shape[:2])
    for fold in FOLDS:
        held=np.isin(d["fold"],fold)
        model,_=train(d,x,~held,tag)
        z[held]=predictions(model,x[held])
    assert sorted(k for fold in FOLDS for k in fold)==sorted(dev26.DEV)
    np.save(CACHE/f"{lang}-{tag}.npy",z[d["fold"]>0])
    print(lang,tag,len(d["links"]),flush=True)


if __name__=="__main__":
    both={lang:corpus(lang) for lang in ("en","ru")}
    for tag in VARIANTS:
        for lang,d in both.items():
            fit(lang,d,tag)

