"""Existing public tasks for regression checks. Held out from adapter training."""
from pathlib import Path
from benchmarks import pair22,freeze22
from benchmarks.dev22 import OUT
from benchmarks.compare8 import inputs,save,metrics
from benchmarks.run11 import run,validate
from benchmarks.report9 import read
from benchmarks.tact10 import fingerprint


def regression():
    freeze22.verify()
    results={}
    engines={k:pair22.Engine(k) for k in ("strict","blend","scores","verify")}
    for split in ("massive","official"):
        rows=inputs(split)
        trials={"12.1":read(Path(f"results/exp12/{split}-fixed.json")),
                "TACT":dict(read(Path(f"results/exp8/tact-{split}.json")),input_hash=fingerprint(rows)),
                "20":read(Path(f"results/exp20/{split}-strict.json")),
                "18":read(Path(f"results/exp18/{split}-strict.json")),
                "16":read(Path(f"results/exp16/{split}-strict.json")),
                "15":read(Path(f"results/exp15/{split}-15.json"))}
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
            print(split,name,s["hits"],s["calls"],s["neg_false"],s["negatives"],s["neg_reject"],flush=True)
    save(OUT/"regression.json",results)


if __name__=="__main__":
    regression()
