"""Fit an admission rule on experiment 8 only. Evaluate it on new schemas once."""
import argparse
from collections import defaultdict
from copy import copy
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from benchmarks.ablation9 import Forced, filter_support, scores
from benchmarks.compare8 import assess, digest, metrics, save
from benchmarks.report9 import both_correct, read
from benchmarks.tact10 import OUT, fingerprint
from toodles.data import words
from toodles.router4 import align, fit, linear, surface
from toodles.runtime import routing_text
from toodles.values3 import candidates

FAMILIES = ("base","F","gate","joint","positive","compact")
FIXED = ("base","F","FN")
CLASSIFIERS = ("joint","positive","compact")


def support_file(version):
    return Path(f"benchmarks/support{version}.json")


def numerics(text,lang):
    return sum(op=="number" for _,op,_ in candidates(text.split(),lang))


@lru_cache(maxsize=16384)
def lexical(q,phrase):
    """Character n-grams, exact task words and alignment without an embedding model."""
    v,a = surface(q)
    u,b = surface(phrase)
    qry = set(q.split())
    keys = set(phrase.split())
    inter = sum(len(w)>2 for w in qry & keys)
    return (float(v@u), *align(a,b)[:4], float(a[0]@b[0]),
            inter/max(1,sum(len(w)>2 for w in qry)),inter/max(1,sum(len(w)>2 for w in keys)))


def bank(q,examples,vectors=None):
    if vectors is None:
        sims = np.array([lexical(q,p) for p in examples])
        return np.r_[sims.max(0),sims[:,0].mean()]
    sims = np.array([vectors[q][0] @ vectors[p][0] for p in examples])
    return np.array([sims.max(),sims.mean()])


def with_gaps(evidence, relative):
    """Compare only with other tools in this request, in a permutation-equivariant way."""
    x = np.array(evidence, dtype=float)
    values = np.array(relative,dtype=float)
    if len(x)==1:
        return np.c_[x,np.zeros_like(values)]
    ordered = np.sort(values,axis=0)
    others = np.where(values==ordered[-1], ordered[-2], ordered[-1])
    return np.c_[x,values-others]


def lexical_inputs(q,lang,tools,support):
    x, rel = [], []
    count = numerics(q,lang)
    for tool in tools:
        d = lexical(q," ".join(words(tool["description"])))
        group = support[tool["name"]]
        p = bank(q,group["positive"])
        n = bank(q,group["negative"])
        k = sum(f["type"]=="integer" for f in tool["parameters"]["properties"].values())
        x.append(np.r_[d,p,n,p-n,float(count==k),abs(count-k)])
        rel.append([d[0],p[0],p[0]-n[0],p[1],d[1],p[2]])
    return with_gaps(x,rel)


def lexical_prior(x):
    # First 8 elements are description features, next 9 are positive examples.
    return x[:,0]+x[:,8]+.35*(x[:,1]+x[:,9])


def order(values):
    top = np.argsort(-values,kind="stable")
    return top[np.isfinite(values[top])][:3]


def evidence(session, tools, support, utterance):
    """Only inference-time inputs. No case ID, target, rival ID or missing schema."""
    from toodles.typed4 import intent, cues, compatibility
    from toodles.route5 import prefix, variants
    base = session.selector
    lang = session.lang
    text = routing_text(words(utterance), lang)
    q = intent(text,lang)
    if not q:
        return {}
    compact = lexical_inputs(q,lang,tools,support)
    compact_top = order(lexical_prior(compact))
    features = {"compact":(compact_top,compact[compact_top])}
    strings = list(dict.fromkeys([q, prefix(q,lang)]))
    cache = {**base.cache, **dict(zip(strings, base.encoder.encode(strings), strict=True))}
    prior = base.index.closest([cache[q][0]])[0]
    vals = variants(q,base.desc,cache,base.model,prior)[session.method]
    cut = base.model["thresholds"][session.method]
    if not np.isfinite(vals).any():
        return features
    obs = cues(q,lang)
    vectors = {**session.support_vectors, q:cache[q]}
    evidence_pos, evidence_neg, rel = [], [], []
    for i,(name,(description,fields,spec)) in enumerate(zip(base.names,base.desc,strict=True)):
        examples = support[name]
        p = bank(q, examples["positive"],vectors)
        n = bank(q, examples["negative"],vectors)
        d = cache[q][0] @ cache[description][0]
        field = cache[q][0] @ cache[fields][0]
        x = compact[i]
        # Exactly the description and positive columns. Negative features and
        # their cross-tool gaps are excluded in the positive-only comparison.
        evidence_pos.append(np.r_[vals[i]-cut,d,field,p,compatibility(obs,spec),x[:17],x[35:37]])
        evidence_neg.append(np.r_[n,p-n,x[17:35]])
        rel.append([vals[i],d,p[0],p[1],x[0],x[8],p[0]-n[0],x[8]-x[17]])
    rel = np.array(rel)
    pos = np.array(evidence_pos)[:,3]
    neg = np.array(evidence_neg)[:,0]
    f = scores(vals,cut,pos)
    top = order(f)
    for arm,raw in (("base",vals),("F",f),("FN",scores(vals,cut,pos,neg))):
        ranking = order(raw)
        features[arm] = (ranking, raw[ranking]-cut)
    positive = with_gaps(evidence_pos,rel[:,:6])
    negative = with_gaps(evidence_neg,rel[:,6:])
    features["joint"] = (top,np.c_[positive,negative][top])
    features["positive"] = (top,positive[top])
    return features


def bind(session,tools,support):
    strings = list(dict.fromkeys(x for t in tools for texts in support[t["name"]].values() for x in texts))
    session.support_vectors = dict(zip(strings,session.selector.encoder.encode(strings),strict=True))


def collect(engine,lang,source,version):
    data = source.cases(lang)
    examples,removed = filter_support(lang,data,read(support_file(version))[lang])
    grouped = defaultdict(list)
    for r in data:
        grouped[fingerprint(r["tools"])].append(r)
    actions = [t["name"] for t in source.catalog(lang)]
    results = []
    for batch in grouped.values():
        tools = batch[0]["tools"]
        session = engine.open(lang,tools)
        bind(session,tools,examples)
        for row in batch:
            x = evidence(session,tools,examples,row["text"])
            target = row["expected"].get("tool")
            label = next((i for i,t in enumerate(tools) if t["name"]==target),-1)
            results.append(dict(row=row, fold=actions.index(row["target"])//2, x=x, label=label))
    return results, dict(input_hash=fingerprint(data),support_hash=digest(support_file(version)),
                         removed=removed, cleaned_hash=fingerprint(examples))


def train(data):
    models = {}
    for family in CLASSIFIERS:
        selected = [(r["x"][family],r["label"]) for r in data if family in r["x"]]
        x = np.vstack([v for (_,v),_ in selected])
        y = np.concatenate([choices==label for (choices,_),label in selected])
        models[family] = dict(**fit(x,y),pairs=len(x),positives=int(y.sum()))
    return models


def winner(x, family, models):
    key = "joint" if family=="gate" else family
    if key not in x:
        return -1,None
    indices, values = x[key]
    scores = linear(models[key],values) if key in models else values
    idx = 0 if family=="gate" else int(np.argmax(scores))
    return int(indices[idx]),float(scores[idx])


def threshold(negative_scores,rate=.05):
    cap = int(rate*len(negative_scores))
    finite = sorted([s for s in negative_scores if s is not None],reverse=True)
    return float(np.nextafter(finite[cap],np.inf)) if len(finite)>cap else None


def calibrate(data):
    pooled = defaultdict(list)
    for fold in range(6):
        train_rows = [r for r in data if r["fold"]!=fold]
        models = train(train_rows)
        for r in data:
            if r["fold"]==fold and r["label"]<0:
                for family in FAMILIES:
                    pooled[family].append(winner(r["x"],family,models)[1])
    assert all(len(v)==168 for v in pooled.values())
    return {k:threshold(v) for k,v in pooled.items()}


def learn(engine,lang):
    from benchmarks import novel8
    data,meta = collect(engine,lang,novel8,8)
    models = train(data)
    limits = calibrate(data)
    print(lang,meta,limits,flush=True)
    save(OUT/f"gate-{lang}.json",dict(models=models,limits=limits,meta=meta))


def proposals(x,models,limits):
    for family in (*FAMILIES, "FN"):
        ix,value = winner(x,family,models)
        if family in FIXED:
            yield family,ix if value is not None and value>=0 else -1,value
        if family in FAMILIES:
            cut = limits[family]
            yield family+"-cal",ix if value is not None and (cut is None or value>=cut) else -1,value
            yield family+"-open",ix,value


def summarize(rows):
    return dict(**metrics(rows),both=both_correct(rows),
                groups={g:metrics([r for r in rows if r["group"]==g])
                        for g in sorted({r["group"] for r in rows})})


def evaluate(engine,lang):
    from benchmarks import novel10
    path = OUT/f"gate-{lang}.json"
    fitted = read(path)
    data,meta = collect(engine,lang,novel10,10)
    outputs = defaultdict(list)
    sessions = {}
    for r in data:
        row = r["row"]
        tools = row["tools"]
        key = fingerprint(tools)
        if key not in sessions:
            sessions[key] = engine.open(lang,tools)
        choices = list(proposals(r["x"],fitted["models"],fitted["limits"]))
        if r["label"]>=0:
            choices.append(("oracle",r["label"],None))
        cache = {-1:dict(status="no_call")}
        for arm,ix,value in choices:
            if ix not in cache:
                forced = copy(sessions[key])
                forced.selector = Forced(ix+1)
                cache[ix] = forced.predict(row["text"])
            got = cache[ix]
            outputs[arm].append(dict(id=row["id"], target=row["target"], group=row["group"],
                                     score=value, prediction=got, **assess(row,got)))
    results = dict(meta=meta, frozen_model=digest(path), stats={})
    for arm,rows in outputs.items():
        stats = summarize(rows) if arm!="oracle" else metrics(rows)
        results["stats"][arm] = stats
        save(OUT/f"{lang}-{arm}.json",rows)
        print(lang,arm,stats["hits"],stats["selected"],stats["neg_false"],stats["neg_attempt"],stats.get("both"),flush=True)
    save(OUT/f"{lang}.json",results)


if __name__=="__main__":
    from toodles.runtime import Engine
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("learn","evaluate"))
    op = parser.parse_args().stage
    engine = Engine(normalize_timers=True)
    for language in ("ru","en"):
        (learn if op=="learn" else evaluate)(engine,language)
