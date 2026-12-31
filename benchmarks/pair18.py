"""Independent tool scores and a query-only learned no_call for Compact 18."""
import numpy as np
from benchmarks.guard14 import evaluate
from benchmarks.pair16 import Base,DEFAULT,MODES,Selector as Parent
from benchmarks.semantics16 import semantic
from benchmarks.coverage18 import coverage
from benchmarks.contrast18 import features

ROOT=DEFAULT.parent/"pair18"
CONTROLS=("base","random","random2","randomneg","top1","top2","light","strong","reject")


def margin(x,raw,penalties):
    out=raw[...,:-1]-raw[...,[-1]]
    for coeff,col in zip(penalties,(183,211,212,227,257),strict=True):
        if coeff:
            out-=coeff*x[...,:-1,col].astype(float)
    return out


class Selector(Parent):
    def scores(self,text):
        r=self.encoder.router
        tools=self.encoder.tools
        x,active,q=self.encoder.encode(text)
        extra=np.column_stack([semantic(text,tools),coverage(text,tools,r.bank),
                               [features(text,t,r.lang) for t in tools]]).astype(np.float32)
        x=np.column_stack([x,np.pad(extra,((0,1),(0,0)))])
        raw=evaluate(self.model,x)
        return margin(x,raw,self.model["penalties"]),float(raw[-1]),active,q


class Engine(Base):
    def __init__(self,mode="strict",folder=ROOT):
        from pathlib import Path
        super().__init__()
        if mode not in MODES and mode not in CONTROLS:
            raise ValueError(f"Unknown operating point {mode}")
        self.folder=Path(folder)
        self.mode=mode
        self.model={}

    def open(self,lang,tools):
        from benchmarks.slots18 import resolve
        session=super().open(lang,tools)
        if lang not in self.model:
            prefix=self.mode if self.mode in CONTROLS else None
            stem=lang if not prefix else f"{lang}-{prefix}"
            folder=self.folder if not prefix else self.folder.parent/"ablation18"
            with np.load(folder/f"{stem}.npz",allow_pickle=False) as f:
                self.model[lang]=dict(f)
        config=self.model[lang]
        if str(config["lang"])!=lang:
            raise ValueError("Wrong language for verifier")
        cut=float(config["strict" if self.mode in CONTROLS else self.mode])
        session.selector=Selector(session.selector.router,session.tools,config,cut,False)
        session.resolve=resolve
        return session
