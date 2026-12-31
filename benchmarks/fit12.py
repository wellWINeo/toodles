"""Leave each complete development catalog out, then refit a name-blind verifier."""
from pathlib import Path

import numpy as np

from benchmarks import novel8, novel10, novel11
from benchmarks.compare8 import digest, save
from benchmarks.train11 import frontier
from toodles.compact11 import DEFAULT, Router
from toodles.compact12 import EXTRA, bind, input_features
from toodles.data import words
from toodles.duration6 import normalize_duration
from toodles.router4 import fit,linear
from toodles.runtime import routing_text

OUT = Path("results/exp12")


def examples(lang,router):
    from toodles.typed4 import intent
    data = []
    for group,source in enumerate((novel8,novel10,novel11)):
        for row in source.cases(lang):
            q = intent(routing_text(normalize_duration(words(row["text"]),lang),lang),lang)
            tools = row["tools"]
            y = next((i for i,t in enumerate(tools) if t["name"]==row["expected"].get("tool")),-1)
            x = input_features(bind(router,tools).features(q),router)
            data.append((x,y,group,bool(q)))
    return tuple(map(np.asarray,zip(*data)))


def learn(x,y):
    # Train against every hard negative and every absent-tool request.
    return fit(x.reshape(-1,x.shape[-1]),(y[:,None]==np.arange(x.shape[1])).ravel().astype(float))


def train(lang):
    router = Router(DEFAULT/lang)
    x,y,group,visible = examples(lang,router)
    scores = np.full(x.shape[:2],-np.inf)
    for i in range(3):
        train = visible & (group!=i)
        test = visible & (group==i)
        model = learn(x[train],y[train])
        scores[test] = linear(model,x[test])
    diagnostics = frontier(scores,y)
    top = scores.max(1)
    top[(scores==top[:,None]).sum(1)>1] = -np.inf
    valid = (y>=0)&(scores.argmax(1)==y)
    negative = y<0
    def quality(cut):
        return (np.sum(valid&(top>=cut))/np.sum(y>=0) - np.sum(negative&(top>=cut))/negative.sum(),cut)
    _,balanced = max(map(quality,np.unique(top[np.isfinite(top)])))
    diagnostics["balanced"] = dict(cut=float(balanced),picked=int(np.sum(valid&(top>=balanced))),
                                   wrong=int(np.sum((y>=0)&~valid&(top>=balanced))),
                                   false=int(np.sum(negative&(top>=balanced))))
    # Pick a threshold no lower than the next float32 even when training with float64.
    cuts = {k:v["cut"] for k,v in diagnostics.items()}
    for k in ("low","mid","high"):
        cuts[k] = float(np.nextafter(np.float32(cuts[k]),np.float32(np.inf)))
    model = learn(x[visible],y[visible])
    save(EXTRA/f"{lang}.json",dict(lang=lang,cuts=cuts,**model))
    print(lang,diagnostics,flush=True)
    stats = dict(dev=diagnostics,visible=int(visible.sum()),rows=len(y),sha256=digest(EXTRA/f"{lang}.json"),
                 bytes=(EXTRA/f"{lang}.json").stat().st_size)
    return stats


if __name__=="__main__":
    save(OUT/"fit.json",{lang:train(lang) for lang in ("en","ru")})
