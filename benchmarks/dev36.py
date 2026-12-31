"""Leave the current command out of the retrieval index for every former schema."""
from pathlib import Path
from random import Random
import numpy as np
from benchmarks import dev32,match36
from benchmarks.dev26 import tokens
from benchmarks.tact10 import fingerprint
from toodles.runtime import routing_text

OUT=Path("results/exp36")
CACHE=Path(".local/exp36")


def query(text,lang):
    return routing_text(tokens(text,lang),lang)


def collect(lang):
    rows=dev32.data(lang)
    pool={}
    for r in rows:
        if r['group'] not in ('call','near'):
            continue
        key=(r['source'],r['target'])
        pool.setdefault(key,{'call':[],'near':[]})[r['group']].append(query(r['text'],lang))
    rng=Random(3621)
    for group in pool.values():
        for v in group.values():
            rng.shuffle(v)
    x=[]
    for r in rows:
        q=query(r['text'],lang)
        row=[]
        for t in r["tools"]:
            bank=pool[r['source'],t['name']]
            def support(k):
                return [p for p in bank[k] if p!=q][:3]
            yes,no=support('call'),support('near')
            assert len(yes)>=2 and len(no)>=2 and q not in yes+no
            row.append(match36.match(q,yes,no,lang))
        x.append(row)
    np.savez(CACHE/f"retrieved-{lang}.npz",x=np.asarray(x,np.float32),source=fingerprint(rows))
    print(lang,len(rows),flush=True)


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True,parents=True)
    for lang in ('en','ru'):
        collect(lang)
