"""Independent pair scorer followed by a verifier trained on mined competitors."""
import numpy as np
from benchmarks import pair20
from benchmarks.guard14 import evaluate
from benchmarks.semantics16 import semantic
from benchmarks.coverage18 import coverage
from benchmarks.contrast18 import features
from benchmarks.alignment20 import align,LATE_CANCEL
from benchmarks.evidence22 import qualifiers,ABORT
from benchmarks.pair18 import margin
from benchmarks.slots22 import resolve
from benchmarks.shrink20 import Engine as Base
from benchmarks.pair22 import penalties
from benchmarks.pair24 import evidence
from benchmarks import difference24,facets24

ROOT=pair20.ROOT.parent/"choice26"
MODES=("strict","pool","cautious","robust","latest","raw")
CONTROLS=("local","plain","hard","random","close","reject","noaux","properties","nofacets")


def adjust(x,raw,flags,side,diff,coefficients):
    a,b,c,d,e=map(float,coefficients)
    score=margin(x,raw,(a,a,b,0.,0.))-c*penalties(flags)-d*side[...,0]
    if e and diff is not None:
        score+=e*evidence(diff)
    return score


class Selector(pair20.Selector):
    def __init__(self,router,tools,cfg,mode):
        super().__init__(router,tools,cfg,mode)
        self.checks=[]
        if self.mix:
            for i,tag in enumerate(cfg["tags"]):
                prefix=f"h{i}_"
                branch={k[len(prefix):]:v for k,v in cfg.items() if k.startswith(prefix)}
                self.checks.append((float(cfg["weights"][i]),tag=="properties",branch))
        self.local_penalty=cfg["local_penalty"]

    def inspect(self,text):
        r=self.router
        ts=self.encoder.tools
        x,active,q=self.encoder.encode(text)
        active=active and not (LATE_CANCEL.search(text) or ABORT.search(text))
        extra,near,_=align(text,ts,r.lang)
        row=np.column_stack([semantic(text,ts),coverage(text,ts,r.bank),
                             [features(text,t,r.lang) for t in ts],extra]).astype(np.float32)
        flags=qualifiers(text,ts)
        side=np.asarray([facets24.features(text,t,r.lang) for t in ts],np.float32)
        def pad(a):
            return np.pad(a,((0,1),(0,0)))
        x=np.column_stack([x,pad(row),pad(flags)])
        base=evaluate(self.independent,x)
        pair=adjust(x,base,flags,side,None,self.local_penalty)
        z=base
        result=pair
        if self.mix:
            diff=difference24.features(text,ts,r.lang)
            full=np.column_stack([x,pad(near),pad(diff)])
            z=(1.-self.mix)*base
            for weight,props,head in self.checks:
                y=np.column_stack([full,pad(side)]) if props else full
                z+=weight*evaluate(head,y)
            result=adjust(x,z,flags,side,diff,self.penalties)
        return pair,float(base[-1]),result,float(z[-1]),active,q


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
            path=(ROOT/f"{lang}.npz" if primary else ROOT.parent/"ablation26"/f"{lang}-{self.mode}.npz")
            with np.load(path,allow_pickle=False) as archive:
                self.model[lang]=dict(archive)
        cfg=self.model[lang]
        if str(cfg["lang"])!=lang:
            raise ValueError("Incompatible verifier")
        session.selector=Selector(session.selector.router,session.tools,cfg,self.mode if primary else "strict")
        session.resolve=resolve
        return session
