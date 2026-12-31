"""Frozen candidates on new, language-aligned MASSIVE commands."""
from argparse import ArgumentParser

from benchmarks import natural34,freeze32,freeze34,guard15,pair32,pair34
from benchmarks.compare8 import save,metrics,GIT_REV,HF_REV
from benchmarks.dev34 import OUT
from benchmarks.run11 import run,validate
from benchmarks.report9 import read,paired,map_rows,both_correct
from benchmarks.tact10 import fingerprint


def evaluate(lang,style="natural",source=natural34.cases):
    freeze32.verify()
    freeze34.verify()
    cases=source(lang)
    for k,engine in (("15",guard15.Engine()),("32",pair32.Engine()),("34",pair34.Engine()),
                     ("34-balanced",pair34.Engine("balanced"))):
        trial=run(engine,lang,cases,"base")
        validate(lang,cases,trial)
        save(OUT/f"{style}-{lang}-{k}.json",trial)


def report(lang,style="natural",source=natural34.cases):
    cases=source(lang)
    logs={}
    stats={}
    names=["15","32","34","34-balanced"]+(["TACT"] if lang=="en" else [])
    for k in names:
        stem="tact-en" if k=="TACT" else f"{lang}-{k}"
        trial=read(OUT/f"{style}-{stem}.json")
        validate(lang,cases,trial)
        if k=="TACT":
            m=trial["meta"]
            assert (m["code"],m["weights"],m["bytes"])==(GIT_REV,HF_REV,2458093)
        rows=trial["results"]
        logs[k]=map_rows(rows)
        s=metrics(rows)
        assert all(trial["summary"][key]==v for key,v in s.items())
        groups={g:metrics([r for r in rows if r["group"]==g]) for g in sorted({r["group"] for r in rows})}
        stats[k]=dict(**s,both=both_correct(rows),groups=groups)
    diffs={a+"→"+b:paired(logs[a],logs[b]) for a in ("15","TACT") if a in logs
           for b in ("32","34","34-balanced")}
    return dict(inputs=fingerprint(cases),stats=stats,paired=diffs)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--report",action="store_true")
    args=parser.parse_args()
    if args.report:
        save(OUT/"natural.json",{l:report(l) for l in ("en","ru")})
    else:
        for l in ("en","ru"):
            evaluate(l)
