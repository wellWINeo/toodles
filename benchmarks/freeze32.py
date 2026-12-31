"""Freeze the topic-specific guard on top of the original Compact 30."""
from pathlib import Path
import numpy as np
from benchmarks import freeze30
from benchmarks.pair32 import ROOT,MODES,CONTROLS
from benchmarks.fit32 import train,corpus,TAGS
from benchmarks.dev32 import OUT
from benchmarks.cal32 import all_profiles
from benchmarks.compare8 import digest,save
from benchmarks.report9 import read


def refit(lang):
    d=corpus(lang)
    trials=all_profiles(lang)
    best=max((trials[k] for k in TAGS),key=lambda r:r["utility"])
    print(lang,best["tag"],best["by"],flush=True)
    mask=np.ones(len(d["y"]),bool)
    heads={k:train(d,mask,k) for k in TAGS if k!="binary"}
    save(OUT/f"dev-{lang}.json",dict(chosen=best,trials=trials))
    for key in ("strict",*CONTROLS):
        profile=trials.get(key,best)
        tag=profile["tag"]
        head={} if key in ("disabled","old") else heads["plain" if tag=="binary" or key=="samecut" else tag]
        params={f"h_{k}":v for k,v in head.items()}
        for mode in MODES:
            params[mode]=profile[mode]["cut"]
        path=ROOT/f"{lang}.npz" if key=="strict" else ROOT.parent/"ablation32"/f"{lang}-{key}.npz"
        path.parent.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(path,**params,lang=lang,tag=tag,scale=0. if key=="disabled" else profile["scale"],
                            support=profile["support"])
    return dict(tag=best["tag"])


def artifacts():
    return [*freeze30.artifacts(),*(p.relative_to(Path.cwd()) for p in sorted(ROOT.glob("*.npz")))]


def freeze():
    prior=freeze30.verify()
    models={lang:refit(lang) for lang in ("en","ru")}
    sizes={str(p):p.stat().st_size for p in artifacts()}
    controls=sorted(Path("results/models/ablation32").glob("*.npz"))
    files=[Path(f"benchmarks/{k}32.py") for k in ("pair","actions","slots","fit","cal","freeze","dev")]
    overhead=prior["extra_source"]+sum(f.stat().st_size for f in files[:3])
    files+=[Path("docs/protocol32.md"),OUT/"dev-en.json",OUT/"dev-ru.json",Path("results/exp30/frozen.json")]
    print("Bilingual",sum(sizes.values()),"including source",sum(sizes.values())+overhead,flush=True)
    assert sum(sizes.values())+overhead<2458093
    save(OUT/"frozen.json",dict(models=models,sizes=sizes,bytes=sum(sizes.values()),extra_source=overhead,
         primary="strict",hashes={str(p):digest(p) for p in [*files,*controls,*artifacts()]}))


def verify():
    freeze30.verify()
    doc=read(OUT/"frozen.json")
    for path,sha in doc["hashes"].items():
        if digest(Path(path))!=sha:
            raise ValueError(f"{path} differs from the frozen version")
    assert doc["sizes"]=={str(p):p.stat().st_size for p in artifacts()}
    assert len(doc["sizes"])==14 and sum(doc["sizes"].values())==doc["bytes"]
    assert doc["bytes"]+doc["extra_source"]<2458093
    return doc


if __name__=="__main__":
    freeze()
    verify()

