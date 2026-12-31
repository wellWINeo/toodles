"""English replay of the exact GigaAM-v4 weights used for Russian commands."""
from pathlib import Path
import argparse
import hashlib
from time import perf_counter

import numpy as np

from benchmarks.asr8 import audio, describe, errors, paired, raw, read, samples, write
from benchmarks.compare8 import assess, metrics
from toodles.data import words

CACHE = Path(".local/giga10")
OUT = Path("results/exp10")
CONTEXTS = (160,320,640)


def recognize(model, pcm):
    import torch

    model.stream.reset_state()
    x = np.frombuffer(pcm,"<i2").astype(np.float32)/32768.
    step = 2560
    total = 0.
    tracks = {name:dict(first=None, changes=0, text="") for name in ("raw","e2e")}
    for start in range(0,len(x)+step,step):
        end = min(start+step,len(x))
        final = start >= len(x)
        before = perf_counter()
        replies = model.stream.transcribe_partial(torch.from_numpy(x[start:end]),final=final)
        elapsed = perf_counter()-before
        total += elapsed
        for name, response in replies.items():
            track = tracks[name]
            track["text"] += response.text
            if not final and end<len(x) and response.text.strip():
                track["changes"] += 1
                if track["first"] is None:
                    track["first"] = end/16000
    for track in tracks.values():
        track.update(text=track["text"].strip().lower(), pcm=hashlib.sha256(pcm).hexdigest(),
                     total=total, flush=elapsed, seconds=len(x)/16000)
    return tracks


def capture():
    import torch
    from speech.ru.probe import RussianCTC
    torch.set_num_threads(3)
    model = RussianCTC()
    data = audio(samples())["vad"]
    prior = {r["key"]:r["pcm"] for r in read(Path("results/asr8/english.json"))["records"]["kroko-vad"]}
    assert {k:hashlib.sha256(v).hexdigest() for k,v in data.items()} == prior
    for ctx in CONTEXTS:
        model.stream.set_future_context_ms(ctx)
        recognize(model,raw(Path(".local/en/0.wav")))
        results = {}
        for k,pcm in data.items():
            results[k] = recognize(model,pcm)
            if len(results)%12 == 0:
                print(ctx, len(results),flush=True)
        write(CACHE/f"{ctx}.json", results)


def score():
    from toodles.runtime import Engine, default_tools

    items = samples()
    stt = read(Path("results/asr8/english.json"))
    ref = stt["records"]["kroko-vad"]
    tools = default_tools("en")
    assert stt["tools"] == tools
    session = Engine(normalize_timers=True).open("en",tools)
    report = {}
    for ctx in CONTEXTS:
        records = read(CACHE/f"{ctx}.json")
        for mode in ("raw","e2e"):
            rows = []
            for old in ref:
                key = old["key"]
                sample = items[key]
                row = records[key][mode].copy()
                assert row["pcm"] == old["pcm"] and old["uid"] == sample["uid"]
                text = row.pop("text")
                gold = words(sample["reference"])
                row.update(key=key, uid=sample["uid"], expected=sample["expected"],
                           predicted=session.predict(text), words=len(gold), edits=errors(gold,words(text)),
                           cyrillic=any("а"<=ch<="я" for ch in text), text_hash=hashlib.sha256(text.encode()).hexdigest())
                rows.append(row)
            stats = describe(rows)
            scores = metrics([assess(dict(tools=tools, expected=r["expected"]),r["predicted"]) for r in rows])
            delta = paired(ref,rows)
            name = f"{ctx}-{mode}"
            report[name] = dict(stats=stats, metrics=scores, comparison=delta, rows=rows)
            print(name, "WER",stats["wer"],"verbatim",stats["verbatim"],"hits",scores["hits"],"false",scores["neg_false"],
                  "Cyrillic",sum(r["cyrillic"] for r in rows),"RTF",stats["rtf"], "first",stats["first_p50_p95_s"],
                  "final",stats["flush_p50_p95_ms"],"delta",delta,flush=True)
    write(OUT/"giga.json",report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("capture","score"))
    if parser.parse_args().stage=="capture":
        capture()
    else:
        score()
