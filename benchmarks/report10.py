"""Re-use the offline paired explorer for new tools. No acoustic data embedded."""
import json
from pathlib import Path

import numpy as np

from benchmarks.compare8 import assess, metrics, save
from benchmarks.novel10 import cases,catalog
from benchmarks.report9 import both_correct,estimate,map_rows,paired,read
from benchmarks.tact10 import fingerprint,OUT


LABELS = {
    "base":"Toodles", "F":"Поиск (F)", "FN":"Поиск и штраф (FN)",
    "base-cal":"База с порогом", "F-cal":"F с порогом",
    "gate-cal":"Проверка лидера", "joint-cal":"Выбор из трёх",
    "positive-cal":"Без контрпримеров", "compact-cal":"Без MiniLM", "TACT":"TACT"
}


def summarize(lang):
    truth = cases(lang)
    names = [t["name"] for t in catalog(lang)]
    logs = {}
    stats = {}
    counts = {}
    for key in LABELS:
        if key=="TACT":
            if lang!="en":
                continue
            trial = read(OUT/"tact-en.json")
            assert trial["input_hash"]==fingerprint(truth)
            runs = trial["results"]
        else:
            runs = read(OUT/f"{lang}-{key}.json")
        logs[key] = map_rows(runs)
        assert len(logs[key])==len(truth)
        stats[key] = {**metrics(runs),"both":both_correct(runs)}
        counts[key] = {m:np.array([sum(r[m] for r in runs if r["target"] in names[j:j+2]) for j in range(0,12,2)])
                       for m in ("hit","false")}
    diffs = {}
    comparisons = [("base",b) for b in logs if b!="base"]+[("F-cal",b) for b in ("gate-cal","joint-cal","compact-cal")]
    if lang=="en":
        comparisons.extend([("TACT",b) for b in ("F","FN")])
    for a,b in comparisons:
        effect = {m:estimate([counts[b][m]-counts[a][m]],d) for m,d in (("hit",96),("false",168))}
        diffs[a+"→"+b] = dict(**effect,paired=paired(logs[a],logs[b]))
    save(OUT/f"{lang}-paired.json",diffs)
    rows = []
    for r in truth:
        row = {k:r[k] for k in ("id","target","text","group","expected")}
        row["catalog"] = [t["name"] for t in r["tools"]]
        row["pred"] = {}
        for key,index in logs.items():
            entry = index[r["id"]]
            answer = entry["prediction"]
            assert all(entry[k]==v for k,v in assess(r,answer).items())
            row["pred"][key] = dict(output=answer,hit=entry["hit"],false=entry["false"])
        rows.append(row)
    return dict(rows=rows,stats=stats)


def main():
    data = {lang:summarize(lang) for lang in ("ru","en")}
    template = Path("benchmarks/explorer9.html").read_text()
    # Keep one accessible set of controls for both experiments.
    start = template.index('<p class="note">')
    end = template.index('<h2>',start)
    template = template[:start]+"""<p class="note">F ищет примеры. FN дополнительно снижает балл за сходство с контрпримерами.
    Для следующих шести вариантов пороги выбраны на других функциях. «Оба верны» означает точный вызов и отказ
    на той же фразе после удаления функции. Ложный вызов проходит проверку схемы. Последний столбец учитывает только
    явный отказ, когда он требовался.</p>"""+template[end:]
    start,end = template.index("const model="),template.index("const size=")
    template = template[:start]+"const model=k=>("+json.dumps(LABELS,ensure_ascii=False)+")[k];\n"+template[end:]
    for old,new in (("ОПЫТЫ 8–9","ОПЫТ 10"),("Новые инструменты","Когда нужен отказ"),
                    ("p50, мс","Отказ / 168 ↑"),('s.ms[0].toFixed(1).replace(".",",")','s.neg_reject'),
                    ('models,"base"','models,l==="en"?"FN":"base"'),('?"TACT":"F"','?"TACT":"joint-cal"')):
        assert old in template
        template = template.replace(old,new)
    text = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    (OUT/"index.html").write_text(template.replace("/*DATA*/",text))


if __name__=="__main__":
    main()
