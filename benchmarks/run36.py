"""Replay the three disclosed catalogs with optional, independently authored examples."""
from pathlib import Path
from collections import Counter
from argparse import ArgumentParser

from benchmarks import natural34,novel34,novel35,pair36,freeze36
from benchmarks.dev36 import OUT
from benchmarks.compare8 import save,metrics
from benchmarks.tact10 import fingerprint
from benchmarks.run11 import run,validate
from benchmarks.report9 import read,paired,map_rows,both_correct

SETS={"real":natural34,"34":novel34,"35":novel35}


def bank(key,lang):
    src=SETS[key]
    supplied=read(Path(f"benchmarks/support36-{key}.json"))[lang]
    assert set(supplied)=={t['name'] for t in src.catalog(lang)}
    test={pair36.normalize(r["text"],lang) for r in src.cases(lang)}
    out={}
    removed=Counter()
    for name,pairs in supplied.items():
        assert set(pairs)=={'yes','no'}
        out[name]={}
        for k,phrases in pairs.items():
            assert len(phrases)==4
            used=set()
            keep=[]
            for text in phrases:
                q=pair36.normalize(text,lang)
                if q in test:
                    removed[k]+=1
                elif q not in used:
                    keep.append(text)
                used.add(q)
            out[name][k]=keep[:3]
    pair36.examples(out,src.catalog(lang),lang)
    return out,dict(removed)


def prior(key,lang):
    if key=='real':
        return read(OUT.parent/'exp34'/f'natural-{lang}-32.json')
    return read(OUT.parent/f'exp{key}'/f'{lang}-prev.json')


def evaluate(key,lang):
    rows=SETS[key].cases(lang)
    hints,removed=bank(key,lang)
    print(key,lang,removed,flush=True)
    for mode in ('base',*pair36.MODES):
        engine=pair36.Engine('hard' if mode=='base' else mode)
        class WithExamples:
            def open(self,language,tools):
                return engine.open(language,tools,hints if mode!='base' else None)
        trial=run(WithExamples(),lang,rows,'base')
        validate(lang,rows,trial)
        trial["examples"]=None if mode=='base' else fingerprint(hints)
        if mode=='base':
            old=prior(key,lang)
            validate(lang,rows,old)
            assert all(a['prediction']==b['prediction'] for a,b in zip(trial['results'],old['results'],strict=True))
        save(OUT/f"{key}-{lang}-{mode}.json",trial)
        s=trial["summary"]
        print(key,lang,mode,s["hits"],s["neg_false"],s["query_ms"],flush=True)


def report(keys,lang):
    logs={}
    counts={}
    for key in keys:
        rows=SETS[key].cases(lang)
        hints,removed=bank(key,lang)
        counts[key]=dict(removed=removed,used={k:sum(len(p[k]) for p in hints.values()) for k in ('yes','no')})
        for mode in ('base',*pair36.MODES):
            trial=read(OUT/f"{key}-{lang}-{mode}.json")
            validate(lang,rows,trial)
            assert trial['examples']==(None if mode=='base' else fingerprint(hints))
            logs.setdefault(mode,[]).extend(trial['results'])
    stats={k:dict(**metrics(v),both=both_correct(v)) for k,v in logs.items()}
    paired_results={k:paired(map_rows(v),map_rows(logs['hard'])) for k,v in logs.items() if k!='hard'}
    return dict(stats=stats,paired=paired_results,counts=counts)


def summary():
    freeze36.verify()
    return {k:{lang:report(keys,lang) for lang in ('en','ru')}
            for k,keys in (('real',['real']),('catalogs',['34','35']))}


if __name__=="__main__":
    freeze36.verify()
    p=ArgumentParser()
    p.add_argument('--report',action='store_true')
    args=p.parse_args()
    if not args.report:
        for key in SETS:
            for lang in ('en','ru'):
                evaluate(key,lang)
    save(OUT/"summary.json",summary())
