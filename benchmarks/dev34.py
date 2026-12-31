"""Cross-fitted predictions up to 25, fresh scores of the prior on 26–33."""
from pathlib import Path
from importlib import import_module

import numpy as np
from benchmarks import dev26, cal30, pair30, scope30
from benchmarks.dev26 import tokens, natural
from benchmarks.compare8 import assess
from benchmarks.tact10 import fingerprint
from toodles.runtime import routing_text

OUT = Path("results/exp34")
CACHE = Path(".local/exp34")


def extra(lang):
    return [dict(r, source=i) for i in range(26,34)
            for r in import_module(f"benchmarks.novel{i}").cases(lang)]


def data(lang):
    return dev26.data(lang)+extra(lang)


def recent(lang):
    """Keep only predictions from the fixed previous model; no labels as inputs."""
    from benchmarks.shrink20 import load_decoder
    from benchmarks.slots22 import resolve
    from toodles.evaluate5 import decode
    model, _, _ = load_decoder(lang)
    rows = extra(lang)
    engine = pair30.Engine()
    sessions, slots = {}, {}
    scores, live, targets = [], [], []
    for r in rows:
        t = tokens(r['text'],lang)
        key = fingerprint(r['tools'])
        if key not in sessions:
            sessions[key] = engine.open(lang,r['tools'])
        session = sessions[key]
        for tool in r['tools']:
            slots.setdefault((r['text'],fingerprint(tool)), (t,[tool],None))
        _,_,score,_,active,_ = session.selector.inspect(routing_text(t,lang))
        scores.append(score)
        live.append(bool(active))
        targets.append(next((i for i,t in enumerate(r['tools']) if t['name']==r['expected'].get('tool')),-1))
    inputs = list(slots.values())
    preds = []
    for i in range(0,len(inputs),96):
        batch = inputs[i:i+96]
        preds.extend(decode(model,lang,batch,[1]*len(batch)))
    raw = dict(zip(slots,preds,strict=True))
    hits, valid = [], []
    for r in rows:
        t = tokens(r['text'],lang)
        pred = [resolve(t,lang,s,raw[r['text'],fingerprint(s)]) for s in r['tools']]
        labels = [assess(r,p) for p in pred]
        hits.append([x['hit'] for x in labels])
        valid.append([x['valid'] for x in labels])
    np.savez(CACHE/f"prior-{lang}.npz",source=fingerprint(rows),base=scores,live=live,y=targets,
             hits=hits,valid=valid,fold=[r['source'] for r in rows],groups=[r['group'] for r in rows])
    print(lang,len(inputs),"decoded",flush=True)


def corpus(lang):
    a=cal30.dev(lang,10)
    with np.load(pair30.ROOT/f"{lang}.npz") as m:
        a["base"]=(1-m["weight"])*a["base"]+m["weight"]*(a[str(m["tag"])]-2.)
    rows=dev26.data(lang)
    for i,r in enumerate(rows):
        text=routing_text(tokens(r['text'],lang),lang)
        if scope30.WITHDRAW.search(text):
            a["live"][i]=False
        a["base"][i]-=np.array([scope30.penalty(text,t["description"].casefold()) for t in r['tools']])
    with np.load(CACHE/f"prior-{lang}.npz") as b:
        assert b["source"]==fingerprint(extra(lang))
        return {k:np.concatenate([a[k],b[k]]) for k in b.files if k!="source"}


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True,parents=True)
    for lang in ("en","ru"):
        recent(lang)
