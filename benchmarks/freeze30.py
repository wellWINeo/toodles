"""Freeze the topic-specific guard on top of the original Compact 28."""
from pathlib import Path
import numpy as np
from benchmarks import freeze28
from benchmarks.pair30 import ROOT,MODES,CONTROLS
from benchmarks.fit30 import train,training,CONFIGS
from benchmarks.dev30 import OUT
from benchmarks.cal30 import all_profiles
from benchmarks.compare8 import digest,save
from benchmarks.report9 import read


def refit(lang):
    d=training(lang)
    trials=all_profiles(lang)
    best=max(trials.values(),key=lambda r:r["utility"])
    print(lang,best["tag"],best["weight"],best["strict"]["cut"],flush=True)
    mask=np.zeros(len(d[10]["labels"]),bool)
    heads={k:train(d,mask,k) for k in CONFIGS}
    save(OUT/f"dev-{lang}.json",dict(chosen=best,trials=trials))
    for key in ("strict",*CONTROLS):
        profile=trials.get(key,best)
        tag=profile["tag"]
        params={f"h_{k}":v for k,v in heads[tag].items()}
        for mode in MODES:
            params[mode]=profile[mode]["cut"]
            params["two_"+mode]=profile["small"][2][mode]["cut"]
            params["four_"+mode]=profile["small"][4][mode]["cut"]
        path=ROOT/f"{lang}.npz" if key=="strict" else ROOT.parent/"ablation30"/f"{lang}-{key}.npz"
        path.parent.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(path,**params,lang=lang,tag=tag,weight=profile["weight"],
                            enabled=key!="nofilter",floor=key=="retain",without=key=="without")
    return dict(tag=best["tag"])


def artifacts():
    return [*freeze28.artifacts(),*(p.relative_to(Path.cwd()) for p in sorted(ROOT.glob("*.npz")))]


def freeze():
    prior=freeze28.verify()
    models={lang:refit(lang) for lang in ("en","ru")}
    sizes={str(p):p.stat().st_size for p in artifacts()}
    controls=sorted(Path("results/models/ablation30").glob("*.npz"))
    files=[Path(f"benchmarks/{k}30.py") for k in ("pair","scope","fit","cal","freeze","dev")]
    overhead=prior["extra_source"]+sum(f.stat().st_size for f in files[:2])
    files+=[Path("docs/protocol30.md"),OUT/"dev-en.json",OUT/"dev-ru.json",Path("results/exp28/frozen.json"),Path("benchmarks/small28.py")]
    print("Bilingual",sum(sizes.values()),"including source",sum(sizes.values())+overhead,flush=True)
    assert sum(sizes.values())+overhead<2458093
    save(OUT/"frozen.json",dict(models=models,sizes=sizes,bytes=sum(sizes.values()),extra_source=overhead,
         primary="strict",hashes={str(p):digest(p) for p in [*files,*controls,*artifacts()]}))


def verify():
    freeze28.verify()
    doc=read(OUT/"frozen.json")
    for path,sha in doc["hashes"].items():
        if digest(Path(path))!=sha:
            raise ValueError(f"{path} differs from the frozen version")
    assert doc["sizes"]=={str(p):p.stat().st_size for p in artifacts()}
    assert len(doc["sizes"])==12 and sum(doc["sizes"].values())==doc["bytes"]
    assert doc["bytes"]+doc["extra_source"]<2458093
    return doc


if __name__=="__main__":
    freeze()
    verify()

