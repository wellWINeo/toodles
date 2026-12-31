"""Verify every member of a dynamic menu without using any identifier as input."""
import json
from pathlib import Path
import re
import numpy as np

from .compact11 import DEFAULT, CompactRecognizer, Menu, Router, recurrent
from .data import words
from .infer3 import validate_tools
from copy import deepcopy
from .router4 import linear

EXTRA = DEFAULT.parent/"verify12"


def input_features(x,router):
    base = recurrent(x,router.w,router.config["depth"])
    early = recurrent(x,router.early,router.config["draft_depth"])
    # The English name channel now repeats the description as in Russian.
    # Drop its redundant columns before fitting the verifier.
    scores = np.column_stack([base,early,x[:,:36],x[:,61:]])
    compare = scores[:,[0,1,3,4,5,7,9,10,12,16,17,18,19,20,23,26,27,28,33]]
    if len(compare)>1:
        ordered = np.sort(compare,axis=0)
        delta = compare-np.where(compare==ordered[-1],ordered[-2],ordered[-1])
    else:
        delta = np.zeros_like(compare)
    return np.column_stack([scores,delta])


def bind(router,tools):
    return Menu(router.bank,[dict(t,name=t["description"]) for t in tools])


class Selector:
    def __init__(self,router,tools,gate):
        self.router = router
        self.menu = bind(router,tools)
        self.names = [t["name"] for t in tools]
        self.threshold = gate["threshold"]
        self.gate = gate

    def select(self,text,method=None,*,trace=None):
        from .typed4 import intent
        q = intent(text,self.router.lang)
        if trace is not None:
            trace.update(query=q,threshold=self.threshold,candidates=[],reason="filtered")
        if not q:
            return 0
        x = self.menu.features(q)
        features = input_features(x,self.router)
        scores = linear(self.gate,features)
        order = np.argsort(-scores,kind="stable")
        j = int(order[0])
        ok = scores[j]>=self.threshold and (len(order)<2 or scores[j]>scores[order[1]])
        if trace is not None:
            trace.update(candidates=[dict(name=self.names[i],score=float(scores[i])) for i in order[:3]],
                         reason="selected" if ok else "threshold")
            if not ok:
                early = features[:,1]
                pos = int(early.argmax())
                _,_,spec,strings = self.menu.items[pos]
                cut = self.router.config["draft_cut"]
                if (spec[0] or spec[-1] or strings) and early[pos]>=cut and (early==early[pos]).sum()==1:
                    trace["preview"] = dict(name=self.names[pos],score=float(early[pos]),cut=cut)
        return j+1 if ok else 0


def spoken(tokens, lang, soft):
    """Keep the original transcript visible and align remaining CTC rows with the input."""
    i = 0
    wake = {"салют","джой","сбер","афина","алиса","пожалуйста"} if lang=="ru" else {"alexa","please"}
    while i<len(tokens) and tokens[i] in wake:
        i+=1
    tokens = list(tokens[i:])
    if soft is not None:
        soft = soft[i:]
    if lang=="ru":
        if tokens[:1]==["засеки"] and any(re.match("минут|секунд|час",t) for t in tokens[1:]):
            tokens = ["поставь","таймер"]+[t for t in tokens[1:] if t!="пожалуйста"]
            soft = None
        if (len(tokens)>1 and tokens[-2]=="максимальную" and tokens[-1] in ("громкость","яркость")
                and not any(w in tokens for w in ("выше","ниже","меньше","больше","не"))):
            tokens = tokens[:-2]+[tokens[-1],"на","100","процентов"]
            soft = None
    return tokens,soft


class Recognizer(CompactRecognizer):
    def predict(self,text,soft=None,*,trace=None):
        tokens = (words(text) if soft is None else text.split()) if isinstance(text,str) else text
        tokens,soft = spoken(tokens,self.lang,soft)
        if re.search(r"\b(?:а потом|а затем|и затем|and then)\b"," ".join(tokens)):
            if trace is not None:
                trace.clear()
                trace.update(reason="sequence",candidates=[],passes=[])
            return dict(status="no_call")
        return super().predict(tokens,soft,trace=trace)


class Engine:
    def __init__(self,path=DEFAULT,*,extra=EXTRA,normalize_timers=True,policy="balanced"):
        self.tracks = {}
        self.path = Path(path)
        self.normalize_timers = normalize_timers
        self.gates={}
        self.extra = Path(extra)
        self.policy = policy

    def open(self,lang,tools):
        from .weights11 import load_decoder
        if lang not in ("en","ru"):
            raise ValueError("Unsupported language")
        validate_tools(tools)
        if lang not in self.gates:
            gate = json.loads((self.extra/f"{lang}.json").read_text())
            decoder,_,vocab = load_decoder(lang,self.path)
            router = Router(self.path/lang)
            if gate["lang"]!=lang or router.lang!=lang:
                raise ValueError("Wrong language for verifier")
            gate["threshold"] = gate["cuts"][self.policy]
            self.tracks[lang] = router,decoder,vocab
            self.gates[lang] = gate
        router,decoder,vocab = self.tracks[lang]
        tools=deepcopy(tools)
        return Recognizer(None,tools,dict(lang=lang,method="verify"),None,decoder,vocab,
                          normalize_timers=self.normalize_timers,selector=Selector(router,tools,self.gates[lang]))
