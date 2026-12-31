"""Evaluate alternate menu sizes on older catalogs. No tuning on these outcomes."""
from benchmarks import novel26,novel27,pair28,guard15,small28,freeze28
from benchmarks.fit28 import OUT
from benchmarks.report9 import read
from benchmarks.run11 import run,validate
from benchmarks.compare8 import save,metrics
from benchmarks.tact10 import fingerprint


def evaluate():
    freeze28.verify()
    parameters=read(OUT/"small-dev.json")
    results={}
    for lang in ("en","ru"):
        tables=results[lang]={}
        for n in (2,4):
            rows=[r for src in (novel26,novel27) for r,_ in small28.submenus(src,lang,n)]
            table=tables[n]=dict(input_hash=fingerprint(rows),stats={},predictions={})
            for k,engine in [("strict",pair28.Engine()),("local",small28.Engine(parameters[lang][str(n)])),
                             ("baseline",guard15.Engine())]:
                trial=run(engine,lang,rows,"base")
                validate(lang,rows,trial)
                stats=metrics(trial["results"])
                table["stats"][k]=stats
                table["predictions"][k]=[dict(id=r["id"],prediction=r["prediction"]) for r in trial["results"]]
                print(lang,n,k,stats["hits"],stats["neg_false"],stats["neg_attempt"],flush=True)
    return results


if __name__=="__main__":
    save(OUT/"small.json",evaluate())

