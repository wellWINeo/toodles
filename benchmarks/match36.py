"""Measure support for one schema from optional examples, independently of other tools."""
from functools import lru_cache

from benchmarks.alignment20 import affinity,term,STOP
from toodles.data import words


DROP=(STOP | set("""my this please could today want need give hey just would let do you can here
давай нужно хочу мне мои мой этого меня ты пожалуйста сейчас плиз можно хотел этой""".split()))-{
    "on","off","not","out","up","down","без","не","все","all"}


@lru_cache(maxsize=16384)
def tokens(q,lang):
    return tuple(term('0' if t.isdigit() else t,lang) for t in words(q)
                 if t not in DROP and (t.isdigit() or len(t)>1))[:24]


@lru_cache(maxsize=131072)
def similarity(q,e,lang):
    a=tokens(q,lang)
    b=tokens(e,lang)
    if not a or not b:
        return (0.,)*12
    grid=tuple(tuple(affinity(x,y,lang) for y in b) for x in a)
    left=[max(row) for row in grid]
    right=[max(col) for col in zip(*grid)]
    la,lb=sum(left)/len(left),sum(right)/len(right)
    i,j=sum(v>=.72 for v in left),sum(v>=.72 for v in right)
    k=min(i,j)
    # Anchor-based coverage plus in-order matching with a single free value.
    prev=[0]*(len(b)+1)
    for row in grid:
        cur=[0]
        for col,w in enumerate(row):
            cur.append(max(cur[-1],prev[col+1],prev[col]+int(w>=.72)))
        prev=cur
    n,m=len(a),len(b)
    return (2*la*lb/max(.001,la+lb),la,lb,2*k/(n+m),2*prev[-1]/(n+m),k,grid[0][0],
            min(left),min(right),left[0],right[0],max(0,k-1)/max(1,max(n,m)-1))


def summarize(q,examples,lang):
    scores=sorted((similarity(q,e,lang) for e in examples),reverse=True)
    if not scores:
        return (0.,)*48
    columns=list(zip(*scores))
    return (*scores[0],*scores[min(1,len(scores)-1)],*map(max,columns),
            *(sum(v)/len(v) for v in columns))


def match(q,yes,no,lang):
    a=summarize(q,yes,lang)
    b=summarize(q,no,lang)
    return (*a,*b,*(x-y for x,y in zip(a,b)))
