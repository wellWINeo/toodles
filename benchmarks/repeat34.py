"""One fixed version over all four independent catalogs to which it was applied."""
from benchmarks import freeze32,freeze34
from benchmarks.dev34 import OUT
from benchmarks.compare8 import metrics,save
from benchmarks.run14 import checked,config
from benchmarks.report9 import both_correct,read
from benchmarks.tact10 import fingerprint
from benchmarks.run11 import paired


def compare(lang,versions):
    freeze32.verify()
    freeze34.verify()
    rows=[]
    bank=[]
    reports={}
    for version in versions:
        dst,src,*_=config(version)
        part=src.cases(lang)
        rows+=part
        bank+=src.catalog(lang)
        names={"15":"baseline","32":"strict" if version<=33 else "prev"}
        if min(versions)>=34:
            names.update({"34":"strict","34-balanced":"balanced"})
        if lang=="en":
            names["TACT"]="TACT"
        for k,tag in names.items():
            name="tact-en" if tag=="TACT" else f"{lang}-{tag}"
            trial=read(dst.OUT/f"{name}.json")
            assert checked(lang,part,trial)==read(dst.OUT/"summary.json")[lang]["stats"][tag]
            reports.setdefault(k,[]).extend(trial["results"])
    assert len({r["id"] for r in rows})==len(rows)
    stats={k:dict(**metrics(v),both=both_correct(v)) for k,v in reports.items()}
    for k,s in stats.items():
        s["pass_false"]=bool(s["neg_false"]*20<=s["negatives"])
        s["pass_accuracy"]=bool(s["hits"]>=stats["15"]["hits"])
        if lang=="en":
            s["beat_tact"]=bool(s["hits"]>stats["TACT"]["hits"] and s["neg_false"]<stats["TACT"]["neg_false"])
    h=fingerprint(rows)
    logs={k:dict(input_hash=h,results=v) for k,v in reports.items()}
    diffs={a+"→"+b:paired(lang,rows,logs[a],logs[b],lambda _:bank)
           for a in ("TACT","15") if a in logs for b in ("32","34","34-balanced") if b in logs}
    return dict(catalogs=list(versions),inputs=h,stats=stats,paired=diffs)


def summary():
    return {tag:{lang:compare(lang,versions) for lang in ("en","ru")} for tag,versions in
            (("first",(32,33)),("next",(34,35)),("all",(32,33,34,35)))}


if __name__=="__main__":
    save(OUT/"repeat.json",summary())
