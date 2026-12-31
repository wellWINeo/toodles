"""Score a single request against any number of independent schema descriptions."""
import numpy as np
from benchmarks.guard14 import align,encode,schema
from benchmarks.polarity14 import features as polarity, _parse
from benchmarks.risk14 import flags
from benchmarks.scope15 import costs, CANCEL
from toodles.compact11 import recurrent,DEFAULT
from toodles.compact12 import bind
from toodles.fields12 import Engine as Base

ROOT=DEFAULT.parent/"pair16"


def query(text,lang):
    from benchmarks.guard14 import eligible
    q=eligible(text,lang)
    cancelled=CANCEL.search(text)
    return q or text, bool(q and not cancelled)


def physical(x,router):
    """Use only the candidate's own hidden state, including in the shared cell."""
    return [float(recurrent(x[None,:],w,router.config[key])[0])
            for w,key in ((router.w,"depth"),(router.early,"draft_depth"))]


class Encoder:
    def __init__(self,router,tools):
        self.router=router
        self.tools=tools
        self.menu=bind(router,tools)
        self.schemas=[schema(router.bank,t) for t in tools]

    def encode(self,text):
        r=self.router
        q,active=query(text,r.lang)
        row=self.menu.features(q)
        x=np.zeros((len(row)+1,212),np.float32)
        pairs=x[:-1]
        pairs[:,1:3]=[physical(a,r) for a in row]
        pairs[:,3:39]=row[:,:36]
        pairs[:,39:57]=row[:,61:]
        a=encode(r.bank,q)
        pairs[:,76:136]=[align(a,short,r.lang,n)+align(a,full,r.lang,n) for short,full,n in self.schemas]
        pairs[:,136:183]=[polarity(q,t,r.lang) for t in self.tools]
        pairs[:,183:211]=[flags(q,t) for t in self.tools]
        pairs[:,211]=costs(q,self.tools)
        # One explicit trainable rejection candidate, even for a singleton.
        # The null representation has no access to the menu or its size.
        parsed=_parse(text)
        x[-1,0]=1.
        x[-1,57:76]=[not active,*parsed.flags,len(parsed.actions),len(parsed.objects),
                      len(parsed.attributes),len(parsed.units),parsed.numbers,len(text.split()),
                      bool(parsed.actions),len(q.split()),text!=q]
        return x,active,q


def score(x,raw,p,s,u):
    pair=raw[...,:-1]-raw[...,[-1]]
    for penalty,col in ((p,183),(s,211),(u,212)):
        pair-=penalty*x[...,:-1,col].astype(float)
    return pair


class Selector:
    def __init__(self,router,tools,model,cut,fixed):
        self.encoder=Encoder(router,tools)
        self.names=[t["name"] for t in tools]
        self.model=model
        self.threshold=cut
        self.fixed=fixed

    def scores(self,text):
        from benchmarks.guard14 import evaluate
        from benchmarks.semantics16 import semantic
        x,active,q=self.encoder.encode(text)
        raw=evaluate(self.model,x)
        if self.fixed:
            raw[-1]=0.
        # Only the scalar prior on incompatible attributes needs the extra column.
        terms=semantic(text,self.encoder.tools)
        x=np.column_stack([x,np.r_[terms[:,0],0.]])
        p,s,u=map(float,self.model["penalties"])
        return score(x,raw,p,s,u),float(raw[-1]),active,q

    def select(self,text,method=None,*,trace=None):
        scores,null,active,q=self.scores(text)
        order=np.argsort(-scores,kind="stable")
        j=int(order[0])
        tied=len(order)>1 and scores[j]==scores[order[1]]
        ok=active and not tied and scores[j]>=self.threshold
        if trace is not None:
            reason="filtered" if not active else "tie" if tied else "selected" if ok else "no_call"
            trace.update(query=q,threshold=self.threshold,reason=reason,no_call_score=null,
                         candidates=[dict(name=self.names[i],score=float(scores[i])) for i in order[:3]])
        return j+1 if ok else 0


CONTROLS={"binary":"full-binary","fixed":"full-fixed","explicit":"full-explicit","noaux":"no-aux"}
MODES=("strict","pool","recall","robust","cautious","raw")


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
        from benchmarks.slots16 import resolve
        session=super().open(lang,tools)
        if lang not in self.model:
            prefix=CONTROLS.get(self.mode)
            stem=lang if not prefix else f"{lang}-{prefix}"
            folder=self.folder if not prefix else self.folder.parent/"ablation16"
            with np.load(folder/f"{stem}.npz",allow_pickle=False) as f:
                self.model[lang]=dict(f)
        config=self.model[lang]
        if str(config["lang"])!=lang:
            raise ValueError("Wrong language for verifier")
        cut=float(config["strict" if self.mode in CONTROLS else self.mode])
        session.selector=Selector(session.selector.router,session.tools,config,cut,self.mode in ("binary","fixed"))
        session.resolve=resolve
        return session
