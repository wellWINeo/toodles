"""Refit after cross-validation and record the extra head and support sources."""
from pathlib import Path
import numpy as np
from benchmarks import freeze32
from benchmarks.fit36 import corpus,train,TAGS
from benchmarks.dev36 import OUT
from benchmarks.pair36 import ROOT
from benchmarks.report9 import read
from benchmarks.compare8 import save,digest


def refit(lang):
    d=corpus(lang)
    trials=read(OUT/f"dev-{lang}.json")
    mask=np.ones(len(d["y"]),bool)
    for k in TAGS:
        head=train(d,mask,k)
        path=ROOT/f"{lang}.npz" if k=="hard" else ROOT.parent/"ablation36"/f"{lang}-{k}.npz"
        path.parent.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(path,lang=lang,tag=k,weight=trials[k]["weight"],cut=trials[k]["threshold"],
                            **{"h_"+name:v for name,v in head.items()})


def artifacts():
    return [*freeze32.artifacts(),*(p.relative_to(Path.cwd()) for p in sorted(ROOT.glob("*.npz")))]


def verify():
    freeze32.verify()
    doc=read(OUT/"frozen.json")
    for path,sha in doc["hashes"].items():
        if digest(Path(path))!=sha:
            raise ValueError(f"{path} differs from the frozen version")
    assert doc["sizes"]=={str(p):p.stat().st_size for p in artifacts()}
    assert len(doc["sizes"])==16 and sum(doc["sizes"].values())==doc["bytes"]
    return doc


if __name__=="__main__":
    prior=freeze32.verify()
    for lang in ("en","ru"):
        refit(lang)
    sizes={str(p):p.stat().st_size for p in artifacts()}
    files=[Path(f"benchmarks/{k}36.py") for k in ("pair","match","fit","dev","freeze")]
    overhead=prior["extra_source"]+sum(f.stat().st_size for f in files[:2])
    files+=[Path("docs/protocol36.md"),OUT/"dev-en.json",OUT/"dev-ru.json",Path("results/exp32/frozen.json")]
    files+=sorted(Path("benchmarks").glob("support36-*.json"))
    files+=sorted(Path("results/models/ablation36").glob("*.npz"))
    save(OUT/"frozen.json",dict(sizes=sizes,bytes=sum(sizes.values()),extra_source=overhead,
         primary="hard",hashes={str(p):digest(p) for p in [*files,*artifacts()]}))
    print(verify()["bytes"])
