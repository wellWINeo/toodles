"""Measure both fixed models on the second unseen action set."""
import numpy as np
from benchmarks import novel11,novel12
from benchmarks.compare8 import save, digest, inputs
from benchmarks.fit12 import OUT
from benchmarks.freeze11 import packages
from benchmarks.live11 import renamed
from benchmarks.report9 import read, map_rows
from benchmarks.run11 import run, validate, display, paired
from benchmarks.tact10 import fingerprint
from benchmarks.train11 import OUT as FIRST
from toodles.compact11 import Engine as Compact
from toodles.compact12 import Engine, EXTRA


def combined():
    all_sets = []
    data = {}
    for folder,src in ((FIRST,novel11),(OUT,novel12)):
        all_sets.extend(src.cases("en"))
    def catalog(lang):
        return novel11.catalog(lang)+novel12.catalog(lang)
    for k in ("TACT","mid","low","high","zero","open"):
        predictions=[]
        for folder in (FIRST,OUT):
            tag = k if folder==FIRST else "old-"+k
            file = "tact-en.json" if k=="TACT" else f"en-{tag}.json"
            predictions.extend(read(folder/file)["results"])
        data[k] = dict(input_hash=fingerprint(all_sets),results=predictions)
    return {k:paired("en",all_sets,data["TACT"],data[k],catalog) for k in data if k!="TACT"}


def main():
    manifest = read(OUT/"manifest.json")
    assert manifest["packages"]==packages()
    models = {"old":Compact(),"new":Engine()}
    summaries = {}
    for lang in ("en","ru"):
        assert digest(EXTRA/f"{lang}.json")==manifest["verifier"][lang]
        sample=novel12.cases(lang)
        anonymous=[dict(r,**dict(zip(("tools","expected"),renamed(r["tools"],r["expected"])))) for r in sample]
        logs = {}
        if lang=="en":
            logs["TACT"]=read(OUT/"tact-en.json")
            validate(lang,sample,logs["TACT"])
        for variant,net in models.items():
            main = "mid" if variant=="old" else "balanced"
            for arm in dict.fromkeys((main,"renamed","low","mid","high","zero","open","oracle")):
                tag = ("old-" if variant=="old" else "")+arm
                data = sample if arm!="renamed" else anonymous
                result = run(net,lang,data,main if arm=="renamed" else arm)
                if arm!="oracle":
                    validate(lang,data,result)
                if arm=="renamed":
                    source = map_rows(logs[tag.replace("renamed",main)]["results"])
                    output = map_rows(result["results"])
                    same = sum(renamed(r["tools"],source[r["id"]]["prediction"])[1]==output[r["id"]]["prediction"]
                               for r in sample)
                    result["summary"]["same"]=same
                    if variant=="new":
                        assert same==len(sample)
                logs[tag]=result
                save(OUT/f"{lang}-{tag}.json",result)
                display(lang,tag,result["summary"])
        diffs = {k+"→"+v:paired(lang,sample,logs[k],logs[v],novel12.catalog)
                 for k in ("old-mid","TACT") if k in logs for v in ("old-mid","balanced","mid","low","high","zero","open")
                 if k!=v}
        summaries[lang]=dict(stats={k:v["summary"] for k,v in logs.items()},paired=diffs)
        save(OUT/"summary.json",summaries)
    for split in ("massive","official"):
        result=run(models["new"],"en",inputs(split),"balanced")
        save(OUT/f"{split}-balanced.json",result)
        summaries[split]=dict(stats=dict(balanced=result["summary"]))
        display("en/"+split,"balanced",result["summary"])
    summaries["combined11"]=combined()
    save(OUT/"summary.json",summaries)


if __name__=="__main__":
    main()
