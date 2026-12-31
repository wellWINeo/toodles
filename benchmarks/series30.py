"""Descriptive performance of each frozen primary on the next two unseen catalogs."""
from benchmarks.run14 import config,checked
from benchmarks.run11 import paired
from benchmarks.compare8 import metrics,save
from benchmarks.report9 import read,both_correct
from benchmarks.tact10 import fingerprint
from benchmarks.dev30 import OUT


def series(lang, last=30):
    logs={}
    rows=[]
    bank=[]
    reports={}
    keys=["baseline","strict"]+(["TACT"] if lang=="en" else [])
    for model in range(20,last+1,2):
        report=read(config(model)[0].OUT/"combined.json")[lang]
        reports[model]={}
        for key in keys:
            s=report["stats"][key]
            reports[model][key]={k:s[k] for k in ("hits","neg_false","neg_reject","both")}
        for i in [model,model+1]:
            module,src,frozen,_,_=config(i)
            assert frozen.verify()["primary"]=="strict"
            cases=src.cases(lang)
            summary=read(module.OUT/"summary.json")[lang]
            rows.extend(cases)
            bank.extend(src.catalog(lang))
            for key in keys:
                stem="tact-en" if key=="TACT" else f"{lang}-{key}"
                trial=read(module.OUT/f"{stem}.json")
                assert checked(lang,cases,trial)==summary["stats"][key]
                logs.setdefault(key,[]).extend(trial["results"])
    assert len({t["name"] for t in bank})==len(bank)==16*(last-18)
    assert len({r["id"] for r in rows})==len(rows)==352*(last-18)
    stats={k:dict(**metrics(v),both=both_correct(v)) for k,v in logs.items()}
    for k,s in stats.items():
        assert all(s[field]==sum(a[k][field] for a in reports.values()) for field in reports[20][k])
    h=fingerprint(rows)
    trial={key:dict(input_hash=h,results=sample) for key,sample in logs.items()}
    diffs={k:paired(lang,rows,v,trial["strict"],lambda _:bank)
           for k,v in trial.items() if k!="strict"}
    return dict(models=reports,summary=stats,differences=diffs,inputs=h)


if __name__=="__main__":
    save(OUT/"series.json",{lang:series(lang) for lang in ("en","ru")})

