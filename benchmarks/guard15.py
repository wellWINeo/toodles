"""Two small calibrated rankers sharing one feature pass."""
from pathlib import Path
import numpy as np
from benchmarks.guard14 import Guard, Base, ROOT as PREV, augment, eligible, evaluate
from benchmarks.scope15 import CANCEL, costs
from benchmarks.slots15 import resolve

ROOT=PREV.parent/"guard15"


class Mixed(Guard):
    def select(self,text,method=None,*,trace=None):
        q="" if CANCEL.search(text) else eligible(text,self.router.lang)
        if trace is not None:
            trace.update(query=q,threshold=self.threshold,candidates=[],reason="filtered")
        if not q:
            return 0
        x=augment(self.base,q,self.tools,self.schemas)
        a,b,mix,p,s=self.weights
        scores=evaluate(a,x)
        if b is not None:
            scores=(1.-mix)*scores+mix*evaluate(b,x)
        scores=scores-p*x[:,183].astype(float)-s*costs(q,self.tools)
        order=np.argsort(-scores,kind="stable")
        j=int(order[0])
        ok=scores[j]>=self.threshold and (len(order)<2 or scores[j]>scores[order[1]])
        if trace is not None:
            trace.update(reason="selected" if ok else "threshold",
                         candidates=[dict(name=self.names[i],score=float(scores[i])) for i in order[:3]])
            if not ok:
                draft={}
                self.base.select(text,method,trace=draft)
                if "preview" in draft:
                    trace["preview"]=draft["preview"]
        return j+1 if ok else 0


class Engine(Base):
    def __init__(self,mode="strict",path=ROOT):
        super().__init__()
        if mode not in ("strict","recall","cautious","robust","pool"):
            raise ValueError(f"Unknown operating point {mode}")
        self.mode=mode
        self.folder=Path(path)
        self.model={}

    def open(self,lang,tools):
        session=super().open(lang,tools)
        if lang not in self.model:
            with np.load(self.folder/f"{lang}.npz",allow_pickle=False) as f:
                self.model[lang]=dict(f)
        config=self.model[lang]
        if str(config["lang"])!=lang:
            raise ValueError("Wrong language for verifier")
        def component(tag):
            return {k[len(tag):]:v for k,v in config.items() if k.startswith(tag)}
        single=len(tools)==1
        a,b=(component("solo_"),None) if single else (component("orig_"),component("aug_"))
        params=(a,b,*[float(config[k]) for k in ("mix","p","s")])
        cut=float(config["single" if single else self.mode])
        session.selector=Mixed(session.selector,session.tools,params,cut)
        session.resolve=resolve
        return session
