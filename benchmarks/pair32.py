"""Combine the frozen verifier with menu-independent evidence for the action."""
import numpy as np
from benchmarks import actions32,pair30,slots32
from benchmarks.guard14 import evaluate

ROOT=pair30.ROOT.parent/"choice32"
MODES=("strict","pool","cautious","robust","balanced","raw")
CONTROLS=("old","plain","mined","matched","focus","binary","disabled","samecut","oldslots")


class Selector(pair30.Selector):
    def __init__(self,prior,params,mode):
        self.__dict__.update(vars(prior))
        self.wide=len(self.names)>=5
        if self.wide:
            self.threshold=float(params[mode])
        self.action={k[2:]:v for k,v in params.items() if k.startswith("h_")}
        self.factor=float(params["scale"])
        self.support=float(params["support"])
        self.binary=str(params["tag"])=="binary"

    def inspect(self,text):
        pair,raw_null,score,null,active,q=super().inspect(text)
        if self.wide and self.factor:
            x=np.array([actions32.features(text,t,self.router.lang)
                        for t in self.encoder.tools],np.float32)
            a=evaluate(self.action,x)
            if self.binary:
                a=np.where(a>=0,1.,-1.)
            score=score+self.factor*(np.minimum(a,0.)+self.support*np.maximum(a,0.))
        return pair,raw_null,score,null,active,q


class Engine(pair30.Engine):
    def __init__(self,mode="strict"):
        super().__init__()
        if mode not in MODES+CONTROLS:
            raise ValueError(mode)
        self.variant=mode
        self.extras={}

    def open(self,lang,tools):
        session=super().open(lang,tools)
        primary=self.variant in MODES
        if lang not in self.extras:
            path=(ROOT/f"{lang}.npz" if primary else ROOT.parent/"ablation32"/f"{lang}-{self.variant}.npz")
            with np.load(path,allow_pickle=False) as m:
                if str(m["lang"])!=lang:
                    raise ValueError("Incompatible verifier")
                self.extras[lang]=dict(m)
        session.selector=Selector(session.selector,self.extras[lang],self.variant if primary else "strict")
        if self.variant!='oldslots':
            session.resolve=slots32.resolve
        return session
