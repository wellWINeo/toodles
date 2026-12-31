"""Use the previous resolver throughout calibration, before the final field pointer."""
import numpy as np
from benchmarks import slots18
from benchmarks.dev20 import data,CACHE,correctness
from benchmarks.tact10 import fingerprint


def make(lang):
    rows=data(lang)
    hit,valid=correctness(rows,lang,slots18.resolve)
    with np.load(CACHE/f"base-{lang}.npz") as f, np.load(CACHE/f"extra-{lang}.npz") as e:
        assert fingerprint(rows)==f["source"]
        idx=f['fold']>0
        assert np.array_equal(f['y'][idx]>=0, [r['expected']['status']=='call' for r in rows])
        np.savez(CACHE/f"dev-{lang}.npz",hits=hit,valid=valid,y=f['y'][idx],live=(f['live']&e['active'])[idx],
                 x=f["x"][idx],fold=f["fold"][idx],near=e["near"][idx],other=e["other"][idx])
    print(lang,len(rows),int(hit.sum()),flush=True)


if __name__=="__main__":
    for lang in ("en","ru"):
        make(lang)
