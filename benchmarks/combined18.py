"""Two held-out catalogs, with identical frozen models. Keep languages separate."""
from benchmarks.run14 import config,checked,contrasts
from benchmarks.dev18 import OUT
from benchmarks.report9 import read,both_correct,map_rows
from benchmarks.compare8 import metrics,save
from benchmarks.tact10 import fingerprint
from benchmarks.run11 import paired


def bound(lang,versions=(18,19)):
    """Retrospective bounds, never a new operating point for the model."""
    hit,error=[],[]
    total=0
    for version in versions:
        folder=config(version)[0].OUT
        trial=read(folder/f"{lang}-diagnostic.json")
        total+=trial["baseline_hits"]
        rows=trial["prefixes"]["rows"]
        hit.extend(r["top_margin"] for r in rows if r["eligible_hit"])
        error.extend(r["top_margin"] for r in rows if r["eligible_false"])
    limit=sorted(error,reverse=True)[22] if len(error)>22 else -float("inf")
    return dict(max_hits_at_22=sum(v>limit for v in hit),
                min_false_preserving_baseline=sum(v>=sorted(hit,reverse=True)[total-1] for v in error)
                if len(hit)>=total else None)


def errors(lang,versions=(18,19)):
    """Count near-twin substitutions and misses on formerly correct calls."""
    out=dict(missing=0,rival=0,new_missing=0,new_rival=0,dropped=0,leader=0,recoverable=0)
    for version in versions:
        dst,source,_,_,_=config(version)
        ids=[t["name"] for t in source.catalog(lang)]
        a,b=[map_rows(read(dst.OUT/f"{lang}-{k}.json")["results"]) for k in ("baseline","strict")]
        traces=map_rows(read(dst.OUT/f"{lang}-diagnostic.json")["prefixes"]["rows"])
        for r in source.cases(lang):
            uid=r["id"]
            old,new,t=a[uid],b[uid],traces[uid]
            if old["hit"] and new["reject"]:
                out["dropped"]+=1
                out["leader"]+=bool(t["candidates"] and t["candidates"][0]["name"]==r["target"])
                out["recoverable"]+=t["eligible_hit"]
            if new["false"] and r["group"]=="missing":
                other=ids[ids.index(r["target"])^1]
                twin=new["prediction"]["tool"]==other
                out["missing"]+=1
                out["rival"]+=twin
                if old["reject"]:
                    out["new_missing"]+=1
                    out["new_rival"]+=twin
    return out


def combined(lang,versions=(18,19)):
    config(versions[0])[2].verify()
    inputs=[]
    bank=[]
    reports={}
    for version in versions:
        module,source,_,_,arms=config(version)
        sample=source.cases(lang)
        inputs.extend(sample)
        bank.extend(source.catalog(lang))
        stats=read(module.OUT/"summary.json")[lang]["stats"]
        for key in (*arms,*(("TACT",) if lang=="en" else ())):
            name="tact-en" if key=="TACT" else f"{lang}-{key}"
            trial=read(module.OUT/f"{name}.json")
            assert checked(lang,sample,trial)==stats[key]
            reports.setdefault(key,[]).extend(trial["results"])
    assert len(set(t["name"] for t in bank))==len(bank)==32
    assert len(set(r["id"] for r in inputs))==len(inputs)==704
    print(lang,"hits, false, explicit rejection, both",flush=True)
    stats={}
    for key,logs in reports.items():
        stats[key]=dict(**metrics(logs),both=both_correct(logs),groups={
            g:metrics([r for r in logs if r["group"]==g]) for g in sorted({r["group"] for r in logs})})
        a=stats[key]
        print(key,a["hits"],a["neg_false"],a["neg_reject"],a["both"],flush=True)
    trials={key:dict(input_hash=fingerprint(inputs),results=logs) for key,logs in reports.items()}
    comparisons=[("baseline","strict"),("prev","strict"),("TACT","strict"),*(contrasts(versions[0]))]
    comparison={f"{a}→{b}":paired(lang,inputs,trials[a],trials[b],lambda _:bank)
                for a,b in comparisons if a in reports}
    tests={k:dict(accuracy=s["hits"]>=stats["baseline"]["hits"],false=s["neg_false"]<=22)
           for k,s in stats.items()}
    menus=[read(config(v)[0].OUT/"summary.json")[lang]["targets"] for v in versions]
    for k in tests:
        tests[k]["each_catalog"]=all(all(t[k].values()) for t in menus)
    if versions[0]>=20 and lang=="en":
        for k,r in stats.items():
            tests[k]["beats_tact"]=r["hits"]>stats["TACT"]["hits"] and r["neg_false"]<stats["TACT"]["neg_false"]
    return dict(catalogs=list(versions),stats=stats,paired=comparison,targets=tests,
                bounds=bound(lang,versions),errors=errors(lang,versions))


if __name__=="__main__":
    save(OUT/"combined.json",{l:combined(l) for l in ("en","ru")})

