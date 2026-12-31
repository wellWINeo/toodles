"""Cross-fit pairwise contrast and a separate verifier for the final choice."""
from pathlib import Path
import numpy as np
from benchmarks.alignment20 import ROOT
from benchmarks.dev20 import CACHE,DEV,data,natural
from benchmarks.tact10 import fingerprint
from benchmarks.compare8 import digest
from benchmarks.fit14 import packed,predictions
from benchmarks.fit16 import derivatives
from benchmarks.guard14 import evaluate

# across-query loss weight, use contrast evidence, probability mass for a second challenger
VARIANTS={"plain":(0.,False,0.),"paired":(.65,False,0.),
          "relative":(.65,True,0.),"drop":(.65,True,.30),"nopair":(0.,True,.30)}
ROUNDS=105


def minimal_pairs(rows,lang):
    """Same schema positive vs a command for its sibling or for another property.
    The annotations are used for sampling only, never for features/inference."""
    peers={}
    for key,v in DEV.items():
        names=[t["name"] for t in v.catalog(lang)]
        peers[key]={n:names[i^1] for i,n in enumerate(names)}
    pos={}
    for i,r in enumerate(rows):
        if r["group"]=="call":
            j=next(j for j,t in enumerate(r["tools"]) if t["name"]==r["target"])
            pos.setdefault((r["source"],r["target"]),[]).append((i,j))
    links=[]
    for i,r in enumerate(rows):
        if r["group"] not in ("call","near"):
            continue
        key,name=r["source"],r["target"]
        if r["group"]=="call":
            name=peers[key][name]
        j=next((k for k,t in enumerate(r["tools"]) if t["name"]==name),None)
        if j is not None:
            for a,b in pos[key,name]:
                links.append((a,b,i,j))
    return np.array(links,dtype=np.int32)


def corpus(lang):
    dev=data(lang)
    aux=natural(lang)
    with np.load(CACHE/f"base-{lang}.npz") as f:
        d=dict(f)
    assert d["source"]==fingerprint(dev) and d["aux"]==fingerprint(aux)
    with np.load(CACHE/f"extra-{lang}.npz") as f:
        assert f["code"]==digest(Path("benchmarks/alignment20.py"))
        assert f["lex"]==digest(ROOT/f"{lang}.xz")
        def pad(x):
            return np.pad(x,((0,0),(0,1),(0,0)))
        d["x"]=np.concatenate((d["x"],pad(f["local"])),axis=2)
        d["near"],d["other"]=pad(f["near"]),pad(f["other"])
        d["live"]&=f["active"]
    d["links"]=minimal_pairs(dev,lang)
    assert np.all(d["fold"][d["links"][:,0]]==d["fold"][d["links"][:,2]])
    return d


def pair_loss(z,links):
    """Differentiate softplus(2 - (tool_A - null_A) + (tool_B - null_B)).
    Each comparison is about a single schema, yet spans two distinct queries."""
    a,b,i,j=links.T
    gap=z[i,j]-z[i,-1]-z[a,b]+z[a,-1]+2.
    p=1./(1.+np.exp(-np.clip(gap,-40,40)))
    g,h=np.zeros_like(z),np.zeros_like(z)
    for row,col,sign in ((i,j,1),(i,-1,-1),(a,b,-1),(a,-1,1)):
        np.add.at(g,(row,col),sign*p/8)
        np.add.at(h,(row,col),p*(1.-p)/8)
    return g,h


def train(d,mask,tag):
    import lightgbm as gbm
    alpha,context,augment=VARIANTS[tag]
    x=d["x"][mask]
    y=d["y"][mask]
    keep=d["links"]
    keep=keep[mask[keep[:,0]] & mask[keep[:,2]]]
    ids=np.cumsum(mask)-1
    links=keep.copy()
    links[:,[0,2]]=ids[keep[:,[0,2]]]
    if context:
        original=np.concatenate([x,d["near"][mask]],axis=2)
        if augment:
            other=np.concatenate([x,d["other"][mask]],axis=2)
            x=np.concatenate([original,other])
        else:
            x=original
    n,m,c=x.shape
    labels=y[:,None]==np.r_[np.arange(m-1),-1]
    if augment:
        labels=np.tile(labels,(2,1))
    inputs=np.ascontiguousarray(x.reshape(-1,c))
    ds=gbm.Dataset(inputs,label=labels.astype(float).ravel())
    def objective(raw,ds):
        z=raw.reshape(-1,m)
        g,h=derivatives(z[:len(y)],y,"explicit")
        if alpha:
            grad,curv=pair_loss(z[:len(y)],links)
            g+=alpha*grad
            h+=alpha*curv
        if augment:
            dg,dh=derivatives(z[len(y):],y,"explicit")
            g=np.concatenate((g,augment*dg))
            h=np.concatenate((h,augment*dh))
        return g.ravel(),h.ravel()
    params=dict(objective=objective,num_threads=4,force_col_wise=True,verbosity=-1,
                deterministic=True,seed=2020,max_depth=6,num_leaves=13,
                learning_rate=.080,min_data_in_leaf=14,lambda_l2=1.3,max_bin=63,
                feature_fraction=.69,boost_from_average=False)
    m=gbm.train(params,ds,ROUNDS)
    model=packed(m,np.arange(c))
    ref=m.predict(inputs[::37],raw_score=True,num_threads=2)
    np.testing.assert_allclose(evaluate(model,inputs[::37]),ref,atol=1.e-6)
    return model


def fit(lang,d,tag):
    z=np.zeros(d["x"].shape[:2])
    alt=np.zeros_like(z)
    for f in DEV:
        held=d["fold"]==f
        model=train(d,~held,tag)
        x=d["x"][held]
        if VARIANTS[tag][1]:
            z[held]=predictions(model,np.concatenate((x,d["near"][held]),axis=2))
            alt[held]=predictions(model,np.concatenate((x,d["other"][held]),axis=2))
        else:
            z[held]=predictions(model,x)
            alt[held]=z[held]
    np.savez(CACHE/f"fit-{lang}-{tag}.npz",z=z,other=alt)
    print(lang,tag,len(d["links"]),flush=True)


if __name__=="__main__":
    both={lang:corpus(lang) for lang in ("en","ru")}
    for tag in VARIANTS:
        for lang,d in both.items():
            fit(lang,d,tag)

