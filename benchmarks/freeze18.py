"""Refit the mined and control arms before reading the two evaluation catalogs."""
from pathlib import Path
import numpy as np
from benchmarks.dev18 import CACHE,OUT,data,natural
from benchmarks.pair18 import ROOT,MODES,CONTROLS
from benchmarks.fit18 import train,VARIANTS
from benchmarks.cal18 import dev,trials,objective,target
from benchmarks.compare8 import save,digest
from benchmarks.report9 import read
from benchmarks.freeze16 import verify as previous
from benchmarks.tact10 import fingerprint


def refit(lang):
    d=dev(lang)
    with np.load(CACHE/f"full-{lang}.npz") as f:
        corpus=dict(f)
    assert corpus["source"]==fingerprint(data(lang))
    assert corpus["aux"]==fingerprint(natural(lang))
    assert np.array_equal(corpus["y"][corpus["fold"]>0],d["y"])
    assert tuple(VARIANTS)==CONTROLS
    by_tag={}
    controls=ROOT.parent/"ablation18"
    controls.mkdir(exist_ok=True,parents=True)
    ROOT.mkdir(exist_ok=True,parents=True)
    for tag in CONTROLS:
        batch=list(trials(lang,d,f"full-{lang}-{tag}"))
        assert len(batch)==120
        best=max(batch,key=objective)
        model,log=train(corpus,np.ones(len(corpus["y"]),bool),tag,corpus["x"].shape[2])
        by_tag[tag]=dict(best=best,no_penalties=batch[0]["strict"],mining=log)
        cuts={k:best[k]["cut"] for k in MODES}
        np.savez(controls/f"{lang}-{tag}.npz",**model,**cuts,lang=lang,tag=tag,
                 penalties=np.array(best["penalties"]))
        print(lang,tag,best["strict"]["hits"],best["strict"]["false"],flush=True)
    mined=[t for t,v in VARIANTS.items() if v[0] in ("hard","reject")]
    primary=max(mined,key=lambda t:objective(by_tag[t]["best"]))
    (ROOT/f"{lang}.npz").write_bytes((controls/f"{lang}-{primary}.npz").read_bytes())
    summary=dict(baseline=target(lang),oracle=int(d["hits"].sum()),old_oracle=int(d["prior"].sum()),
                 primary=primary,chosen=by_tag[primary]["best"],trials=by_tag,
                 source=str(corpus["source"]),aux=str(corpus["aux"]))
    save(OUT/f"dev-{lang}.json",summary)
    return dict(tag=primary,source=summary["source"],aux=summary["aux"])


def freeze():
    prior=previous()
    cfg={lang:refit(lang) for lang in ("en","ru")}
    sizes={p:n for p,n in prior["sizes"].items() if "pair16" not in p}
    files=[Path("results/models/pair18")/f"{lang}.npz" for lang in ("en","ru")]
    controls=sorted(Path("results/models/ablation18").glob("*.npz"))
    sizes.update({str(p):p.stat().st_size for p in files})
    sources=[Path(f"benchmarks/{k}18.py") for k in (
        "pair","coverage","contrast","slots","dev","features","enrich","outcomes","add","fit","cal","freeze")]
    sources+=[Path("docs/protocol18.md"),OUT/"dev-en.json",OUT/"dev-ru.json"]
    overhead=prior["extra_source"]+sum(p.stat().st_size for p in sources[:4])
    size=sum(sizes.values())
    print("Bilingual",size,"also counting additional source",size+overhead,flush=True)
    assert size+overhead<=2458093
    save(OUT/"frozen.json",dict(primary="strict",models=cfg,sizes=sizes,bytes=size,extra_source=overhead,
         hashes={str(p):digest(p) for p in [*sources,*files,*controls,Path("results/exp16/frozen.json")]}))


def verify():
    previous()
    frozen=read(OUT/"frozen.json")
    for p,h in frozen["hashes"].items():
        if digest(Path(p))!=h:
            raise ValueError(f"{p} differs from the frozen version")
    assert frozen["bytes"]+frozen["extra_source"]<=2458093
    assert {p.name for p in ROOT.iterdir() if p.is_file()}=={"en.npz","ru.npz"}
    assert frozen["bytes"]==sum(Path(p).stat().st_size for p in frozen["sizes"])
    return frozen


if __name__=="__main__":
    freeze()
    verify()
