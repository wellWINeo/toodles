"""New recordings for paired GigaAM 640 raw vs Kroko, no further model selection."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

from benchmarks import slurp6
from benchmarks.asr8 import audio, decode, describe, errors, paired, read, samples, write
from benchmarks.giga10 import OUT, recognize
from speech.en.fetch import DATA_REV, checksum
from toodles.data import words

ROOT = Path(".local/validate10")
RESULT = OUT/"confirm.json"
PLAN = OUT/"selection.json"
WANTED = dict(datetime_query=10, qa_definition=12, alarm_query=10, general_joke=1,
              alarm_set=4, alarm_remove=4, iot_hue_lightup=4, iot_hue_lightdim=2, audio_volume_down=1)


def select():
    from toodles import corpus5, real4
    from toodles.codec3 import target
    from toodles.runtime import default_tools
    from toodles.values3 import candidates
    prior = list(samples().values())
    ids = {e["uid"] for e in prior}
    blocked = {real4._normalize(e["reference"]) for e in prior}
    for lang in ("ru","en"):
        ids.update(int(row[0]) for row in real4._selected()[lang, "train"])
        mix,_ = corpus5.training(lang)
        for group in mix.values():
            for case in group:
                for i in range(len(case.chunks)):
                    blocked.add(real4._normalize(" ".join(case.chunks[:i+1])))
    labels = {int(row[0]): row[3:] for row in real4._selected()["en","test"]}
    candidates_by_text=[]
    offset = 0
    with (real4.ROOT/"slurp/test.jsonl").open() as stream:
        for x in map(json.loads,stream):
            uid = x["slurp_id"]
            text = real4._normalize(x["sentence"])
            if (uid in labels and uid not in ids and text not in blocked and x["intent"] in WANTED
                    and x["recordings"][0]["status"]=="correct" and text==labels[uid][0]):
                expected = labels[uid][2]
                target(default_tools("en"), candidates(words(text),"en"), expected)
                candidates_by_text.append(dict(uid=uid, row=offset, intent=x["intent"], text=text,expected=expected))
                blocked.add(text)
            offset += len(x["recordings"])
    print(Counter(r["intent"] for r in candidates_by_text))
    random.Random(4901).shuffle(candidates_by_text)
    items = [r for intent, n in WANTED.items() for r in [x for x in candidates_by_text if x["intent"]==intent][:n]]
    assert Counter(r["intent"] for r in items)==WANTED
    assert len(items)==len({r["uid"] for r in items})==48
    write(ROOT/"plan.json", items)
    plan = dict(data_rev=DATA_REV, selection=checksum(ROOT/"plan.json"),
                items=[dict(uid=r["uid"],row=r["row"],intent=r["intent"]) for r in items])
    if PLAN.exists() and read(PLAN)!=plan:
        raise ValueError("Fixed plan has changed")
    write(PLAN,plan)
    print(plan["selection"])


def load():
    if checksum(ROOT/"plan.json")!=read(PLAN)["selection"]:
        raise ValueError("Changed inputs")
    return read(ROOT/"plan.json")


def fetch():
    slurp6.ROOT, slurp6.OUT = ROOT, RESULT
    slurp6.ROWS = {r["uid"]:r["row"] for r in load()}
    slurp6.fetch()


def transcribe(backend):
    items = load()
    files = {str(r["uid"]):dict(path=ROOT/f"{r['row']}.wav") for r in items}
    streams = audio(files)["vad"]
    prior = {r["pcm"] for r in read(OUT/"giga.json")["640-raw"]["rows"]}
    if backend=="giga":
        import torch
        from speech.ru.probe import RussianCTC
        torch.set_num_threads(3)
        model = RussianCTC(context_ms=640)
    else:
        from speech.en.transducer import Transducer
        model = Transducer("kroko")
    outputs = {}
    for key, pcm in streams.items():
        row = recognize(model,pcm)["raw"] if backend=="giga" else decode(model,pcm)
        assert row["pcm"] not in prior
        outputs[key] = row
        if len(outputs)%12==0:
            print(backend,len(outputs),flush=True)
    write(ROOT/f"{backend}.json",outputs)


def score():
    from toodles.runtime import Engine, default_tools
    items = load()
    model = Engine(normalize_timers=True).open("en",default_tools("en"))
    table = {}
    stats = {}
    for system in ("gold","kroko","giga"):
        rows = []
        transcripts = read(ROOT/f"{system}.json") if system!="gold" else {}
        for case in items:
            key = str(case["uid"])
            record = transcripts.get(key,{}).copy()
            transcript = record.pop("text",case["text"])
            ref = words(case["text"])
            record.update(uid=case["uid"],words=len(ref),edits=errors(ref,words(transcript)),
                          expected=case["expected"],predicted=model.predict(transcript))
            rows.append(record)
        table[system] = rows
        stats[system] = describe(rows)
        print(system,stats[system])
    assert all(a["pcm"]==b["pcm"] for a,b in zip(table["kroko"],table["giga"],strict=True))
    delta = paired(table["kroko"], table["giga"])
    print(delta)
    info = [dict(uid=r["uid"],row=r["row"],sha256=checksum(ROOT/f"{r['row']}.flac")) for r in items]
    write(RESULT,dict(selection=read(PLAN)["selection"],samples=info,stats=stats,comparison=delta,records=table))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("plan","fetch","kroko","giga","score"))
    step = parser.parse_args().step
    if step in ("kroko","giga"):
        transcribe(step)
    else:
        dict(plan=select,fetch=fetch,score=score)[step]()
