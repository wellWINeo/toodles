"""Measure the joint call and an independent field-only diagnostic on dev splits."""
from pathlib import Path
import json

import mlx.core as mx
import numpy as np

from . import corpus3, holdout4, real4
from .codec3 import Batch, text_rows
from .evaluate3 import measure, predict, write_csv
from .model3 import Dynamic
from .probes3 import change, timer_probes
from .router4 import decision
from .route5 import OUT, Index, batch_scores
from .semantic4 import Semantic
from .train5 import ROOT


def load_net(path, half=False):
    meta=json.loads((path/"train.json").read_text())
    net=Dynamic(meta["arch"],meta["width"],argument_only=True)
    net.load_weights(str(path/"weights.safetensors"))
    if half:
        net.set_dtype(mx.float16)
    net.eval()
    return net,meta


def decode(net,lang,rows,choices,*,passes=None):
    """Optionally collect one example's raw field projections for the demo.

    Earlier passes are diagnostic readouts, not probabilities. Only the last
    pass determines the prediction before the separate grounding checks.
    """
    active=[(i,(tokens,(tools[p-1],),soft)) for i,((tokens,tools,soft),p)
            in enumerate(zip(rows,choices,strict=True)) if p>0]
    result=[{"status":"no_call"} for _ in rows]
    if active:
        indices,groups=zip(*active)
        data=Batch(groups,lang)
        data.inputs=(data.inputs[0],data.inputs[1][:,:1],*data.inputs[2:])
        if net.embed.weight.dtype == mx.float16:
            data.banks=tuple(v.astype(np.float16) if v.dtype==np.float32 else v for v in data.banks)
        if passes is None:
            preds,_=predict(net,data)
        else:
            if len(groups) != 1 or not len(groups[0][0]):
                raise ValueError("Pass readouts require one nonempty active example")
            cache = net.prepare(*map(mx.array, data.banks))
            ids = net(cache, *map(mx.array, data.inputs), return_passes=True)
            projections = [data.decode(step)[0] for step in ids.tolist()]
            passes.extend(p["arguments"].copy() for p in projections)
            preds = projections[-1:]
        for i,p in zip(indices,preds):
            result[i]=p
    return result


def selection(lang,groups,encoder,model,index,method):
    scores=batch_scores(model,index,encoder,[(" ".join(t),tools) for t,tools,_ in groups])
    return np.array([decision(s,model["thresholds"][method]) for s in scores[method]])


def force(cases):
    return [next((i for i,t in enumerate(c.tools,1) if t["name"]==c.labels[-1].get("tool")),0)
            for c in cases]


def compare(method="strict"):
    net=Semantic(bits=4)
    output=[]
    for lang in ("ru","en"):
        known=corpus3.dataset(lang)
        model=json.loads((OUT/f"{lang}-router.json").read_text())["model"]
        index=Index(OUT/f"{lang}-index.npz")
        # Width 128 belongs to the separate, paired experiment in compare6.
        models=[load_net(path.parent) for path in sorted(ROOT.glob(lang+"-*-256-*/train.json"))]
        groups={"challenge":holdout4.samples(lang)["challenge"],"known":known["test"],
                "reordered":change(known["test"],"fields",lang),"unseen":known["unseen"],
                "domains":known["domains"], "real_dev":real4.dataset(lang)["dev"],
                "timer":timer_probes(lang)}
        for key,cases in groups.items():
            drafts=key in ("challenge","known")
            inputs=list(text_rows(cases,drafts))
            picks=selection(lang,inputs,net,model,index,method)
            expected=[c.labels[-1] for c in cases]
            for decoder,info in models:
                oracle=decode(decoder,lang,inputs[2::3] if drafts else inputs,force(cases))
                all_preds=decode(decoder,lang,inputs,picks)
                final=all_preds[2::3] if drafts else all_preds
                score=measure(expected,final)
                row={k:info[k] for k in ("arch","width","lang","variant","seed","params","train_s")}
                row.update(split=key,method=method,oracle=measure(expected,oracle)["hits"],
                           calls=score["calls"],hits=score["hits"],selected=score["selected"],
                           negative=score["negative"],false_calls=score["false_calls"],
                           draft=(sum(all_preds[3*i:3*i+2]==list(c.labels[:2])
                                      for i,c in enumerate(cases)) if drafts else None),n=len(cases))
                output.append(row)
            print(lang,key,"hits/oracle",[(s["hits"],s["oracle"]) for s in output[-len(models):]],flush=True)
    write_csv(OUT/"decoders.csv",output)


if __name__=="__main__":
    compare()
