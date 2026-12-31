"""Refit the chosen independent scorers before opening the new requests."""
from pathlib import Path
import numpy as np
from benchmarks.dev16 import CACHE,OUT,data,natural
from benchmarks.pair16 import ROOT,MODES,CONTROLS,score
from benchmarks.fit16 import train,CONFIGS
from benchmarks.cal16 import dev,sweep,objective,TARGET
from benchmarks.compare8 import save,digest
from benchmarks.report9 import read
from benchmarks.freeze15 import verify as previous
from benchmarks.tact10 import fingerprint

PRIMARY="expanded"


def refit(lang):
    d=dev(lang)
    trials=list(sweep(lang,d))
    assert len(trials)==len(CONFIGS)*108
    by_tag={}
    for tag in CONFIGS:
        batch=[r for r in trials if r["tag"]==tag]
        by_tag[tag]=dict(best=max(batch,key=objective),no_penalties=batch[0]["strict"])
    with np.load(CACHE/f"enriched-{lang}.npz") as f:
        corpus=dict(f)
    assert corpus["source"]==fingerprint(data(lang))
    assert corpus["aux"]==fingerprint(natural(lang))
    assert np.array_equal(corpus["y"][corpus["fold"]>0],d["y"])
    with np.load(CACHE/f"holdback-{lang}.npz") as f:
        hold=dict(f)
    checks={}
    for tag in ("expanded","no-aux","only-dev","semantic","semantic-dev"):
        best=by_tag[tag]["best"]
        x,y=hold["x"],hold["y"]
        values=score(x,hold[tag],best["p"],best["s"],best["u"])
        top=np.where(hold["live"] & (values.max(1)>=best["strict"]["cut"]),values.argmax(1),-1)
        checks[tag]=dict(selected=int(((top==y)&(y>=0)).sum()),n=int((y>=0).sum()),
            attempted=int(((top>=0)&(y<0)).sum()),negatives=int((y<0).sum()))
    assert TARGET[lang]==read(Path(f"results/exp15/dev-{lang}.json"))["baseline"]["hits"]+read(
        Path(f"results/exp15/{lang}-baseline.json"))["summary"]["hits"]
    summary=dict(baseline=TARGET[lang],oracle=int(d["hits"].sum()),old_oracle=int(d["prior"].sum()),
                 holdback=checks,trials=by_tag,source=str(corpus["source"]),aux=str(corpus["aux"]))
    save(OUT/f"dev-{lang}.json",summary)
    print(lang,checks,flush=True)
    for tag in (PRIMARY,*CONTROLS.values()):
        best=by_tag[tag]["best"]
        model=train(corpus,np.ones(len(corpus["y"]),bool),tag)
        prefix=ROOT if tag==PRIMARY else ROOT.parent/"ablation16"
        prefix.mkdir(exist_ok=True,parents=True)
        stem=lang if tag==PRIMARY else f"{lang}-{tag}"
        cuts={k:best[k]["cut"] for k in MODES if k in best}
        if tag==PRIMARY:
            assert len(cuts)==len(MODES)
        np.savez(prefix/f"{stem}.npz",**model,**cuts,lang=lang,tag=tag,
                 penalties=np.array([best[k] for k in ("p","s","u")]))
        print(lang,tag,best["strict"]["hits"],best["strict"]["false"],flush=True)
    return dict(tag=PRIMARY,source=summary["source"],aux=summary["aux"],
                old_cut=read(Path("results/exp15/frozen.json"))["models"][lang]["old_cut"])


def freeze():
    prior=previous()
    cfg={lang:refit(lang) for lang in ("en","ru")}
    sizes={p:n for p,n in prior["sizes"].items() if "guard15" not in p}
    files=[Path("results/models/pair16")/f"{lang}.npz" for lang in ("en","ru")]
    controls=sorted(Path("results/models/ablation16").glob("*.npz"))
    sizes.update({str(p):p.stat().st_size for p in files})
    sources=[Path(f"benchmarks/{k}16.py") for k in (
        "pair","semantics","slots","dev","features","enrich","outcomes","fit","cal","natural","freeze")]
    sources+=[Path("docs/protocol16.md"),OUT/"dev-en.json",OUT/"dev-ru.json"]
    overhead=prior["extra_source"]+sum(p.stat().st_size for p in sources[:3])
    size=sum(sizes.values())
    print("Bilingual",size,"also counting additional source",size+overhead,flush=True)
    assert size+overhead<=2458093
    save(OUT/"frozen.json",dict(primary="strict",models=cfg,sizes=sizes,bytes=size,extra_source=overhead,
         hashes={str(p):digest(p) for p in [*sources,*files,*controls,Path("results/exp15/frozen.json")]}))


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

