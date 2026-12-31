"""Check whether a supported topic is being used for an unsupported action."""
import numpy as np
from benchmarks import pair26
from benchmarks.guard14 import evaluate
from benchmarks.semantics16 import semantic
from benchmarks.coverage18 import coverage
from benchmarks.contrast18 import features
from benchmarks.alignment20 import align,LATE_CANCEL
from benchmarks.evidence22 import qualifiers,ABORT
from benchmarks.pair26 import adjust
from benchmarks.evidence22 import gap
from benchmarks.slots22 import resolve
from benchmarks.shrink20 import Engine as Base
from benchmarks import difference24,facets24

ROOT=pair26.ROOT.parent/"choice28"
MODES=("strict","pool","cautious","balanced","latest","raw")
CONTROLS=("topic","paired","selective","context","mixed","raw26","noexpert","nofloor")


def score(base,solo,expert,scale,high,extra,guard):
    unique=(gap(solo)>=5.) & (solo>=high) & (base>=-2.)
    positive=np.clip(expert,0.,1.)
    negative=np.minimum(expert,0.)
    value=base+scale*(negative+extra*positive)-guard*np.maximum(0.,-solo-.75)
    # When all alternatives have weak evidence, retain a strong local choice.
    return np.where(unique,np.maximum(value,solo-.35+np.minimum(expert+.75,0.)),value)


class Selector(pair26.Selector):
    def __init__(self,router,tools,cfg,m,mode):
        super().__init__(router,tools,cfg,"strict")
        self.single=float(cfg["single_strict"])
        self.cutoff=float(cfg["strict"])
        self.threshold=float(m[mode]) if len(tools)>1 else self.single
        self.expert={k[2:]:v for k,v in m.items() if k.startswith("h_")}
        self.params=tuple(float(m[k]) for k in ("scale","high","extra","guard"))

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
            expert=evaluate(self.expert,full[:-1]) if self.expert else np.zeros(len(ts))
            result=score(result-self.cutoff,pair-self.single,expert,*self.params)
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
            path=(ROOT/f"{lang}.npz" if primary else ROOT.parent/"ablation28"/f"{lang}-{self.mode}.npz")
            with np.load(path,allow_pickle=False) as archive,np.load(pair26.ROOT/f"{lang}.npz") as base:
                self.model[lang]=dict(base),dict(archive)
        cfg,m=self.model[lang]
        if str(cfg["lang"])!=lang or str(m["lang"])!=lang:
            raise ValueError("Incompatible verifier")
        session.selector=Selector(session.selector.router,session.tools,cfg,m,self.mode if primary else "strict")
        session.resolve=resolve
        return session
