"""Generate paired action-level summaries and a self-contained results explorer."""
from pathlib import Path
import json

import numpy as np

from benchmarks.ablation9 import ARMS, OUT
from benchmarks.compare8 import OUT as TACT, assess, metrics, save
from benchmarks.novel8 import cases, catalog


def read(path):
    return json.loads(path.read_text())


def map_rows(records):
    keyed = {r["id"]:r for r in records}
    assert len(keyed) == len(records)
    return keyed


def paired(a,b):
    if set(a)!=set(b):
        raise ValueError("Unpaired cases")
    result = {}
    for key in ("hit","false"):
        result[key] = dict(gained=sum(not v[key] and b[i][key] for i,v in a.items()),
                           lost=sum(v[key] and not b[i][key] for i,v in a.items()))
    return result


def both_correct(records):
    """Same command, with the tool and without it. Require an explicit refusal."""
    pairs = {}
    for r in records:
        if r["group"] in ("call", "missing"):
            pair = r["id"].rsplit("-", 1)[0]
            pairs.setdefault(pair, {})[r["group"]] = r
    return sum(pair["call"]["hit"] and pair["missing"]["reject"] for pair in pairs.values())


def estimate(changes,denom):
    # Resample six whole action pairs, not individual utterances or translations.
    diff = np.array(changes, dtype=float).reshape(-1,6).mean(0)
    rng = np.random.default_rng(8149)
    samples = diff[rng.integers(6,size=(10000,6))].sum(1)
    return dict(count=float(diff.sum()), pp=round(float(diff.sum()*100/denom),2),
                interval=np.round(np.percentile(samples,[2.5,97.5])*100/denom,2).tolist())


def analyze(lang):
    truth = cases(lang)
    names = [t["name"] for t in catalog(lang)]
    logs = {k:map_rows(read(OUT/f"{lang}-{k}.json")) for k in ARMS}
    timing = {k:r["query_ms"] for k,r in read(OUT/f"{lang}.json")["stats"].items()}
    if lang=="en":
        t = read(TACT/"tact-novel_en.json")
        logs["TACT"] = map_rows(t["results"])
        timing["TACT"] = t["summary"]["query_ms"]
    rows, counts, stats = [], {}, {}
    for k,index in logs.items():
        stats[k] = dict(**metrics(list(index.values())), ms=timing[k], both=both_correct(index.values()),
                        by_group={g:metrics([r for r in index.values() if r["group"]==g])
                                  for g in sorted({r["group"] for r in index.values()})})
        counts[k] = {}
        for label in ("hit","false"):
            counts[k][label] = np.array([sum(r[label] for r in index.values() if r["target"] in names[j:j+2])
                                         for j in range(0,12,2)])
    for r in truth:
        row = {key:r[key] for key in ("id","target","text","group","expected")}
        row["catalog"] = [t["name"] for t in r["tools"]]
        row["pred"] = {}
        for k,index in logs.items():
            entry = index[r["id"]]
            answer = entry["prediction"]
            assert all(entry[key] == v for key,v in assess(r,answer).items())
            row["pred"][k] = dict(output=answer, hit=entry["hit"], false=entry["false"])
        rows.append(row)
    comparisons = {"base→"+k:[("base",k)] for k in logs if k!="base"}
    for factor in "FNR":
        comparisons["effect_"+factor] = [(a,b) for a in ARMS for b in ARMS
                                        if factor not in a and factor in b
                                        and b.replace(factor,"")==("" if a=="base" else a)]
        assert len(comparisons["effect_"+factor])==4
    comparisons["F→FR"] = [("F","FR")]
    differences = {"both_correct":{k:s["both"] for k,s in stats.items()}}
    for name,pairs in comparisons.items():
        diff = {m:estimate([counts[b][m]-counts[a][m] for a,b in pairs], denom)
                for m,denom in (("hit",96),("false",168))}
        diff["paired"] = {a+"→"+b:paired(logs[a],logs[b]) for a,b in pairs}
        differences[name] = diff
    save(OUT/f"{lang}-paired.json",differences)
    return dict(stats=stats,rows=rows)


def main():
    data = {lang:analyze(lang) for lang in ("en","ru")}
    text = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    template = Path("benchmarks/explorer9.html").read_text()
    (OUT/"index.html").write_text(template.replace("/*DATA*/",text))


if __name__=="__main__":
    main()
