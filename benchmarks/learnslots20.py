"""Fit a one-word schema-conditioned pointer on development requests with a call."""
import numpy as np
from benchmarks.dev20 import data,tokens
from benchmarks.fit14 import packed
from benchmarks.guard14 import evaluate
from benchmarks.slots20 import ROOT,matrix
from toodles.ground import FIX,ROOM


def examples(lang):
    for row in data(lang):
        exp=row["expected"]
        t=tokens(row["text"],lang)
        if exp["status"]!="call" or FIX.intersection(t):
            continue
        tool=next(t for t in row["tools"] if t["name"]==exp["tool"])
        props=tool["parameters"]["properties"]
        fields=[k for k,p in props.items() if p["type"]=="string"]
        if len(fields)!=1:
            continue
        key=fields[0]
        label=props[key]["description"].lower()
        if ROOM.search(label):
            continue
        ctx=" ".join([tool["description"],*(p["description"] for p in props.values())]).lower()
        vals,x=matrix(t,lang,label,ctx)
        wanted=exp["arguments"][key]
        if wanted in vals:
            yield row["source"],x,np.asarray([v==wanted for v in vals],np.int32)


def fit(rows):
    import lightgbm as gbm
    x=np.concatenate([a for _,a,_ in rows])
    y=np.concatenate([b for _,_,b in rows])
    params=dict(objective="binary",num_threads=2,deterministic=True,force_col_wise=True,verbosity=-1,
                seed=208,max_depth=6,num_leaves=12,learning_rate=.087,min_data_in_leaf=8,
                lambda_l2=1.,max_bin=63,feature_fraction=.66,boost_from_average=True)
    model=gbm.train(params,gbm.Dataset(x,label=y),90)
    p=packed(model,np.arange(x.shape[1]))
    np.testing.assert_allclose(evaluate(p,x),model.predict(x,raw_score=True,num_threads=2),atol=1.e-6)
    return p


def train(lang):
    rows=list(examples(lang))
    path=ROOT/f"{lang}.npz"
    ROOT.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(path,**fit(rows))
    print(lang,len(rows),"queries",path.stat().st_size,"bytes")


def validate(lang):
    """Exclude each old catalog from pointer fitting. Other rules are fixed."""
    import json
    from unittest.mock import patch
    from benchmarks import slots20
    from benchmarks.dev20 import CACHE, fingerprint
    rows=data(lang)
    cache=json.loads((CACHE/f"slots-{lang}.json").read_text())
    assert cache["source"]==fingerprint(rows)
    raw=dict(zip(dict.fromkeys((r["text"],fingerprint(t)) for r in rows for t in r["tools"]),
                 cache["values"],strict=True))
    train_rows=list(examples(lang))
    totals=np.zeros(5,int)
    for fold in sorted({i for i,_,_ in train_rows}):
        model=fit([r for r in train_rows if r[0]!=fold])
        counts=np.zeros(5,int)
        for row in rows:
            expected=row["expected"]
            if row["source"]!=fold or expected["status"]!="call":
                continue
            tool=next(t for t in row["tools"] if t["name"]==expected["tool"])
            args=(tokens(row["text"],lang),lang,tool,raw[row["text"],fingerprint(tool)])
            old=slots20.frozen(*args)==expected
            with patch.object(slots20,"_pointer",lambda t,l,label,ctx,prior:prior):
                cues=slots20.resolve(*args)==expected
            with patch.object(slots20,"_load",lambda _:model):
                crossfit=slots20.resolve(*args)==expected
            counts+=[1,old,cues,crossfit,old and not crossfit]
        totals+=counts
        print(lang,fold,*counts)
    print(lang,"rows | previous | cues | crossfit | regressions",*totals)


if __name__=="__main__":
    from argparse import ArgumentParser
    parser=ArgumentParser()
    parser.add_argument("--validate",action="store_true")
    args=parser.parse_args()
    for lang in ("en","ru"):
        (validate if args.validate else train)(lang)
