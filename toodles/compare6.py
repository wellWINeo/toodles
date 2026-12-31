"""Before opening blind, compare width, slot heads and deterministic constraints."""
from pathlib import Path
import json

from . import holdout4, corpus3, real4
from .codec3 import text_rows
from .evaluate3 import measure, write_csv
from .evaluate5 import selection, decode, load_net, ROOT
from .ground import resolve
from .probes3 import timer_probes, change
from .route5 import OUT, Index
from .semantic4 import Semantic

DEST=Path("results/exp6")
METHOD="anchored"


def constrain(lang, groups, picks, preds):
    return [resolve(t,lang,tools[p-1],raw) if p else raw
            for (t,tools,_),p,raw in zip(groups,picks,preds,strict=True)]


def run():
    DEST.mkdir(exist_ok=True,parents=True)
    net=Semantic(bits=4)
    output=[]
    for lang in ("ru","en"):
        model=json.loads((OUT/f"{lang}-router.json").read_text())["model"]
        index=Index(OUT/f"{lang}-index.npz")
        models=[load_net(path.parent) for path in sorted(ROOT.glob(lang+"-*-mix-*/train.json"))]
        known=corpus3.dataset(lang)
        sets={"challenge":holdout4.samples(lang)["challenge"],"known":known["test"],
              "reordered":change(known["test"],"fields",lang),"unseen":known["unseen"],
              "domains":known["domains"],"real_dev":real4.dataset(lang)["dev"],"timer":timer_probes(lang)}
        for key,cases in sets.items():
            drafts=key in ("challenge","known")
            inputs=list(text_rows(cases,drafts))
            picks=selection(lang,inputs,net,model,index,METHOD)
            expected=[c.labels[-1] for c in cases]
            for decoder,info in models:
                pred=decode(decoder,lang,inputs,picks)
                for mode,guesses in (("raw",pred),("typed",constrain(lang,inputs,picks,pred))):
                    final=guesses[2::3] if drafts else guesses
                    s=measure(expected,final)
                    row={k:info[k] for k in ("arch","width","lang","seed","params","train_s")}
                    row.update(split=key,method=METHOD,mode=mode,calls=s["calls"],hits=s["hits"],
                            selected=s["selected"],negative=s["negative"],false_calls=s["false_calls"],
                            draft=(sum(guesses[3*i:3*i+2]==list(c.labels[:2])
                                       for i,c in enumerate(cases)) if drafts else None),n=len(cases))
                    output.append(row)
            print(lang,key,"hits",[s["hits"] for s in output[-2*len(models):]],flush=True)
    write_csv(DEST/"dev.csv",output)


if __name__=="__main__":
    run()
