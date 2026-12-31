"""Agreement-calibrated router. Share the encoder, decoder and candidate representation."""
import numpy as np
from benchmarks import pair20
from benchmarks.guard14 import evaluate
from benchmarks.semantics16 import semantic
from benchmarks.coverage18 import coverage
from benchmarks.contrast18 import features
from benchmarks.alignment20 import align,LATE_CANCEL
from benchmarks.evidence22 import qualifiers,inputs,ABORT
from benchmarks.pair18 import margin
from benchmarks.slots22 import resolve
from benchmarks.shrink20 import Engine as Base
from toodles.compact12 import input_features

ROOT=pair20.ROOT.parent/"choice22"
MODES=("strict","pool","cautious","robust","broad","raw")
CONTROLS=("blend","scores","intent","verify","full","focus","average")


def score(a,b,base,weight,mix,bad,penalty):
    value=(1.-weight)*b+weight*a
    return (1.-mix)*value+mix*base-penalty*bad


def penalties(flags):
    return flags[...,0].astype(float)+.65*flags[...,3]+.5*flags[...,1]


def pooled(x,r):
    # The display name channel was deliberately bound to the description in 12.1.
    b=x[...,3:39]
    y=np.concatenate((b,b[...,:18],b[...,21:22],b[...,25:31],x[...,39:57]),axis=-1)
    old=x[:,:211].copy()
    old[:,1:76]=input_features(y,r)
    return old


class Selector(pair20.Selector):
    def __init__(self,router,tools,cfg,m,mode):
        super().__init__(router,tools,cfg,"strict")
        self.single=float(cfg["single_strict"])
        self.cutoff=float(cfg["strict"])
        self.weight,self.alpha,self.penalty=map(float,(m["weight"],m["mix"],m["penalty"]))
        def branch(prefix):
            return {k[len(prefix):]:v for k,v in m.items() if k.startswith(prefix)}
        self.prior=[branch("orig_"),branch("aug_"),branch("solo_")]
        self.head=[branch(f"h{i}_") for i in range(int(m["n"]))]
        self.balance,self.p,self.s,self.cut15,self.solo15=map(float,(m["balance"],m["p"],m["s"],m["cut15"],m["solo15"]))
        self.threshold=float(m[mode]) if len(tools)>1 else 0.

    def inspect(self,text):
        r=self.router
        ts=self.encoder.tools
        x,active,q=self.encoder.encode(text)
        active=active and not (LATE_CANCEL.search(text) or ABORT.search(text))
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
        value=margin(x,z,self.penalties)-self.cutoff
        single=pair-self.single
        old=pooled(x[:-1],r)
        cost=self.p*old[:,183].astype(float)+self.s*x[:-1,211]
        if len(ts)==1:
            past=evaluate(self.prior[2],old)-cost-self.solo15
            result=.55*single+.45*past
        else:
            past=(1.-self.balance)*evaluate(self.prior[0],old)+self.balance*evaluate(self.prior[1],old)-cost-self.cut15
            flags=qualifiers(text,ts)
            u=inputs(past,value,single,x[:-1],near,old[:,57:76],flags)
            raw=sum(evaluate(model,u) for model in self.head)/len(self.head) if self.head else 0.
            result=score(past,value,raw,self.weight,self.alpha,penalties(flags),self.penalty)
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
            path=(ROOT/f"{lang}.npz" if primary else ROOT.parent/"ablation22"/f"{lang}-{self.mode}.npz")
            with np.load(path,allow_pickle=False) as archive,np.load(pair20.ROOT/f"{lang}.npz") as base:
                self.model[lang]=dict(base),dict(archive)
        cfg,m=self.model[lang]
        if str(cfg["lang"])!=lang or str(m["lang"])!=lang:
            raise ValueError("Incompatible verifier")
        session.selector=Selector(session.selector.router,session.tools,cfg,m,self.mode if primary else "strict")
        session.resolve=resolve
        return session

