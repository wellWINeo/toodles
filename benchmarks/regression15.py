"""Existing EN project/official tasks as regression checks only."""
from pathlib import Path
from benchmarks import guard14,guard15,freeze15
from benchmarks.dev15 import OUT
from benchmarks.compare8 import inputs,save,metrics
from benchmarks.run11 import run,validate
from benchmarks.report9 import read
from benchmarks.tact10 import fingerprint


def regression():
    freeze15.verify()
    results={}
    engines={"14":guard14.Engine(),"15":guard15.Engine()}
    for split in ("massive","official"):
        rows=inputs(split)
        trials={"12.1":read(Path(f"results/exp12/{split}-fixed.json")),
                "TACT":dict(read(Path(f"results/exp8/tact-{split}.json")),input_hash=fingerprint(rows))}
        for k,engine in engines.items():
            trial=run(engine,"en",rows,"base")
            validate("en",rows,trial)
            save(OUT/f"{split}-{k}.json",trial)
            trials[k]=trial
        results[split]={}
        for name,trial in trials.items():
            validate("en",rows,trial)
            s=metrics(trial["results"])
            results[split][name]=s
            print(split,name,s["hits"],s["calls"],s["neg_false"],s["negatives"],s["neg_reject"])
    save(OUT/"regression.json",results)


if __name__=="__main__":
    regression()
