"""Token-level support for the differences between confusable descriptions."""
from functools import lru_cache
import numpy as np
from benchmarks.alignment20 import tokens,descriptor,affinity
from benchmarks.evidence22 import qualifiers
from benchmarks.polarity14 import _concept
from benchmarks.coverage18 import IGNORE
from toodles.data import words


@lru_cache(maxsize=16384)
def document(d,lang):
    return tokens(d[0],lang),tokens(d[1],lang)


@lru_cache(maxsize=65536)
def mapping(q,b,lang):
    return tuple(max((affinity(w,v,lang) for v in b),default=0.) for w in q)


def strong(w):
    # Content words and predicates carry more weight than auxiliary verbs.
    return .28 if w[3]==3 else .65 if w[3]==2 else 1.


@lru_cache(maxsize=65536)
def schema_pair(a,b,lang):
    x,u=document(a,lang)
    y,v=document(b,lang)
    p=x+u
    t=y+v
    f=mapping(p,t,lang)
    g=mapping(t,p,lang)
    def mean(s):
        return sum(s)/max(1,len(s))
    match=min(mean(f),mean(g))
    same_args=a[2:]==b[2:]
    common=sum(k>.77 for k in f)
    overlap=sum(strong(w)*k for w,k in zip(p,f))/max(.01,sum(map(strong,p)))
    return (p,t,f,g,match,overlap,same_args,common,len(x),len(y))


def side(desc,peer,shared,query,lang):
    match=mapping(desc,query,lang)
    # Words left unexplained by the alternative, including a different argument label.
    diff=[i for i,v in enumerate(shared) if v<.7]
    strong_diff=[i for i in diff if desc[i][3]!=3]
    scores=[match[i]*strong(desc[i]) for i in strong_diff]
    shared_match=[match[i] for i,v in enumerate(shared) if v>=.7]
    first=strong_diff[0] if strong_diff else -1
    last=strong_diff[-1] if strong_diff else -1
    return (sum(v>=.72 for v in scores),max(scores,default=0.),sum(scores)/max(1,len(scores)),
            sum(v>.7 for v in shared_match),max(shared_match,default=0.),
            match[first] if first>=0 else 0.,match[last] if last>=0 else 0.,
            sum(1 for i in strong_diff if match[i]<.5),len(strong_diff),
            sum(1 for i in diff if i<len(peer) and match[i]>=.77))


def compare(q,a,b,lang):
    p,t,f,g,sim,overlap,same,shared,n,m=schema_pair(a,b,lang)
    u=side(p,p[:n],f,q,lang)
    v=side(t,t[:m],g,q,lang)
    x=mapping(q,p,lang)
    y=mapping(q,t,lang)
    gains=[(r-s)*strong(w) for w,r,s in zip(q,x,y)]
    surplus=sorted([strong(w)*(1.-max(r,s)) for w,r,s in zip(q,x,y)],reverse=True)[a[2]:]
    own=max(gains,default=0.)
    other=-min(gains,default=0.)
    evidence=sum(min(r,s)*strong(w) for w,r,s in zip(q,x,y))
    confidence=evidence+max(0.,2*sim-.8)+.3*same
    delta=sum(gains)
    return (confidence,*u,*v,sim,overlap,same,shared,own,other,delta,evidence,sum(surplus),
            max(surplus,default=0.),sum(k>.45 for k in gains),sum(k<-.45 for k in gains),
            u[0]-v[0],u[1]-v[1],u[2]-v[2],u[7]-v[7],u[9]-v[9],
            sim*(u[1]-v[1]),confidence*delta,confidence*(own-other),confidence*own,
            confidence*other,confidence*sum(surplus),confidence*(u[0]-v[0]),
            min(sim,evidence),min(sim,u[1]),min(sim,v[1]))


def features(text,tools,lang):
    q=tokens(text,lang)
    ds=[descriptor(t) for t in tools]
    values=[]
    for i,d in enumerate(ds):
        # Weight lexical and semantic proximity. Exclude the item itself.
        def rank(other):
            a=schema_pair(d,other,lang)
            ev=sum(min(x,y) for x,y in zip(mapping(q,a[0],lang),mapping(q,a[1],lang)))
            return ev+2.*a[4]+.35*a[6]
        others=[c for j,c in enumerate(ds) if i!=j]
        other=max(others,key=lambda e:(rank(e),e)) if others else d
        values.append(compare(q,d,other,lang))
    return np.array(values,np.float32)

