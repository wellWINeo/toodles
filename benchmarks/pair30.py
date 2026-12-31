"""Use a verifier trained on mixed-size menus when the catalog has few alternatives."""
import numpy as np
from benchmarks import pair26,pair28,scope30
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

ROOT=pair26.ROOT.parent/"choice30"
MODES=("strict","pool","cautious","robust","latest","raw")
CONTROLS=("fixed","nested","hard","scope","sparse","nofilter","without","retain")


def columns(x,near,diff,flags,local,topic):
    shape=np.stack([local,topic,gap(local),gap(topic),np.minimum(local,topic),
                    local-topic,local+topic],axis=-1).astype(np.float32)
    return np.concatenate([shape,near,diff,flags,x[...,1:57],x[...,76:]],axis=-1)


class Selector(pair28.Selector):
    def __init__(self,router,tools,cfg,m,extra,mode):
        super().__init__(router,tools,cfg,m,"strict")
        self.head={k[2:]:v for k,v in extra.items() if k.startswith("h_")}
        self.enabled=bool(extra["enabled"])
        self.use_floor=bool(extra["floor"])
        self.aux=float(extra["weight"])
        n=len(tools)
        self.small=1<n<=4 and not bool(extra["without"])
        if self.small:
            self.threshold=float(extra[("two_" if n==2 else "four_")+mode])
        elif n>1:
            self.threshold=float(extra[mode])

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
            scale,high,extra,guard=self.params
            result=pair28.score(result-self.cutoff,pair-self.single,expert,scale,
                                high if self.use_floor else 100.,extra,guard)
            if self.small or self.aux:
                u=columns(x[:-1,:370],near,diff,flags,pair-self.single,expert)
                check=evaluate(self.head,u)
                result=check if self.small else (1.-self.aux)*result+self.aux*(check-2.)
        if self.enabled:
            active=active and not scope30.WITHDRAW.search(text)
            result=result-np.array([scope30.penalty(text,t["description"].casefold()) for t in ts])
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
            path=(ROOT/f"{lang}.npz" if primary else ROOT.parent/"ablation30"/f"{lang}-{self.mode}.npz")
            def read(file):
                with np.load(file,allow_pickle=False) as archive:
                    return dict(archive)
            self.model[lang]=(read(pair26.ROOT/f"{lang}.npz"),read(pair28.ROOT/f"{lang}.npz"),read(path))
        cfg,m,extra=self.model[lang]
        if any(str(config["lang"])!=lang for config in (cfg,m,extra)):
            raise ValueError("Incompatible verifier")
        session.selector=Selector(session.selector.router,session.tools,cfg,m,extra,self.mode if primary else "strict")
        session.resolve=resolve
        return session
