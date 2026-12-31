"""Diagnostic upper bounds with a single scalar threshold, never model selection."""
from benchmarks.run14 import config
from benchmarks.compare8 import save,assess
from benchmarks.report9 import read,map_rows
from benchmarks.tact10 import fingerprint
from benchmarks.dev18 import OUT
from benchmarks.freeze18 import verify
from benchmarks.pair18 import Engine
from benchmarks.guard15 import Engine as Baseline


def bounds(rows,budget,target):
    # Rows with the same margin must be accepted or rejected together.
    hits=sorted((r["score"] for r in rows if r["hit"]),reverse=True)
    errors=sorted((r["score"] for r in rows if r["false"]),reverse=True)
    max_hits=sum(s>errors[budget] for s in hits) if len(errors)>budget else len(hits)
    minimum=sum(s>=hits[target-1] for s in errors) if len(hits)>=target else None
    return dict(max_hits=max_hits,min_false=minimum,reachable=len(hits))


def evaluate(lang,arm):
    engine=Baseline() if arm=="baseline" else Engine(arm)
    points=[]
    for version in (18,19):
        dst,source,_,_,_=config(version)
        original=map_rows(read(dst.OUT/f"{lang}-{arm}.json")["results"])
        sessions={}
        for r in source.cases(lang):
            key=fingerprint(r["tools"])
            if key not in sessions:
                session=engine.open(lang,r["tools"])
                cut=session.selector.threshold
                session.selector.threshold=-float("inf")
                sessions[key]=session,cut
            session,cut=sessions[key]
            trace={}
            pred=session.predict(r["text"],trace=trace)
            score=trace["candidates"][0]["score"] if trace["candidates"] else None
            expected=pred if score is not None and score>=cut else dict(status="no_call")
            assert expected==original[r["id"]]["prediction"],r["id"]
            outcome=assess(r,pred)
            if outcome["hit"] or outcome["false"]:
                assert score is not None
                points.append(dict(id=r["id"],score=score,hit=outcome["hit"],false=outcome["false"]))
    return points


def run():
    verify()
    results={}
    for lang in ("en","ru"):
        target=sum(read(config(v)[0].OUT/f"{lang}-baseline.json")["summary"]["hits"] for v in (18,19))
        results[lang]={}
        for arm in ("baseline","base","randomneg" if lang=="en" else "random2","strict"):
            points=evaluate(lang,arm)
            stats=bounds(points,22,target)
            print(lang,arm,stats,flush=True)
            results[lang][arm]=dict(target=target,budget=22,points=points,**stats)
    save(OUT/"frontier.json",results)


if __name__=="__main__":
    run()
