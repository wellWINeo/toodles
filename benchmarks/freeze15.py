"""Freeze a bilingual package from the six development catalogs only."""
from pathlib import Path
import numpy as np
from benchmarks.cal15 import calibrate,score
from benchmarks.dev15 import CACHE,OUT
from benchmarks.fit15 import CONFIGS,LOCAL,train
from benchmarks.compare8 import save,digest
from benchmarks.report9 import read
from benchmarks.guard15 import ROOT
from benchmarks.freeze14 import verify as previous


def mix_trials(d,scores,target):
    for base in ("risklex","risk","all"):
        for mix in (.25,.5,.75):
            def merged(k):
                return (1.-mix)*scores[base+"-0"+k]+mix*scores[base+"-1"+k]
            for p in (0.,.5,1.,1.5,2.,2.5):
                for s in (1.,2.):
                    modes=calibrate(d,merged(""),merged("-alt"),p,s,target)
                    modes["strict"]=max((modes["strict"],modes["robust"]),key=lambda x:x["cut"])
                    yield dict(tag=base,mix=mix,p=p,s=s,**modes)


def objective(row):
    return 3*row["strict"]["hits"]+row["strict"]["alt"]["hits"]


def compact(row):
    a=row["strict"]
    return dict(tag=row["tag"],p=row["p"],s=row["s"],mix=row.get("mix"),
                hits=a["hits"],false=a["false"],alt=a["alt"],objective=objective(row))


def refit(lang):
    with np.load(CACHE/f"calibrated-{lang}.npz") as f:
        d=dict(f)
    with np.load(CACHE/f"scores-{lang}.npz") as f:
        scores=dict(f)
    summary=read(CACHE/f"trials-{lang}.json")
    trials=summary.pop("trials")
    for row in trials:
        row["strict"]=max((row["strict"],row["robust"]),key=lambda x:x["cut"])
    summary["ablation"]={k:max((r for r in trials if r["tag"]==k),key=objective) for k in CONFIGS}
    blend=list(mix_trials(d,scores,summary["baseline"]["hits"]))
    best=max(blend,key=objective)
    summary["sweep"]=[compact(r) for r in (*trials,*blend)]
    summary["chosen"]=best
    print(lang,compact(best),flush=True)
    pack={k:best[k] for k in ("mix","p","s")}
    pack.update({k:best[k]["cut"] for k in ("strict","recall","robust","cautious","pool")})
    pack["lang"]=lang
    for name,key in (("orig",best["tag"]+"-0"),("aug",best["tag"]+"-1"),("solo",None)):
        params=CONFIGS[key] if key else (LOCAL,0.)
        model=train(d,d["live"],*params)
        pack.update({name+"_"+k:v for k,v in model.items()})
    single=score(d,scores["solo"],best["p"],best["s"])
    valid=np.where(d["valid"] & d["allowed"][:,None],single,-np.inf)
    neg=valid[d["y"]<0].max(axis=1)
    cut=float(np.nextafter(np.sort(neg)[::-1][43],np.inf))
    pack["single"]=cut
    summary["single"]=dict(cut=cut,hits=int((d["hits"] & d["allowed"][:,None] & (single>=cut)).sum()),
                           false=int((neg>=cut).sum()))
    ROOT.mkdir(exist_ok=True,parents=True)
    np.savez(ROOT/f"{lang}.npz",**pack)
    save(OUT/f"dev-{lang}.json",summary)
    return dict(old_cut=summary["old_cut"],best=compact(best),source=str(d["source"]))


def freeze():
    prior=previous()
    cfg={lang:refit(lang) for lang in ("en","ru")}
    sizes={p:n for p,n in prior["sizes"].items() if "guard14" not in p}
    files=[Path("results/models/guard15")/f"{lang}.npz" for lang in ("en","ru")]
    sizes.update({str(p):p.stat().st_size for p in files})
    sources=[Path(f"benchmarks/{k}15.py") for k in ("scope","guard","slots","dev","features","fit","cal","freeze")]
    sources+=[Path("docs/protocol15.md"),OUT/"dev-en.json",OUT/"dev-ru.json"]
    overhead=prior["extra_source"]+sum(p.stat().st_size for p in sources[:3])
    size=sum(sizes.values())
    print("Bilingual package",size,"including extra rule source",size+overhead,flush=True)
    assert size+overhead<=2458093
    save(OUT/"frozen.json",dict(primary="strict",models=cfg,sizes=sizes,bytes=size,extra_source=overhead,
         hashes={str(p):digest(p) for p in [*sources,*files,Path("results/exp14/frozen.json")]}))


def verify():
    previous()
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

