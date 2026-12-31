"""Refit the selected verifiers and freeze the two tracks before external testing."""
from pathlib import Path
import numpy as np
from benchmarks.compare8 import save, digest
from benchmarks.report9 import read
from benchmarks.dev14 import CACHE, DEV, OUT, data
from benchmarks.tact10 import fingerprint
from benchmarks.fit14 import FEATURES, measure, report, threshold, train, crossfit
from benchmarks.guard14 import ROOT
from benchmarks.run13 import verify_freeze

SINGLE = np.r_[3:57,76:211]  # no recurrent menu pooling or candidate margins
INFERENCE = ("guard","slots","polarity","risk")


def refit(lang):
    with np.load(CACHE/f"dev-{lang}.npz") as f:
        d=dict(f)
    assert d["source"]==fingerprint(data(lang))
    dev=read(OUT/f"dev-{lang}.json")
    best=dev["best"]
    tag=best["tag"]
    kind,key=tag.split("-")
    penalty=best["penalty"]
    x,y=d["x"],d["y"]
    idx=d["live"]
    with np.load(CACHE/f"scores-{lang}.npz") as f:
        oof=f[tag]-penalty*x[:,:,183].astype(float)
    obs=measure(d,oof)
    strict=report(d,obs,threshold(obs,50))
    assert dev["chosen"]["strict"]==strict
    # Extra operating point for catalog shift. Each development catalog must
    # individually satisfy the limit. The pooled primary stays unchanged.
    cuts=[]
    for fold in DEV:
        held=d["fold"]==fold
        sub={key:v[held] for key,v in obs.items()}
        cuts.append(threshold(sub,int(sub["negative"].sum())//20))
    operating={**dev["chosen"],"robust":report(d,obs,max(cuts))}
    main=train(x[idx],y[idx],FEATURES[key],kind)
    # A single tool has no score gap. Train one verifier without competition.
    # Require that even the most confident valid negative is below threshold
    # for all but 50 development queries, regardless of which tool is offered.
    solo=crossfit(d,SINGLE,"boost")-penalty*x[:,:,183].astype(float)
    valid=np.where(d["valid"] & idx[:,None],solo,-np.inf)
    neg=valid[y<0].max(axis=1)
    cut=float(np.nextafter(np.sort(neg)[::-1][50],np.inf))
    single=train(x[idx],y[idx],SINGLE,"boost")
    stats=dict(cut=cut,hits=int((d["hits"] & idx[:,None] & (solo>=cut)).sum()),false=int((neg>=cut).sum()))
    assert stats["false"]<=50
    print(lang,tag,penalty,strict["hits"],strict["false"],"single",stats)
    ROOT.mkdir(exist_ok=True,parents=True)
    np.savez(ROOT/f"{lang}.npz",**main,**{"solo_"+k:v for k,v in single.items()},
             **{k:v["cut"] for k,v in operating.items()},penalty=penalty,solo_cut=cut,lang=lang)
    return dict(tag=tag,penalty=penalty,operating=operating,single=stats,
                old_cut=dev["trials"]["12.1"]["strict"]["cut"],source=str(d["source"]))


def freeze():
    verify_freeze()
    cfg={lang:refit(lang) for lang in ("en","ru")}
    base=read(Path("results/exp13/frozen.json"))
    sources=[Path(f"benchmarks/{k}14.py") for k in (*INFERENCE,"dev","features","fit","freeze")]
    sources+=[Path("docs/protocol14.md"),OUT/"dev-en.json",OUT/"dev-ru.json"]
    files=[Path(p) for p in base if p.startswith("results/models/")]+sorted(ROOT.glob("*.npz"))
    sizes={str(p.relative_to(Path.cwd()) if p.is_absolute() else p):p.stat().st_size for p in files}
    size=sum(sizes.values())
    overhead=sum(p.stat().st_size for p in sources[:len(INFERENCE)])
    assert size+overhead<=2458093
    print("Bilingual package",size,"including extra rule source",size+overhead,flush=True)
    save(OUT/"frozen.json",dict(primary="strict",models=cfg,sizes=sizes,bytes=size,extra_source=overhead,
         hashes={**base,**{str(p):digest(p) for p in [*sources,*map(Path,sizes)]}}))


def verify():
    verify_freeze()
    frozen=read(OUT/"frozen.json")
    for p,h in frozen["hashes"].items():
        if digest(Path(p))!=h:
            raise ValueError(f"{p} differs from the frozen version")
    assert frozen["bytes"]+frozen["extra_source"]<=2458093
    assert {p.name for p in ROOT.iterdir() if p.is_file()}=={"en.npz","ru.npz"}
    return frozen


if __name__=="__main__":
    freeze()
    verify()
