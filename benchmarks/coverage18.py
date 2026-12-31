"""Agreement between informative words in a request and one schema only."""
from functools import lru_cache
import numpy as np
from benchmarks.guard14 import FILLER,lexical
from benchmarks.polarity14 import _concept,_ACTIONS,_MEASURES,_NUM,_SKIP,_FILLER
from toodles.compact11 import stem
from toodles.data import words

IGNORE=FILLER|_SKIP|set("""
one two given specific number numbers amount additional several active selected specified single
name named particular any maybe here well must something then else current most being using
system application want thanks tell let could like possible someone another other instead
один два эту сейчас указанного текущую тоже ровно какой сколько именно новый мне хочу несколько
определенной текущий выбранную сделать пожалуйста прямо данный заданного название конкретный
""".split())


@lru_cache(maxsize=16384)
def signature(text,bank):
    lang=bank.lang
    out=[]
    for i,w in enumerate(words(text)):
        if len(w)<2 or w in IGNORE or _FILLER.match(w) or _NUM.fullmatch(w):
            continue
        c=_concept(w)
        root=stem(w,lang)
        kind=bank.concepts.get(w,bank.inflected.get(root,0))
        action=c in _ACTIONS or kind>0
        unit=c in _MEASURES
        rare=w not in bank.vector and root not in bank.roots and not kind
        weight=(1+.38*rare+.06*min(len(w),10))*(.8 if action else .45 if unit else 1.)
        out.append((w,c,kind,action,unit,rare,weight,i))
    return out


def agreement(q,d,free,lang):
    def compare(a,b):
        if a[1]==b[1] or a[2] and a[2]==b[2]:
            return 1.
        if a[2]>0 and b[2]>0:
            return 0.
        return lexical(a[0],b[0],lang)
    def evidence(a,b):
        return [max((compare(w,p) for p in b),default=0.) for w in a]
    left,right=evidence(q,d),evidence(d,q)
    def stats(x,w,slots):
        miss=[i for i,t in enumerate(x) if t<.7]
        spare=sorted(miss,key=lambda i:-w[i][6])[:slots]
        extra=[i for i in miss if i not in spare]
        weight=sum(t[6] for i,t in enumerate(w) if i not in spare)
        unseen=sum(w[i][6] for i in extra)
        nouns=[i for i,t in enumerate(w) if not t[3] and not t[4] and i not in spare]
        return [unseen,unseen/max(1.,weight),len(extra),sum(w[i][5] for i in extra),
                sum(not w[i][3] and not w[i][4] for i in extra),sum(w[i][3] for i in extra),
                sum(t[6] for i,t in enumerate(w) if x[i]>=.7),
                sum(t[5] for i,t in enumerate(w) if x[i]>=.7),
                x[nouns[0]] if nouns else -1,x[nouns[-1]] if nouns else -1,
                sum(x[i]>=.7 for i in nouns),len(nouns)]
    a,b=stats(left,q,free),stats(right,d,0)
    # A novel word in a string field can be an argument. Never count that
    # allowance against the description.
    cost=.45*min(a[4],2)+.4*min(a[5],1)+.5*min(a[3],b[3],1)+.6*bool(a[11] and b[11] and not a[10])
    return [cost,*a,*b,min(a[3],b[3]),min(a[4],b[4]),max(a[1],b[1]),
            min(a[1],b[1]),a[11]-b[11]]


def coverage(text,tools,bank):
    q=signature(text,bank)
    out=[]
    for t in tools:
        d=signature(t["description"],bank)
        props=list(t["parameters"]["properties"].values())
        free=sum(p["type"]=="string" for p in props)
        fields=" ".join(sorted(p["description"] for p in props))
        out.append(agreement(q,d+signature(fields,bank),free,bank.lang))
    return np.array(out,np.float32)

