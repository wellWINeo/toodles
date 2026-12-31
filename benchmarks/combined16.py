"""Two held-out catalogs, with identical frozen models. Keep languages separate."""
from benchmarks.run14 import config,checked
from benchmarks import freeze16
from benchmarks.dev16 import OUT
from benchmarks.report9 import read,both_correct
from benchmarks.compare8 import metrics,save
from benchmarks.tact10 import fingerprint
from benchmarks.run11 import paired


def bound(lang):
    """Retrospective bounds, never a new operating point for the model."""
    hit,error=[],[]
    total=0
    for version in (16,17):
        folder=config(version)[0].OUT
        trial=read(folder/f"{lang}-diagnostic.json")
        total+=trial["baseline_hits"]
        rows={r["id"]:r["top_margin"] for r in trial["prefixes"]["rows"]}
        logs=read(folder/f"{lang}-strict.json")["results"]
        hit+= [rows[r["id"]] for r in logs if r["hit"]]
        error+= [rows[r["id"]] for r in logs if r["false"]]
    return dict(max_hits_tightening_to_22=sum(v>sorted(error,reverse=True)[22] for v in hit),
                min_false_preserving_baseline=sum(v>=sorted(hit,reverse=True)[total-1] for v in error))


def combined(lang):
    freeze16.verify()
    inputs=[]
    bank=[]
    reports={}
    for version in (16,17):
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
    comparisons=[("baseline","strict"),("prev","strict"),("TACT","strict"),("binary","strict"),
                 ("binary","fixed"),("fixed","explicit"),("explicit","strict"),("noaux","strict")]
    comparison={f"{a}→{b}":paired(lang,inputs,trials[a],trials[b],lambda _:bank)
                for a,b in comparisons if a in reports}
    tests={k:dict(accuracy=s["hits"]>=stats["baseline"]["hits"],false=s["neg_false"]<=22)
           for k,s in stats.items()}
    return dict(catalogs=[16,17],stats=stats,paired=comparison,targets=tests,bounds=bound(lang))


if __name__=="__main__":
    save(OUT/"combined.json",{l:combined(l) for l in ("en","ru")})

