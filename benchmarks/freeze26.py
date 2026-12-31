"""Refit only on previous datasets, then seal weights, model code and protocol."""
from pathlib import Path
import numpy as np
from benchmarks import freeze24,alignment20,shrink20,slots20
from benchmarks.pair26 import ROOT,MODES,CONTROLS
from benchmarks.dev26 import OUT
from benchmarks.fit26 import train,design,corpus,VARIANTS
from benchmarks.cal26 import read_dev,all_profiles
from benchmarks.compare8 import digest,save
from benchmarks.report9 import read


def refit(lang):
    d=corpus(lang)
    trials=all_profiles(lang,read_dev(lang))
    assert len(trials)==12 and tuple(VARIANTS)==CONTROLS[:-1]
    best=max((r for r in trials.values() if r["tag"] not in VARIANTS),key=lambda r:r["utility"])
    print(lang,best["tag"],best["weights"],best["penalties"],best["by"],flush=True)
    mask=np.ones(len(d["y"]),bool)
    fitted={k:train(d,design(d,k),mask,k) for k in VARIANTS}
    summary=dict(chosen=best,trials=trials,links=len(d["links"]),aux=str(d["aux"]),
                 source=str(d["source"]),mined={k:m[1] for k,m in fitted.items()})
    save(OUT/f"dev-{lang}.json",summary)
    local=trials["local"]
    for key in ("strict",*CONTROLS):
        profile=best if key in ("strict","nofacets") else trials[key]
        stages={k:v for k,v in profile["weights"].items() if k!="local"}
        params={f"local_{k}":v for k,v in fitted["local"][0].items()}
        for i,k in enumerate(stages):
            params.update({f"h{i}_{col}":v for col,v in fitted[k][0].items()})
        for mode in MODES:
            params[mode]=profile[mode]["cut"]
            params["single_"+mode]=local[mode]["cut"]
        path=ROOT/f"{lang}.npz" if key=="strict" else ROOT.parent/"ablation26"/f"{lang}-{key}.npz"
        path.parent.mkdir(exist_ok=True,parents=True)
        p,q=map(list,(profile["penalties"],local["penalties"]))
        if key=="nofacets":
            p[3]=q[3]=0.
        np.savez_compressed(path,**params,lang=lang,tag=profile["tag"],penalties=p,local_penalty=q,
                            mix=sum(stages.values()),tags=list(stages),weights=list(stages.values()))
    return dict(tag=best["tag"],source=summary["source"],aux=summary["aux"])


def artifacts():
    return [p.relative_to(Path.cwd()) for d in (ROOT,shrink20.ROOT,slots20.ROOT,alignment20.ROOT)
            for p in sorted(d.iterdir()) if p.is_file()]


def freeze():
    prior=freeze24.verify()
    models={lang:refit(lang) for lang in ("en","ru")}
    sizes={str(p):p.stat().st_size for p in artifacts()}
    controls=sorted(Path("results/models/ablation26").glob("*.npz"))
    files=[Path(f"benchmarks/{k}26.py") for k in ("pair","prepare","fit","cal","dev","freeze")]
    overhead=prior["extra_source"]+files[0].stat().st_size
    files+=[Path("docs/protocol26.md"),OUT/"dev-en.json",OUT/"dev-ru.json",Path("results/exp24/frozen.json")]
    print("Bilingual",sum(sizes.values()),"including source",sum(sizes.values())+overhead,flush=True)
    assert sum(sizes.values())+overhead<2458093
    save(OUT/"frozen.json",dict(models=models,sizes=sizes,bytes=sum(sizes.values()),extra_source=overhead,
         primary="strict",hashes={str(p):digest(p) for p in [*files,*controls,*artifacts()]}))


def verify():
    freeze24.verify()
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

