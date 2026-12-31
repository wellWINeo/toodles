"""Combine general schema matching with a small index of familiar requests."""
import json
from pathlib import Path
import re
import time

import numpy as np

from . import corpus3, holdout4, real4
from .corpus5 import training
from .data import words
from .exp4 import ROOT, rows, calibrate, evaluate
from .router4 import decision
from .semantic4 import Semantic
from .typed4 import describe, intent, cues, score_one

OUT = Path("results/exp5")
OPTIONS = ("roles", "constrained", "prefix", "examples", "combined", "guard", "strict", "contrast", "balanced", "evidence", "precise", "anchored")


def build_index(mix, lang, encoder, path):
    groups = {}
    for src in ("natural", "synthetic"):
        for c in mix[src]:
            q = intent(c.text,lang)
            if not q:
                continue
            key = c.labels[-1].get("tool")
            if key is None:
                if src != "natural":
                    continue
                label = ""
            else:
                d = next(t for t in c.tools if t["name"]==key)
                label = describe(d)[0]
            bucket = groups.setdefault(label, {})
            if len(bucket) < (600 if src=="natural" else 48):
                bucket[q]=None
    labels, queries = [], []
    for label, queries_by_action in groups.items():
        labels.extend([label]*len(queries_by_action))
        queries.extend(queries_by_action)
    vec = np.stack([e[0] for e in encoder.encode(queries)])
    np.savez_compressed(path, keys=np.asarray(labels), vectors=vec.astype(np.float16))


def prefix(q,lang):
    # Textual head independent from the number/order of exposed functions.
    text = re.split(r"\b(?:на|из|в|через|номер|for|in|from|at|to|number)\b", q, maxsplit=1)[0].strip()
    return " ".join((text if len(text.split())>=2 else q).split()[:4])


def action(text):
    # Polarity of the requested operation. Ambiguous descriptions remain neutral.
    opposite = (r"^(?:старт|нач|запуст|запуск|включ|включи|возобнов|подним|повыс|увелич|откр|добав|заве|созда|установ|start|begin|resume|enable|raise|increase|open|add|create|set)",
                r"^(?:остан|приостанов|отмени|отмена|заверш|выключ|отключ|сниз|уменьш|закр|удал|сотри|сними|stop|pause|suspend|cancel|finish|disable|decrease|reduce|close|remove|delete|clear)")
    flags = [any(re.search(pt, w) for w in text.split()[:4]) for pt in opposite]
    return int(flags[0])-int(flags[1])


def variants(q, desc, enc, model, prior):
    if not q:
        return {k:np.full(len(desc), -np.inf) for k in OPTIONS}
    lang=model["lang"]
    scores=score_one(q,lang,desc,enc,model)
    base=scores["roles"]
    n,d,p,r,b=cues(q,lang)
    penalty=[]
    for _,_,(k,t,s,h,a) in desc:
        penalty.append(-2.5*int(n>k) - 2*int(d and not t) - 2*int(p and not s)
                       - 2*int(r and not h) - 1.4*int(b and not a and n==0 and r))
    constrained=base+np.asarray(penalty)
    short=enc[prefix(q, lang)][0]
    cos=np.asarray([short@enc[key][0] for key,_,_ in desc])
    complete=np.asarray([enc[q][0]@enc[key][0] for key,_,_ in desc])
    focus=constrained+6*np.maximum(cos-complete,0)
    # A strong nearest example can resolve a known description but never
    # manufactures an action that is absent from the current catalog.
    label, similarity = prior
    boost=np.zeros(len(desc))
    if similarity > .66:
        for i,(name,_,_) in enumerate(desc):
            if name == label:
                boost[i] = 4+14*(similarity-.66)
            elif not label:
                boost[i] = -4
    def gated(minimum):
        score = focus.copy()
        if similarity > minimum:
            matches = np.array([label==name for name,_,_ in desc])
            if not label or (not np.any(matches) and similarity>.95):
                score[:] = -np.inf
            elif matches.any():
                score[matches] += 5 + 14*(similarity-minimum)
        return score
    guard, strict = gated(.80), gated(.87)
    direction = action(q)
    contrast = guard-np.asarray([4. if direction*action(d)<0 and not meta[-1] else 0.
                                 for d,_,meta in desc])
    # Do not let a long list of matching types swamp a semantic mismatch.
    # A shorter role list should not by itself be evidence against a call.
    bonus=np.array([1.3*(n==k and n>0) + 1.2*(d and t) + 1.1*(p and s)
                    + 1.3*(r and h) + .8*(b and a) for _,_,(k,t,s,h,a) in desc])
    exact=np.array([len(name.split())>=2 and (q+" ").startswith(name+" ") and n<=meta[0]
                    and (not d or meta[1]) and (not r or meta[3]) for name,_,meta in desc])
    anchored=np.where(exact,np.maximum(focus,8.),strict)
    balanced=anchored-bonus
    # Similarity normalization for a request with several extra arguments.
    evidence=balanced+3*(cos-.45)
    precise=anchored-.5*bonus
    return dict(roles=base,constrained=constrained,prefix=focus,
                examples=base+boost, combined=focus+boost,guard=guard,strict=strict,contrast=contrast,
                balanced=balanced,evidence=evidence,precise=precise,anchored=anchored)


class Index:
    def __init__(self,path):
        with np.load(path,allow_pickle=False) as archive:
            self.vec=archive["vectors"].astype(np.float32)
            self.keys=archive["keys"]

    def closest(self,queries):
        result=[]
        for i in range(0,len(queries),256):
            scores=np.stack(queries[i:i+256])@self.vec.T
            for row in scores:
                j=int(np.argmax(row))
                result.append((self.keys[j],float(row[j])))
        return result


def batch_scores(model, index, encoder, groups):
    lang=model["lang"]
    prepared=[(intent(text,lang),[describe(t) for t in tools]) for text,tools in groups]
    strings=list(dict.fromkeys(s for q,descs in prepared for d,f,_ in descs
                               for s in (d,f,q,prefix(q,lang)) if s))
    enc=dict(zip(strings,encoder.encode(strings),strict=True))
    priors=index.closest([enc[q][0] if q else np.zeros(384,np.float32) for q,_ in prepared])
    result={k:[] for k in OPTIONS}
    for (q,desc),prior in zip(prepared,priors):
        for k,v in variants(q,desc,enc,model,prior).items():
            result[k].append(v)
    return result


class Selector:
    def __init__(self, encoder, model, index, tools):
        self.encoder,self.model,self.index=encoder,model,index
        self.names = [t["name"] for t in tools]
        self.desc=[describe(t) for t in tools]
        strings=list(dict.fromkeys(t for d,f,_ in self.desc for t in (d,f)))
        self.cache=dict(zip(strings,encoder.encode(strings),strict=True))

    def select(self,text,method,*,trace=None):
        lang=self.model["lang"]
        q=intent(text,lang)
        threshold = self.model["thresholds"][method]
        if trace is not None:
            trace.update(query=q, threshold=threshold, candidates=[], reason="filtered")
        if not q:
            return 0
        vals=list(dict.fromkeys([q,prefix(q,lang)]))
        enc={**self.cache, **dict(zip(vals,self.encoder.encode(vals),strict=True))}
        prior=self.index.closest([enc[q][0]])[0]
        scores=variants(q,self.desc,enc,self.model,prior)[method]
        selected = decision(scores, threshold)
        if trace is not None:
            # Use the same scores and tie order as decision(). A veto is -inf
            # internally and must never leak as a non-JSON number to the client.
            order = np.argsort(-scores, kind="stable")[:3]
            ranked = [dict(name=self.names[i], score=float(scores[i]))
                      for i in order if np.isfinite(scores[i])]
            reason = "selected" if selected else ("threshold" if ranked else "guard")
            trace.update(candidates=ranked, reason=reason)
        return selected


def run():
    OUT.mkdir(exist_ok=True,parents=True)
    net=Semantic(bits=4)
    for lang in ("ru","en"):
        model=json.loads((ROOT/f"{lang}-typed.json").read_text())["model"]
        mix,_=training(lang,extra=False)
        path=OUT/f"{lang}-index.npz"
        build_index(mix,lang,net,path)
        index=Index(path)
        held,ds,real=holdout4.samples(lang),corpus3.dataset(lang),real4.dataset(lang)
        stats={}
        for k,cases in (("calibration",held["calibration"]),("challenge",held["challenge"]),
                        ("known",ds["test"]),("unseen",ds["unseen"]),("domains",ds["domains"]),
                        ("real_dev",real["dev"])):
            score=batch_scores(model,index,net,rows(cases))
            if k=="calibration":
                calibrate(model,score,cases)
            stats[k]=evaluate(model,score,cases)
            print(lang,k,[(m,s["hits"],s["false"]) for m,s in stats[k].items()],flush=True)
        (OUT/f"{lang}-router.json").write_text(json.dumps(dict(model=model,stats=stats,
              count=len(index.keys),bytes=path.stat().st_size),indent=2)+"\n")


if __name__=="__main__":
    run()
