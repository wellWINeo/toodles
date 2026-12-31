"""Cross-fit score adjustment on development catalogs."""
import numpy as np
from benchmarks.fit28 import TAGS,CACHE
from benchmarks.fit14 import measure,stats
from benchmarks.cal26 import cut,profile
from benchmarks.pair28 import score


def trials(d,expert,key):
    f=d["fold"]
    for scale in ((0.,) if key=="raw26" else (.2,.4,.7,1.)):
        for high in (.8,1.,1.3):
            for extra in ((0.,.5,1.) if scale else (0.,)):
                for guard in (0.,.25,.5):
                    z=score(d["base"],d["solo"],expert,scale,high,extra,guard)
                    v=measure(d,z)
                    t=max(cut(v,f>=18,63),cut(v,f>=24,17))
                    by=[stats(v,t,f==i) for i in range(18,26)]
                    recent=stats(v,t,f>=18)
                    total=(recent["hits"]+.35*stats(v,t,f>=24)["hits"]+.2*stats(v,t,f<18)["hits"]
                           +.45*min(r["hits"] for r in by)-2*sum(max(0,r["false"]-11) for r in by))
                    yield dict(tag=key,scale=scale,high=high,extra=extra,guard=guard,utility=round(total,4),threshold=t,
                               by=[(r["hits"],r["false"]) for r in by],hits=recent["hits"],false=recent["false"],v=v)


def all_profiles(lang):
    d=dict(np.load(CACHE/f"trial-{lang}.npz"))
    f=d["fold"]
    out={}
    for k in ("raw26",*TAGS):
        z=d[k] if k in d else np.zeros_like(d["base"])
        top=max(trials(d,z,k),key=lambda r:r["utility"])
        v=top.pop("v")
        balanced=top.pop("threshold")
        strict=max(balanced,cut(v,f>=18,54),max(cut(v,f==j,11) for j in range(18,26)))
        cuts=dict(strict=strict,pool=cut(v,f>=18,89),cautious=max(strict,cut(v,f>=18,43)),
                  balanced=balanced,latest=cut(v,f>=24,22),raw=0.)
        out[k]=dict(**top,**{name:profile(d,v,t) for name,t in cuts.items()})
    return out


if __name__=="__main__":
    for lang in ("en","ru"):
        for k,r in all_profiles(lang).items():
            print(lang,k,r["utility"],r["scale"],r["high"],r["extra"],r["guard"],
                  round(r["strict"]["cut"],2),r["hits"],r["false"],r["by"][-2:])

