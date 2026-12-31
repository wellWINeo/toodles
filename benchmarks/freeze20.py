"""Refit and seal all data and code before scoring external tool catalogs."""
from pathlib import Path
import numpy as np
from benchmarks import alignment20,shrink20,slots20
from benchmarks.pair20 import ROOT,MODES,CONTROLS
from benchmarks.dev20 import OUT
from benchmarks.fit20 import train,corpus,VARIANTS
from benchmarks.cal20 import evaluate,raw,operating,dev
from benchmarks.freeze18 import verify as previous
from benchmarks.compare8 import digest,save
from benchmarks.report9 import read


def refit(lang):
    d=corpus(lang)
    trials=evaluate(lang)
    assert len(trials)==13 and tuple(VARIANTS)==CONTROLS
    best=max((r for r in trials.values() if len(r["weights"])==2),key=lambda r:r["utility"])
    summary=dict(chosen=best,trials=trials,minimal_pairs=len(d["links"]),
                 source=str(d["source"]),aux=str(d["aux"]))
    save(OUT/f"dev-{lang}.json",summary)
    print(lang,best["tag"],best["strict"]["hits"],best["strict"]["false"],flush=True)
    mask=np.ones(len(d["y"]),bool)
    models={k:train(d,mask,k) for k in CONTROLS}
    oof=dev(lang)
    for key in ("strict",*CONTROLS):
        profile=best if key=="strict" else trials[key]
        local="plain" if key in ("plain","nopair") else "paired"
        context=next((k for k in profile["weights"] if VARIANTS[k][1]),None)
        params={f"local_{k}":v for k,v in models[local].items()}
        if context:
            params.update({f"contrast_{k}":v for k,v in models[context].items()})
        single=operating(oof,raw(lang,local,len(oof["y"]))[0],profile["penalties"])
        for mode in MODES:
            params[mode]=profile[mode]["cut"]
            params["single_"+mode]=single[mode]["cut"]
        path=ROOT/f"{lang}.npz" if key=="strict" else ROOT.parent/"ablation20"/f"{lang}-{key}.npz"
        path.parent.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(path,**params,lang=lang,tag=profile["tag"],mix=profile["weights"].get(context,0.),
                            penalties=np.array(profile["penalties"]))
    return dict(tag=best["tag"],source=summary["source"],aux=summary["aux"])


def artifacts():
    return [p for d in (ROOT,shrink20.ROOT,slots20.ROOT,alignment20.ROOT) for p in sorted(d.iterdir()) if p.is_file()]


def freeze():
    prior=previous()
    models={lang:refit(lang) for lang in ("en","ru")}
    sizes={str(p):p.stat().st_size for p in artifacts()}
    controls=sorted((ROOT.parent/"ablation20").glob("*.npz"))
    files=[Path(f"benchmarks/{k}20.py") for k in (
        "shrink","alignment","pair","slots","learnslots","dev","cal","fit","freeze","outcomes","prepare","extend","vectors")]
    overhead=prior["extra_source"]+sum(f.stat().st_size for f in files[:4])
    files+=[Path("docs/protocol20.md"),OUT/"dev-en.json",OUT/"dev-ru.json",Path("results/exp18/frozen.json")]
    print("Bilingual",sum(sizes.values()),"including source",sum(sizes.values())+overhead,flush=True)
    assert sum(sizes.values())+overhead<2458093
    save(OUT/"frozen.json",dict(models=models,sizes=sizes,bytes=sum(sizes.values()),extra_source=overhead,
         primary="strict",hashes={str(p):digest(p) for p in [*files,*controls,*artifacts()]}))


def verify():
    previous()
    doc=read(OUT/"frozen.json")
    for path,sha in doc["hashes"].items():
        if digest(Path(path))!=sha:
            raise ValueError(f"{path} differs from the frozen version")
    assert doc["sizes"]=={str(p):p.stat().st_size for p in artifacts()}
    assert len(doc["sizes"])==8 and sum(doc["sizes"].values())==doc["bytes"]
    assert doc["bytes"]+doc["extra_source"]<2458093
    return doc


if __name__=="__main__":
    freeze()
    verify()
