"""One frozen-model evaluation. No training, threshold search or model selection."""
import json
import hashlib
from pathlib import Path
import time

from . import corpus3,holdout4,real4
from .evaluate import cases_for_speech
from .evaluate3 import measure,write_csv
from .probes3 import timer_probes
from .runtime import Engine,PACKAGE,default_tools


def evaluate(engine, lang, name, cases, drafts, outcomes):
    expected,predictions,hits=[],[],[]
    prev=None
    for c in cases:
        # Keep the actual public, per-request inference path (including rounding).
        if c.tools != prev:
            model=engine.open(lang,c.tools)
            prev=c.tools
        if drafts:
            seq=[model.predict(" ".join(c.chunks[:i])) for i in (1,2,3)]
            hits.append(int(seq[:2]==list(c.labels[:2])))
            p=seq[-1]
        else:
            p=model.predict(c.text)
        y=c.labels[-1]
        expected.append(y)
        predictions.append(p)
        outcomes.append(dict(lang=lang,split=name,kind=c.kind,hit=p==y,expected=y["status"],
                             got=p["status"],right_function=p.get("tool")==y.get("tool"),
                             drafts=hits[-1] if drafts else None))
    s=measure(expected,predictions)
    if drafts:
        s["draft"]=sum(hits)/len(hits)
    print(lang,name,s["hits"],s["calls"],s["false_calls"],s["negative"],flush=True)
    return dict(lang=lang,split=name,**s)


def speech(engine,lang):
    model=engine.open(lang,default_tools(lang))
    entries=[]
    for name,reference,expected,packets in cases_for_speech(lang,model.vocab):
        # The closed pilot vocabulary did not have 35. v0.2 can represent
        # this absolute volume request. Keep the historical scores unchanged.
        if name == "slurp-10285":
            expected = dict(status="call", tool="set_volume", arguments={"percent": 35})
        for t,text,soft in packets:
            current=model.predict(text,soft)
        greedy=model.predict(text.split())
        ref_prediction = model.predict(reference) if reference else None
        entries.append(dict(lang=lang,name=name,expected=expected,ctc=current,greedy=greedy,
                            reference_prediction=ref_prediction,packets=len(packets)))
    return entries


def speed(engine,lang):
    group=[c for c in corpus3.dataset(lang)["train"] if len(c.tools)==32 and c.labels[-1].get("tool")]
    tools=group[0].tools
    net=engine.open(lang,tools)
    timings=[]
    for i in range(-5,80):
        q=group[i%len(group)].text
        start=time.perf_counter_ns()
        result=net.predict(q)
        ms=(time.perf_counter_ns()-start)/1e6
        if i>=0:
            timings.append(dict(ms=ms,status=result["status"]))
    return timings


def run():
    manifest=json.loads((PACKAGE/"checksums.json").read_text())
    for lang,files in manifest.items():
        for name,expected in files.items():
            if hashlib.sha256((PACKAGE/lang/name).read_bytes()).hexdigest()!=expected:
                raise ValueError(f"Checksum mismatch: {lang}/{name}")
    root=Path("results/exp6")
    engine=Engine()
    metrics,outcomes,voice,benchmark=[],[],[],{}
    for lang in ("ru","en"):
        known=corpus3.dataset(lang)
        held=holdout4.samples(lang)
        natural=real4.dataset(lang)
        for key,cases in [("blind",held["blind"]),("real_test",natural["test"]),
                          ("challenge",held["challenge"]),("known",known["test"]),
                          ("unseen",known["unseen"]),("domains",known["domains"]),
                          ("timer",timer_probes(lang))]:
            metrics.append(evaluate(engine,lang,key,cases,key in ("blind","challenge","known"),outcomes))
        audio=speech(engine,lang)
        voice.extend(audio)
        for key in ("greedy","ctc"):
            metrics.append(dict(lang=lang,split=key,**measure([r["expected"] for r in audio],
                                                           [r[key] for r in audio])))
        benchmark[lang]=speed(engine,lang)
    write_csv(root/"final.csv",metrics)
    write_csv(root/"outcomes.csv",outcomes)
    (root/"voice.json").write_text(json.dumps(voice,ensure_ascii=False,indent=2)+"\n")
    (root/"latency.json").write_text(json.dumps(benchmark,indent=2)+"\n")


if __name__=="__main__":
    run()
