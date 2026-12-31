"""Reproduce the external test without training or selecting operating points."""
from argparse import ArgumentParser

from benchmarks import novel13, novel14
from benchmarks.audit11 import audit
from benchmarks.compare8 import GIT_REV, HF_REV, metrics, save
from benchmarks import dev14
from benchmarks import freeze14
from benchmarks.guard14 import Base, Engine
from benchmarks.live11 import renamed
from benchmarks.report9 import both_correct, map_rows, read
from benchmarks.run11 import display, paired, run, validate
from benchmarks.tact10 import fingerprint
from toodles.data import words

ARMS=("baseline","strict","threshold","cautious","robust","recall")
PROBES=("renamed","single","wrong-single","absent","no-rival")
LANGS=("en","ru")
ROLES=(("plain","mined"),("mined","matched"),("target","mined"),("positive","plain"),
       ("old","strict"),("disabled","strict"),("samecut","strict"),("oldslots","strict"),("nofloor","strict"))
OPERATION=(("plain","mined"),("mined","matched"),("old","strict"),("disabled","strict"),
           ("samecut","strict"),("oldslots","strict"))
MENUS=(("nofilter","strict"),("retain","strict"),("fixed","nested"),
       ("nested","hard"),("nested","scope"),("nested","sparse"))
SUPPORT=(("noexpert","strict"),("nofloor","strict"),("raw26","strict"),("topic","paired"),
         ("topic","context"),("context","mixed"))
TRAINING=(("local","strict"),("plain","hard"),("random","hard"),("hard","close"),
          ("reject","hard"),("noaux","hard"),("hard","properties"),("nofacets","strict"))
DISTINCTIONS=(("uncoupled","direct"),("direct","recent"),("scope","presence"),("nofacets","strict"))
AGREEMENT=(("blend","strict"),("scores","intent"),("intent","verify"),("verify","full"),
           ("full","focus"),("average","strict"))
CONTRAST=(("plain","paired"),("paired","relative"),("relative","drop"),("nopair","drop"),
          ("paired","strict"),("plain","strict"))
MINING=(("base","strict"),("base","top1"),("random","top1"),("random2","top2"),
        ("randomneg","reject"),("random2","strict"),("randomneg","strict"))


def contrasts(version):
    return {18:MINING,20:CONTRAST,22:AGREEMENT,24:DISTINCTIONS,26:TRAINING,28:SUPPORT,30:MENUS,32:OPERATION,34:ROLES}[version-version%2]


class Threshold(Base):
    def __init__(self,frozen):
        super().__init__()
        self.cfg=frozen["models"]

    def open(self,lang,tools):
        session=super().open(lang,tools)
        session.selector.threshold=self.cfg[lang]["old_cut"]
        return session


def alternative(lang,rows,probe,source=novel14):
    if probe=="renamed":
        return [dict(r,**dict(zip(("tools","expected"),renamed(r["tools"],r["expected"])))) for r in rows]
    bank=[t["name"] for t in source.catalog(lang)]
    out=[]
    for r in rows:
        if r["group"]!="call":
            continue
        target=r["target"]
        other=bank[bank.index(target)^1]
        tools=[t for t in r["tools"] if {
            "single":t["name"]==target,"wrong-single":t["name"]==other,
            "absent":t["name"]!=target,"no-rival":t["name"]!=other,
        }[probe]]
        assert len(tools)==(1 if "single" in probe else 9)
        example=dict(r,tools=tools)
        if probe in ("absent","wrong-single"):
            example.update(group="absent",expected=dict(status="no_call"))
        out.append(example)
    assert len(out)==128
    return out


def config(version):
    if version==14:
        return dev14,novel14,freeze14,Engine,ARMS
    if version==15:
        from benchmarks import dev15,novel15,freeze15,guard15
        return dev15,novel15,freeze15,guard15.Engine,(*ARMS,"pool","prev")
    if version==16:
        from benchmarks import dev16,novel16,freeze16,pair16
        return dev16,novel16,freeze16,pair16.Engine,(*ARMS,"pool","prev","raw",*pair16.CONTROLS)
    if version==17:
        from types import SimpleNamespace
        from benchmarks import dev16,novel17,freeze16,pair16
        outputs=SimpleNamespace(OUT=dev16.OUT.parent/"exp17",data=dev16.data,natural=dev16.natural)
        return outputs,novel17,freeze16,pair16.Engine,(*ARMS,"pool","prev","raw",*pair16.CONTROLS)
    if 18<=version<=35:
        from types import SimpleNamespace
        from importlib import import_module
        generation=version-version%2
        dev=import_module(f"benchmarks.dev{26 if generation==28 else generation}")
        frozen=import_module(f"benchmarks.freeze{generation}")
        pair=import_module(f"benchmarks.pair{generation}")
        outputs=SimpleNamespace(OUT=dev.OUT.parent/f"exp{version}",data=dev.data,natural=dev.natural)
        arms=("baseline","strict","prev",*pair.CONTROLS,*pair.MODES[1:])
        return outputs,import_module(f"benchmarks.novel{version}"),frozen,pair.Engine,arms
    raise ValueError(version)


def overlaps(lang,version):
    module,source,_,_,_=config(version)
    catalogs=[(13,novel13),(14,novel14)]
    if version>=15:
        from benchmarks import novel15
        catalogs.append((15,novel15))
    if version>=16:
        from benchmarks import novel16
        catalogs.append((16,novel16))
    if version>=17:
        from importlib import import_module
        catalogs.extend((i,import_module(f"benchmarks.novel{i}")) for i in range(17,version+1))
    logs=audit(lang,catalogs)[version]
    dev=module.data(lang)
    if version>=16:
        dev+=module.natural(lang)
    names={t["name"] for r in dev for t in r["tools"]}
    descr={tuple(words(t["description"])) for r in dev for t in r["tools"]}
    texts={tuple(words(r["text"])) for r in dev}
    logs.update(dev_names=sum(t["name"] in names for t in source.catalog(lang)),
                dev_desc=sum(tuple(words(t["description"])) in descr for t in source.catalog(lang)),
                dev_text=sum(tuple(words(r["text"])) in texts for r in source.cases(lang)))
    assert not any(v for k,v in logs.items() if k!="rows_checked")
    return logs


def evaluate(version=14):
    module,source,freeze,model,arms=config(version)
    folder=module.OUT
    frozen=freeze.verify()
    engines={k:model(k) for k in arms[1:] if k not in ("threshold","prev")}
    if version>=18:
        engines.update(baseline=config(15)[3](),prev=config(version-version%2-2)[3]())
    else:
        if "prev" in arms:
            engines["prev"]=config(min(version-1,15))[3]()
        engines.update(baseline=Base(),threshold=Threshold(frozen))
    for lang in LANGS:
        rows=source.cases(lang)
        assert fingerprint(rows) in (folder/"dataset.md").read_text()
        if lang=="en":
            validate(lang,rows,read(folder/"tact-en.json"))
        for arm in arms:
            engine=engines[arm]
            result=run(engine,lang,rows,"base")
            validate(lang,rows,result)
            save(folder/f"{lang}-{arm}.json",result)
            display(lang,arm,result["summary"])
    for lang in LANGS:
        rows=source.cases(lang)
        for arm in ("strict","baseline")+(("prev",) if "prev" in arms else ()):
            engine=engines[arm]
            for probe in PROBES:
                batch=alternative(lang,rows,probe,source)
                test=run(engine,lang,batch,"base")
                validate(lang,batch,test)
                save(folder/f"{lang}-{arm}-{probe}.json",test)
                display(lang,arm+"-"+probe,test["summary"])
        test=run(engines["strict"],lang,[r for r in rows if r["group"]=="call"],"oracle")
        save(folder/f"{lang}-oracle.json",test)
    save(folder/"overlap.json",{lang:overlaps(lang,version) for lang in LANGS})


def checked(lang,rows,trial):
    validate(lang,rows,trial)
    logs=trial["results"]
    cases=map_rows(rows)
    assert all(r["group"]==cases[r["id"]]["group"] and r["target"]==cases[r["id"]]["target"] for r in logs)
    stats=dict(**metrics(logs),query_ms=trial["summary"]["query_ms"],
               groups={g:metrics([r for r in logs if r["group"]==g]) for g in sorted({r["group"] for r in logs})})
    if any(r["group"]=="missing" for r in logs):
        stats["both"]=both_correct(logs)
    assert all(trial["summary"].get(k,v)==v for k,v in stats.items())
    return stats


def summarize(version=14):
    module,source,freeze,_,arms=config(version)
    folder=module.OUT
    frozen=freeze.verify()
    output={}
    for lang in LANGS:
        rows=source.cases(lang)
        assert fingerprint(rows) in (folder/"dataset.md").read_text()
        trials={arm:read(folder/f"{lang}-{arm}.json") for arm in arms}
        if lang=="en":
            trials["TACT"]=read(folder/"tact-en.json")
            m=trials["TACT"]["meta"]
            assert (m["code"],m["weights"],m["bytes"])==(GIT_REV,HF_REV,2458093)
        stats={k:checked(lang,rows,t) for k,t in trials.items()}
        for k,v in stats.items():
            assert v["calls"]==128 and v["negatives"]==224
            display(lang,k,v)
        probes={}
        for arm in ("strict","baseline")+(("prev",) if "prev" in arms else ()):
            probes[arm]={}
            for p in PROBES:
                result=read(folder/f"{lang}-{arm}-{p}.json")
                subset=alternative(lang,rows,p,source)
                tally=checked(lang,subset,result)
                if p=="renamed":
                    original=map_rows(trials[arm]["results"])
                    blind=map_rows(result["results"])
                    tally["same"]=sum(renamed(r["tools"],original[r["id"]]["prediction"])[1]
                                      ==blind[r["id"]]["prediction"] for r in rows)
                probes[arm][p]=tally
        oracle=checked(lang,[r for r in rows if r["group"]=="call"],read(folder/f"{lang}-oracle.json"))
        diff={f"{k}→{arm}":paired(lang,rows,trials[k],trials[arm],source.catalog)
              for k in ("baseline","TACT","prev") if k in trials for arm in arms if arm!=k}
        if version>=18:
            for a,b in contrasts(version):
                diff[f"{a}→{b}"]=paired(lang,rows,trials[a],trials[b],source.catalog)
        elif version>=16:
            for a,b in (("binary","fixed"),("fixed","explicit"),("explicit","strict"),
                        ("noaux","strict"),("binary","strict")):
                diff[f"{a}→{b}"]=paired(lang,rows,trials[a],trials[b],source.catalog)
        targets={arm:dict(accuracy=s["hits"]>=stats["baseline"]["hits"],false=s["neg_false"]<=11)
                 for arm,s in stats.items()}
        output[lang]=dict(input_hash=fingerprint(rows),stats=stats,probes=probes,paired=diff,
                          targets=targets,oracle=oracle,primary=frozen["primary"])
    save(folder/"summary.json",output)
    return output


def main(version=14):
    parser=ArgumentParser()
    parser.add_argument("--summary-only",action="store_true")
    if not parser.parse_args().summary_only:
        evaluate(version)
    summarize(version)


if __name__=="__main__":
    main()
