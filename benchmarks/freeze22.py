"""Refit the chosen verifier and seal every runtime dependency of the experiment."""
from pathlib import Path
import numpy as np
from benchmarks import guard15,freeze20
from benchmarks.pair22 import ROOT,MODES,CONTROLS
from benchmarks.dev22 import OUT
from benchmarks.fit22 import train,get,CONFIGS
from benchmarks.cal22 import all_profiles
from benchmarks.compare8 import digest,save
from benchmarks.report9 import read


def refit(lang):
    d=get(lang)
    trials=all_profiles(lang,d)
    assert set(trials)==set(CONTROLS)
    best=max(trials.values(),key=lambda r:r["utility"])
    summary=dict(chosen=best,trials=trials,source=str(d["source"]))
    save(OUT/f"dev-{lang}.json",summary)
    print(lang,best["tag"],best["recent"],best["by"],flush=True)
    mask=np.ones(len(d["y"]),bool)
    models={k:train(d,mask,k) for k in CONFIGS}
    with np.load(guard15.ROOT/f"{lang}.npz") as f:
        fixed={k:f[k] for k in f.files if k.startswith(("orig_","aug_","solo_"))}
        fixed.update(p=f["p"],s=f["s"],balance=f["mix"],cut15=f["strict"],solo15=f["single"])
    for key in ("strict",*CONTROLS):
        profile=best if key=="strict" else trials[key]
        tag=profile["tag"]
        heads=list(models.values()) if tag=="average" else [] if tag=="blend" else [models[tag]]
        params={f"h{i}_{k}":v for i,head in enumerate(heads) for k,v in head.items()}
        for mode in MODES:
            params[mode]=profile[mode]["cut"]
        path=ROOT/f"{lang}.npz" if key=="strict" else ROOT.parent/"ablation22"/f"{lang}-{key}.npz"
        path.parent.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(path,**params,**fixed,lang=lang,tag=tag,n=len(heads),
                            **{k:profile[k] for k in ("weight","mix","penalty")})
    return dict(tag=best["tag"],source=summary["source"])


def artifacts():
    return [p.relative_to(Path.cwd()) for p in [*freeze20.artifacts(),*sorted(ROOT.glob("*.npz"))]]


def freeze():
    prior=freeze20.verify()
    models={lang:refit(lang) for lang in ("en","ru")}
    sizes={str(p):p.stat().st_size for p in artifacts()}
    controls=sorted(Path("results/models/ablation22").glob("*.npz"))
    files=[Path(f"benchmarks/{k}22.py") for k in (
        "pair","evidence","slots","collect","fit","cal","dev","freeze")]
    overhead=prior["extra_source"]+sum(f.stat().st_size for f in files[:3])
    files+=[Path("docs/protocol22.md"),OUT/"dev-en.json",OUT/"dev-ru.json",Path("results/exp20/frozen.json")]
    print("Bilingual",sum(sizes.values()),"including source",sum(sizes.values())+overhead,flush=True)
    assert sum(sizes.values())+overhead<2458093
    save(OUT/"frozen.json",dict(models=models,sizes=sizes,bytes=sum(sizes.values()),extra_source=overhead,
         primary="strict",hashes={str(p):digest(p) for p in [*files,*controls,*artifacts()]}))


def verify():
    freeze20.verify()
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
