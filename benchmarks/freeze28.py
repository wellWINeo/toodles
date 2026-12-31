"""Freeze the topic-specific guard on top of the original Compact 26."""
from pathlib import Path
import numpy as np
from benchmarks import freeze26
from benchmarks.pair28 import ROOT,MODES,CONTROLS
from benchmarks.fit28 import train,design,corpus,TAGS,OUT
from benchmarks.cal28 import all_profiles
from benchmarks.compare8 import digest,save
from benchmarks.report9 import read


def refit(lang):
    d=corpus(lang)
    trials=all_profiles(lang)
    best=max((trials[k] for k in TAGS),key=lambda r:r["utility"])
    print(lang,best["tag"],best["by"],flush=True)
    mask=np.ones(len(d["y"]),bool)
    x=design(d)
    heads={k:train(d,x,mask,k) for k in TAGS}
    summary=dict(chosen=best,trials=trials,**{k:int(sum(d["groups"]==k)) for k in ("call","near")})
    save(OUT/f"dev-{lang}.json",summary)
    for key in ("strict",*CONTROLS):
        profile=trials.get(key,best)
        tag=profile["tag"]
        head=heads[tag] if key not in ("raw26","noexpert") else {}
        params={f"h_{k}":v for k,v in head.items()}
        for mode in MODES:
            params[mode]=profile[mode]["cut"]
        path=ROOT/f"{lang}.npz" if key=="strict" else ROOT.parent/"ablation28"/f"{lang}-{key}.npz"
        path.parent.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(path,**params,lang=lang,tag=tag,scale=0. if key=="noexpert" else profile["scale"],
                            high=100. if key=="nofloor" else profile["high"],guard=profile["guard"],extra=profile["extra"])
    return dict(tag=best["tag"])


def artifacts():
    return [*freeze26.artifacts(),*(p.relative_to(Path.cwd()) for p in sorted(ROOT.glob("*.npz")))]


def freeze():
    prior=freeze26.verify()
    models={lang:refit(lang) for lang in ("en","ru")}
    sizes={str(p):p.stat().st_size for p in artifacts()}
    controls=sorted(Path("results/models/ablation28").glob("*.npz"))
    files=[Path(f"benchmarks/{k}28.py") for k in ("pair","fit","cal","freeze")]
    overhead=prior["extra_source"]+files[0].stat().st_size
    files+=[Path("docs/protocol28.md"),OUT/"dev-en.json",OUT/"dev-ru.json",Path("results/exp26/frozen.json")]
    print("Bilingual",sum(sizes.values()),"including source",sum(sizes.values())+overhead,flush=True)
    assert sum(sizes.values())+overhead<2458093
    save(OUT/"frozen.json",dict(models=models,sizes=sizes,bytes=sum(sizes.values()),extra_source=overhead,
         primary="strict",hashes={str(p):digest(p) for p in [*files,*controls,*artifacts()]}))


def verify():
    freeze26.verify()
    doc=read(OUT/"frozen.json")
    for path,sha in doc["hashes"].items():
        if digest(Path(path))!=sha:
            raise ValueError(f"{path} differs from the frozen version")
    assert doc["sizes"]=={str(p):p.stat().st_size for p in artifacts()}
    assert len(doc["sizes"])==10 and sum(doc["sizes"].values())==doc["bytes"]
    assert doc["bytes"]+doc["extra_source"]<2458093
    return doc


if __name__=="__main__":
    freeze()
    verify()

