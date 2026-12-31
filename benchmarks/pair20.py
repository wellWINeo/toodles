"""A menu-independent score per schema, followed by a contrast-aware final decision."""
import numpy as np
from benchmarks.guard14 import evaluate
from benchmarks.pair16 import Encoder,DEFAULT
from benchmarks.pair18 import margin
from benchmarks.semantics16 import semantic
from benchmarks.coverage18 import coverage
from benchmarks.contrast18 import features
from benchmarks.alignment20 import align,LATE_CANCEL
from benchmarks.shrink20 import Engine as Base
from benchmarks.slots20 import resolve

ROOT=DEFAULT.parent/"choice20"
CONTROLS=("plain","paired","relative","drop","nopair")
MODES=("strict","pool","cautious","robust","recent","raw")


class Selector:
    def __init__(self,router,tools,cfg,mode):
        self.encoder=Encoder(router,tools)
        self.router=router
        self.names=[t["name"] for t in tools]
        self.threshold=float(cfg[mode])
        self.penalties=cfg["penalties"]
        def branch(prefix):
            return {k[len(prefix):]:v for k,v in cfg.items() if k.startswith(prefix)}
        self.independent=branch("local_")
        self.contrast=branch("contrast_")
        self.mix=float(cfg["mix"])
        if len(tools)==1 and self.mix:
            # There is no competing description to contrast in a singleton.
            self.mix=0.
            self.threshold=float(cfg["single_"+mode])

    def inspect(self,text):
        r=self.router
        ts=self.encoder.tools
        x,active,q=self.encoder.encode(text)
        active=active and not LATE_CANCEL.search(text)
        extra,near,_=align(text,ts,r.lang)
        row=np.column_stack([semantic(text,ts),coverage(text,ts,r.bank),
                             [features(text,t,r.lang) for t in ts],extra]).astype(np.float32)
        x=np.column_stack([x,np.pad(row,((0,1),(0,0)))])
        base=evaluate(self.independent,x)
        pair=margin(x,base,self.penalties)
        z=base
        if self.mix:
            full=np.column_stack([x,np.pad(near,((0,1),(0,0)))])
            relative=evaluate(self.contrast,full)
            z=(1.-self.mix)*base+self.mix*relative
        result=margin(x,z,self.penalties)
        return pair,float(base[-1]),result,float(z[-1]),active,q

    def scores(self,text):
        pair,null,_,_,active,q=self.inspect(text)
        return pair,null,active,q

    def select(self,text,method=None,*,trace=None):
        pair,raw_null,scores,null,active,q=self.inspect(text)
        order=np.argsort(-scores,kind="stable")
        j=int(order[0])
        tied=len(order)>1 and scores[j]==scores[order[1]]
        ok=active and not tied and scores[j]>=self.threshold
        if trace is not None:
            reason="filtered" if not active else "tie" if tied else "selected" if ok else "no_call"
            trace.update(query=q,threshold=self.threshold,reason=reason,no_call_score=null,
                         pair_null=raw_null,contrast_weight=self.mix,
                         candidates=[dict(name=self.names[i],score=float(scores[i]),
                                          independent=float(pair[i])) for i in order[:3]])
        return j+1 if ok else 0


class Engine(Base):
    def __init__(self,mode="strict"):
        super().__init__()
        if mode not in MODES+CONTROLS:
            raise ValueError(mode)
        self.mode=mode
        self.model={}

    def open(self,lang,tools):
        session=super().open(lang,tools)
        primary=self.mode in MODES
        if lang not in self.model:
            path=(ROOT/f"{lang}.npz" if primary else ROOT.parent/"ablation20"/f"{lang}-{self.mode}.npz")
            with np.load(path,allow_pickle=False) as archive:
                self.model[lang]=dict(archive)
        cfg=self.model[lang]
        if str(cfg["lang"])!=lang:
            raise ValueError("Incompatible verifier")
        session.selector=Selector(session.selector.router,session.tools,cfg,self.mode if primary else "strict")
        session.resolve=resolve
        return session
