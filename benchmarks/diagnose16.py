"""Check singleton invariance and replay streaming prefixes without execution."""
from argparse import ArgumentParser
from time import perf_counter
import numpy as np
from benchmarks.compare8 import save,assess,percentiles
from benchmarks.run14 import config
from benchmarks.report9 import map_rows,read
from benchmarks.tact10 import fingerprint
from benchmarks.dev16 import tokens
from toodles.data import words
from toodles.runtime import routing_text


def analyze(version,lang,prefixes):
    module,source,freeze,model,_=config(version)
    freeze.verify()
    engine=model()
    folder=module.OUT
    sample=source.cases(lang)
    entries=map_rows(read(folder/f"{lang}-strict.json")["results"])
    baseline=read(folder/f"{lang}-baseline.json")["summary"]["hits"]
    sessions={}
    solo={t["name"]:engine.open(lang,[t]) for t in source.catalog(lang)}
    hits,errors,traces,elapsed=[],[],[],[]
    gaps=[]
    null_scores=[]
    for r in sample:
        key=fingerprint(r["tools"])
        if key not in sessions:
            sessions[key]=engine.open(lang,r["tools"])
        session=sessions[key]
        row=entries[r["id"]]
        text=routing_text(tokens(r["text"],lang),lang)
        scores,null,active,_=session.selector.scores(text)
        null_scores.append(null)
        for t,score in zip(r["tools"],scores,strict=True):
            vector,empty,live,_=solo[t["name"]].selector.scores(text)
            gaps.append((abs(score-vector[0]),abs(null-empty)))
            assert live==active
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
        # In 18+ also measure the entire reachable set, including below the
        # frozen threshold. No cutoff obtained here is deployed or refitted.
        possible=row
        if version>=18 and trace["reason"]=="no_call":
            cut=session.selector.threshold
            try:
                session.selector.threshold=-np.inf
                possible=assess(r,session.predict(r["text"]))
            finally:
                session.selector.threshold=cut
        if possible["hit"] or possible["false"]:
            value=trace["candidates"][0]["score"]
            (hits if possible["hit"] else errors).append(value)
        traces.append(dict(id=r["id"],group=r["group"],steps=len(draft),
            early_call=any(x["valid"] for x in draft),early_hit=any(x["hit"] for x in draft),
            stable=bool(draft and draft[-1]["hit"] and row["hit"]),
            final_hit=row["hit"],final_reject=row["reject"],active=active,
            no_call_score=null,top_margin=float(scores.max())))
        if version>=20:
            traces[-1].update(pair_null=null,independent_margin=float(scores.max()),
                              no_call_score=trace.get("no_call_score",null),
                              top_margin=trace["candidates"][0]["score"] if trace["candidates"] else float(scores.max()))
        if version>=18:
            traces[-1].update(eligible_hit=possible["hit"],eligible_false=possible["false"],
                              reason=trace["reason"],candidates=trace["candidates"])
    hits.sort(reverse=True)
    errors.sort(reverse=True)
    gaps=np.array(gaps)
    assert np.isfinite(gaps).all() and gaps.max()<1e-8
    assert np.ptp(null_scores)>0.
    report=dict(input_hash=fingerprint(sample),hits=len(hits),false=len(errors),
        baseline_hits=baseline,pairs=len(gaps),equal=int((gaps.max(axis=1)==0).sum()),
        max_margin_delta=float(gaps[:,0].max()),max_null_delta=float(gaps[:,1].max()),
        unique_null_scores=len(set(null_scores)),
        max_hits_tightening_to_11=sum(v>errors[11] for v in hits) if len(errors)>11 else len(hits),
        min_false_tightening_for_baseline=sum(v>=hits[baseline-1] for v in errors) if len(hits)>=baseline else None)
    if version>=18:
        report["max_hits_at_11"]=report.pop("max_hits_tightening_to_11")
        report["min_false_for_baseline"]=report.pop("min_false_tightening_for_baseline")
        report["reachable_hits"]=report.pop("hits")
        report["reachable_false"]=report.pop("false")
        report.update(hits=sum(t["hit"] for t in entries.values()),false=sum(t["false"] for t in entries.values()))
    report["prefixes"]=dict(steps=len(elapsed),ms=percentiles(elapsed) if elapsed else None,rows=traces)
    report["groups"]={}
    for g in ("call","near","missing","cancel","negated"):
        rows=[r for r in traces if r["group"]==g]
        report["groups"][g]=dict(n=len(rows),**{k:sum(r[k] for r in rows) for k in (
            "early_call","early_hit","stable","final_hit","final_reject")})
    print(version,lang,{k:v for k,v in report.items() if k not in ("prefixes","input_hash","groups")},flush=True)
    save(folder/f"{lang}-diagnostic.json",report)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--version",type=int,choices=(16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35),default=16)
    version=parser.parse_args().version
    for lang in ("en","ru"):
        analyze(version,lang,version!=17)

