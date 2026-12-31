"""Evaluate the frozen dispatch rule when fewer alternatives are available."""
from argparse import ArgumentParser

from benchmarks import freeze30, guard15, pair28, pair30, small28
from benchmarks.compare8 import metrics, save
from benchmarks.dev30 import OUT
from benchmarks.report9 import read
from benchmarks.run11 import run, validate, paired
from benchmarks.run14 import config
from benchmarks.tact10 import fingerprint


def evaluate(version):
    freeze30.verify()
    dst, src, *_ = config(version)
    for lang in ("en", "ru"):
        engines = dict(baseline=guard15.Engine(), prev=pair28.Engine(), strict=pair30.Engine(),
                       without=pair30.Engine("without"), fixed=pair30.Engine("fixed"))
        results = {}
        for n in (2,4):
            rows = [r for r,_ in small28.submenus(src,lang,n)]
            results[n] = {}
            for tag, engine in engines.items():
                logs = run(engine,lang,rows,"base")
                validate(lang,rows,logs)
                results[n][tag] = logs["results"]
                stats = metrics(logs["results"])
                print(version,lang,n,tag,stats["hits"],stats["neg_false"],flush=True)
        save(dst.OUT/f"{lang}-submenus.json", results)


def combined(lang,n):
    rows, bank, logs = [], [], {}
    for version in (30,31):
        dst, src, *_ = config(version)
        part = [r for r,_ in small28.submenus(src,lang,n)]
        rows.extend(part)
        bank.extend(src.catalog(lang))
        for tag, trial in read(dst.OUT/f"{lang}-submenus.json")[str(n)].items():
            logs.setdefault(tag,[]).extend(trial)
    stats, forecasts = {}, {}
    for tag, trial in logs.items():
        stats[tag] = metrics(trial)
        forecasts[tag] = dict(input_hash=fingerprint(rows),results=trial)
        validate(lang,rows,forecasts[tag])
    deltas = {tag:paired(lang,rows,trial,forecasts["strict"],lambda _:bank)
              for tag,trial in forecasts.items() if tag!="strict"}
    return dict(stats=stats,paired=deltas)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--version",type=int,choices=(30,31))
    parser.add_argument("--report",action="store_true")
    args=parser.parse_args()
    if args.report:
        save(OUT/"submenus.json",{lang:{n:combined(lang,n) for n in (2,4)} for lang in ("en","ru")})
    else:
        for version in ([args.version] if args.version else [30,31]):
            evaluate(version)

