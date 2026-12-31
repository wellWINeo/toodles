"""Metrics for any candidate picked by the independent scorer."""
from pathlib import Path
import numpy as np
from benchmarks import slots16
from benchmarks.compare8 import digest
from benchmarks.dev16 import data,correctness,CACHE
from benchmarks.tact10 import fingerprint
from toodles.fields12 import resolve as baseline


def make(lang):
    rows=data(lang)
    with np.load(CACHE/f"pairs-{lang}.npz") as f:
        assert f["source"]==fingerprint(rows)
        idx=f["fold"]>0
        d={k:f[k][idx] for k in ("x","y","live","fold")}
    d["hits"],d["valid"]=correctness(rows,lang,slots16.resolve)
    d["prior"],d["orig"]=correctness(rows,lang,baseline)
    print(lang,d["x"].shape,d["hits"].sum(),d["prior"].sum(),flush=True)
    np.savez(CACHE/f"dev-{lang}.npz",**d,slots=digest(Path("benchmarks/slots16.py")))


if __name__=="__main__":
    for lang in ("en","ru"):
        make(lang)
