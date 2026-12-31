"""Exploratory field corrections, paired with the frozen predictions for experiment 12."""
from benchmarks import novel12
from benchmarks.compare8 import save, inputs
from benchmarks.fit12 import OUT
from benchmarks.live11 import renamed
from benchmarks.report9 import map_rows,read
from benchmarks.run11 import run, paired, validate
from toodles.fields12 import Engine


def main():
    report={}
    engine=Engine()
    for lang in ("en","ru","official","massive"):
        fresh = lang in ("en","ru")
        data = novel12.cases(lang) if fresh else inputs(lang)
        trial = run(engine,lang if fresh else "en",data,"balanced")
        before = read(OUT/f"{lang}-balanced.json")
        validate(lang,data,trial)
        prior = map_rows(before["results"])
        changed = [r["id"] for r in trial["results"] if prior[r["id"]]["prediction"]!=r["prediction"]]
        stats = trial["summary"]
        record=dict(changed=changed,summary=stats)
        if fresh:
            record["effect"]=paired(lang,data,before,trial,novel12.catalog)
            hidden = [dict(r,**dict(zip(("tools","expected"),renamed(r["tools"],r["expected"])))) for r in data]
            blind = run(engine,lang,hidden,"balanced")
            new = map_rows(blind["results"])
            orig = map_rows(trial["results"])
            assert all(renamed(r["tools"],orig[r["id"]]["prediction"])[1]==new[r["id"]]["prediction"] for r in data)
            if lang=="en":
                record["anonymous"]=paired(lang,hidden,read(OUT/"tact-renamed.json"),
                                             read(OUT/"en-renamed.json"),novel12.catalog)
        report[lang]=record
        print(lang,len(changed),stats["hits"],stats["neg_false"],stats.get("both"),flush=True)
        save(OUT/f"{lang}-fixed.json",trial)
    save(OUT/"fields.json",report)


if __name__=="__main__":
    main()
