"""Separate diagnostic on submenus of existing commands; never replace the frozen point."""
from random import Random
from pathlib import Path
import numpy as np
from benchmarks import fit28, dev26, pair28
from benchmarks.fit14 import measure, stats
from benchmarks.cal26 import cut
from benchmarks.compare8 import save


def submenus(source,lang,n):
    rng=Random(3020)
    names=[t["name"] for t in source.catalog(lang)]
    for row in source.cases(lang):
        # Keep the annotated topic for hard negatives; if missing, keep the closest rival.
        tools=row["tools"]
        target=row["target"]
        if row["group"]=="missing":
            target=names[names.index(target)^1]
        keep=next((i for i,t in enumerate(tools) if t["name"]==target),None)
        ids=[i for i in range(len(tools)) if i!=keep]
        chosen=(rng.sample(ids,n-1)+[keep] if keep is not None else rng.sample(ids,n))
        rng.shuffle(chosen)
        yield dict(row,tools=[tools[i] for i in chosen]),chosen


def calibrate(lang,n):
    d=dict(np.load(fit28.CACHE/f"trial-{lang}.npz"))
    rows=[r for src in dev26.DEV.values() for _,r in submenus(src,lang,n)]
    ids=np.array(rows)
    take=np.arange(len(ids))[:,None],ids
    truth=(ids==d["y"][:,None])
    d["y"]=np.where(truth.any(1),truth.argmax(1),-1)
    for k in ("hits","valid","solo","topic"):
        d[k]=d[k][take]
    profiles=[]
    for weight in (0.,.25,.5,.75,1.,1.5,2.):
        v=measure(d,d["solo"]+weight*d["topic"])
        threshold=max(cut(v,d["fold"]>=18,70),cut(v,d["fold"]>=24,19))
        scores=stats(v,threshold,d["fold"]>=18)
        profiles.append(dict(weight=weight,cut=threshold,**scores))
    return max(profiles,key=lambda x:x["hits"])


class Selector:
    def __init__(self,prior,params):
        self.prior=prior
        self.params=params
        self.threshold=params["cut"]

    def select(self,text,method=None,*,trace=None):
        # The topic expert uses only the first 431 local columns, including at inference.
        from benchmarks.guard14 import evaluate
        from benchmarks.semantics16 import semantic
        from benchmarks.coverage18 import coverage
        from benchmarks.contrast18 import features
        from benchmarks.alignment20 import align,LATE_CANCEL
        from benchmarks.evidence22 import qualifiers,ABORT
        from benchmarks import facets24
        from benchmarks.pair26 import adjust
        s=self.prior
        r=s.router
        ts=s.encoder.tools
        x,active,q=s.encoder.encode(text)
        if not active or LATE_CANCEL.search(text) or ABORT.search(text):
            return 0
        extra=align(text,ts,r.lang)[0]
        flags=qualifiers(text,ts)
        side=np.asarray([facets24.features(text,t,r.lang) for t in ts],np.float32)
        row=np.column_stack([semantic(text,ts),coverage(text,ts,r.bank),
                             [features(text,t,r.lang) for t in ts],extra,flags]).astype(np.float32)
        x=np.column_stack([x,np.pad(row,((0,1),(0,0)))])
        base=evaluate(s.independent,x)
        pair=adjust(x,base,flags,side,None,s.local_penalty)-s.single
        assert np.max(s.expert["cols"])<x.shape[1]
        value=pair+self.params["weight"]*evaluate(s.expert,x[:-1])
        j=int(np.argmax(value))
        return j+1 if value[j]>=self.threshold and (value==value[j]).sum()==1 else 0


class Engine(pair28.Engine):
    def __init__(self,params):
        super().__init__()
        self.params=params

    def open(self,lang,tools):
        session=super().open(lang,tools)
        session.selector=Selector(session.selector,self.params)
        return session


if __name__=="__main__":
    config={l:{n:calibrate(l,n) for n in (1,2,4,8)} for l in ("en","ru")}
    save(fit28.OUT/"small-dev.json",config)
    print(config)

