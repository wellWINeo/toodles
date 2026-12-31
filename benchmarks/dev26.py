"""Generate development inputs without importing any new test catalog."""
import json
from pathlib import Path
import numpy as np
from benchmarks import novel8, novel10, novel11, novel12, novel13, novel14, novel15, novel16, novel17, novel18, novel19, novel20, novel21, novel22, novel23, novel24, novel25
from benchmarks.compare8 import save, assess
from benchmarks.tact10 import fingerprint
from toodles.compact12 import spoken, EXTRA
from toodles.data import words
from toodles.duration6 import normalize_duration
from toodles.runtime import routing_text

OUT = Path("results/exp26")
CACHE = Path(".local/exp26")
DEV = {8:novel8,10:novel10,11:novel11,12:novel12,13:novel13,14:novel14,15:novel15,16:novel16,17:novel17,18:novel18,19:novel19,20:novel20,21:novel21,22:novel22,23:novel23,24:novel24,25:novel25}


def data(lang):
    return [dict(r, source=k) for k,src in DEV.items() for r in src.cases(lang)]


def tokens(text, lang):
    return normalize_duration(spoken(words(text),lang,None)[0],lang)


def decode_all(lang):
    from benchmarks.shrink20 import load_decoder
    from toodles.evaluate5 import decode
    model, _, _ = load_decoder(lang)
    rows = data(lang)
    distinct = {}
    for r in rows:
        t = tokens(r["text"],lang)
        for tool in r["tools"]:
            distinct.setdefault((r["text"],fingerprint(tool)), (t,[tool],None))
    batch = list(distinct.values())
    raw = []
    for i in range(0,len(batch),96):
        items = batch[i:i+96]
        raw.extend(decode(model,lang,items,[1]*len(items)))
    assert len(raw) == len(distinct)
    save(CACHE/f"slots-{lang}.json",dict(source=fingerprint(rows),values=raw))
    print(lang,len(raw),"decoded",flush=True)


def correctness(rows,lang,resolve):
    src = json.loads((CACHE/f"slots-{lang}.json").read_text())
    assert src["source"] == fingerprint(rows)
    raw = dict(zip(dict.fromkeys((r["text"],fingerprint(t)) for r in rows for t in r["tools"]),src["values"],strict=True))
    hit, valid = [], []
    for r in rows:
        tokens_ = tokens(r["text"],lang)
        predictions = [resolve(tokens_,lang,tool,raw[r["text"],fingerprint(tool)]) for tool in r["tools"]]
        flags = [assess(r,p) for p in predictions]
        hit.append([x["hit"] for x in flags])
        valid.append([x["valid"] for x in flags])
    return np.array(hit),np.array(valid)


if __name__=="__main__":
    CACHE.mkdir(parents=True,exist_ok=True)
    for lang in ("en","ru"):
        decode_all(lang)


def natural(lang):
    """The training split only, using the same ten candidates per row as development."""
    from toodles.corpus5 import training
    from random import Random
    rng=Random(1616)
    train,_=training(lang,extra=False)
    blocked={tuple(words(r["text"])) for r in data(lang)}
    rows=[]
    for c in train["natural"]:
        if tuple(words(c.text)) in blocked:
            continue
        exp=c.labels[-1]
        tools=list(c.tools)
        first=[t for t in tools if t["name"]==exp.get("tool")]
        tools=first+rng.sample([t for t in tools if t not in first],10-len(first))
        rng.shuffle(tools)
        rows.append(dict(text=c.text,expected=exp,tools=tools,source=0))
    return rows
