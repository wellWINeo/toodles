"""Audit already fixed decisions. No operating point is computed or exported."""
from time import perf_counter
from benchmarks.compare8 import save,assess,percentiles
from benchmarks.run14 import config
from benchmarks.report9 import map_rows,read
from benchmarks.tact10 import fingerprint
from toodles.data import words


def analyze(version,lang,prefixes=False):
    module,source,freeze,model,_=config(version)
    freeze.verify()
    engine=model()
    folder=module.OUT
    sample=source.cases(lang)
    entries=map_rows(read(folder/f"{lang}-strict.json")["results"])
    baseline=read(folder/f"{lang}-baseline.json")["summary"]["hits"]
    sessions={}
    hits,errors=[],[]
    traces=[]
    elapsed=[]
    for r in sample:
        key=fingerprint(r["tools"])
        if key not in sessions:
            sessions[key]=engine.open(lang,r["tools"])
        session=sessions[key]
        row=entries[r["id"]]
        toks=words(r["text"])
        draft=[]
        if prefixes:
            for n in range(1,len(toks)):
                start=perf_counter()
                prediction=session.predict(" ".join(toks[:n]))
                elapsed.append((perf_counter()-start)*1000)
                draft.append(assess(r,prediction))
        trace={}
        got=session.predict(r["text"],trace=trace)
        assert got==row["prediction"]
        if row["hit"] or row["false"]:
            value=trace["candidates"][0]["score"]
            (hits if row["hit"] else errors).append(value)
        if prefixes:
            traces.append(dict(id=r["id"],group=r["group"],steps=len(draft),
                early_call=any(x["valid"] for x in draft),early_hit=any(x["hit"] for x in draft),
                stable=bool(draft and draft[-1]["hit"] and row["hit"]),
                final_hit=row["hit"],final_reject=row["reject"]))
    # The 12th most confident error must be rejected, including ties. Any
    # reduction of this cutoff can only add errors. This is a retrospective
    # bound for *one* threshold and is never used to set a model parameter.
    hits.sort(reverse=True)
    errors.sort(reverse=True)
    assert len(errors)>11 and len(hits)>=baseline
    report=dict(input_hash=fingerprint(sample),hits=len(hits),false=len(errors),
        baseline_hits=baseline,at_most_hits_with_11_false=sum(v>errors[11] for v in hits),
        at_least_false_preserving_baseline=sum(v>=hits[baseline-1] for v in errors))
    if prefixes:
        report["prefixes"]=dict(steps=len(elapsed),ms=percentiles(elapsed),rows=traces)
        report["groups"]={}
        for g in ("call","near","missing","cancel","negated"):
            rows=[r for r in traces if r["group"]==g]
            report["groups"][g]=dict(n=len(rows),**{k:sum(r[k] for r in rows) for k in (
                "early_call","early_hit","stable","final_hit","final_reject")})
    print(version,lang,{k:v for k,v in report.items() if k not in ("prefixes","input_hash")},flush=True)
    save(folder/f"{lang}-diagnostic.json",report)


if __name__=="__main__":
    for version in (14,15):
        for lang in ("en","ru"):
            analyze(version,lang,prefixes=version==15)

