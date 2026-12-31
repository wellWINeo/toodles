"""Combine the frozen verifier with menu-independent evidence for the action."""
import numpy as np
from benchmarks import roles34,pair30,slots32
from benchmarks.guard14 import evaluate

ROOT=pair30.ROOT.parent/"choice34"
MODES=("strict","pool","cautious","robust","balanced","raw")
CONTROLS=("old","plain","mined","matched","roles","target","positive","disabled","samecut","oldslots","nofloor")


class Selector(pair30.Selector):
    def __init__(self,prior,params,mode):
        self.__dict__.update(vars(prior))
        self.wide=len(self.names)>=5
        self.release=float(params["strict"])
        self.prior_cut=prior.threshold
        self.fallback=bool(params["fallback"])
        if self.wide:
            self.isolated=np.array(roles34.proximity(self.encoder.tools,self.router.lang))<.33
            self.threshold=float(params[mode])
        self.action={k[2:]:v for k,v in params.items() if k.startswith("h_")}
        self.factor=float(params["scale"])
        self.support=float(params["support"])

    def inspect(self,text):
        pair,raw_null,score,null,active,q=super().inspect(text)
        if self.wide and self.factor:
            x=np.array([roles34.features(text,t,self.router.lang)
                        for t in self.encoder.tools],np.float32)
            a=evaluate(self.action,x)
            original=score
            score=score+self.factor*(np.minimum(a,0.)+self.support*np.maximum(a,0.))
            if self.fallback:
                strong=self.isolated & (pair>=self.single+1.)
                score=np.where(strong,np.maximum(score,original-self.prior_cut+self.release),score)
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
            path=(ROOT/f"{lang}.npz" if primary else ROOT.parent/"ablation34"/f"{lang}-{self.variant}.npz")
            with np.load(path,allow_pickle=False) as m:
                if str(m["lang"])!=lang:
                    raise ValueError("Incompatible verifier")
                self.extras[lang]=dict(m)
        session.selector=Selector(session.selector,self.extras[lang],self.variant if primary else "strict")
        if self.variant!='oldslots':
            session.resolve=slots32.resolve
        return session
