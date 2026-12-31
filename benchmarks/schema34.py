"""Description sensitivity. Keep tool/argument identifiers, menus and commands fixed."""
from argparse import ArgumentParser
from pathlib import Path
from functools import partial

from benchmarks import natural34
from benchmarks.compare8 import save,metrics
from benchmarks.report9 import read


OUT=Path('results/exp34')
STYLES=('short','full')


def cases(lang,style):
    original=natural34.cases(lang)
    if style=='natural':
        return original
    assert style in STYLES
    def shape(obj):
        if isinstance(obj,dict):
            return {k:shape(v) for k,v in obj.items() if k!='description'}
        if isinstance(obj,list):
            return [shape(v) for v in obj]
        return obj
    tools=read(Path(__file__).with_name(style+'34.json'))[lang]
    assert shape(tools)==shape(natural34.catalog(lang))
    names={t['name']:t for t in tools}
    return [dict(r,tools=[names[t['name']] for t in r['tools']]) for r in original]


def summary(style,lang):
    from benchmarks.check34 import report
    result=report(lang,style,partial(cases,style=style))
    rows=cases(lang,style)
    simple={r["id"].rsplit("-",1)[0] for r in rows if r["group"]=="call" and
            all(len(x.split())==1 for x in r["expected"]["arguments"].values())}
    for k,data in result["stats"].items():
        stem="tact-en" if k=='TACT' else f"{lang}-{k}"
        logs=read(OUT/f"{style}-{stem}.json")["results"]
        data["single"]=metrics([r for r in logs if r["group"]!='near' and r['id'].rsplit('-',1)[0] in simple])
    return result


def report():
    return {s:{l:summary(s,l) for l in ('en','ru')} for s in ('natural',*STYLES)}


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--tact",action="store_true")
    parser.add_argument("--report",action="store_true")
    parser.add_argument("--style",choices=STYLES)
    args=parser.parse_args()
    if args.report:
        save(OUT/"schemas.json",report())
    else:
        for style in ([args.style] if args.style else STYLES):
            if args.tact:
                from benchmarks.tactnatural34 import run
                run(cases("en",style),OUT/f"{style}-tact-en.json")
            else:
                from benchmarks.check34 import evaluate
                for lang in ('en','ru'):
                    evaluate(lang,style,partial(cases,style=style))
