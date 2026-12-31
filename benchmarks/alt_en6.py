"""Two CPU streaming transducers and a paired text-only v0.2 evaluation."""
import argparse
import json
from time import perf_counter
import wave

import numpy as np

from speech.en.transducer import CACHE, MODELS, RATE, ROOT, Transducer, assets, digest

RESULT = ROOT/"results/exp6"


def files():
    for key in json.loads((ROOT/"speech/en/commands.json").read_text()):
        yield key, ROOT/".local/en"/(key+".wav")
    for record in json.loads((ROOT/".local/slurp6/plan.json").read_text()):
        key = str(record["row"])
        yield "slurp-"+key, ROOT/".local/slurp6"/(key+".wav")


def transcribe(name):
    if name == "ctc":
        from speech.en.probe import Zipformer
        model = Zipformer()
    else:
        model = Transducer(name)
    records = {}
    for key, path in files():
        with wave.open(str(path), "rb") as f:
            if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (RATE, 1, 2):
                raise ValueError("Expected mono PCM16 at 16 kHz")
            x = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(np.float32)/32768.
        stream = model.stream()
        text, first, compute = "", None, 0.
        for start in range(0, len(x), 320):
            chunk = x[start:start+320]
            now = perf_counter()
            events = stream.push(chunk)
            compute += perf_counter()-now
            if events:
                text = events[-1].partial if name == "ctc" else stream.text
                if text and first is None:
                    first = (start+len(chunk))/RATE
        now = perf_counter()
        events = stream.push([], final=True)
        flush = perf_counter()-now
        if name == "ctc":
            text = events[-1].partial if events else text
        else:
            text = stream.text
        records[key] = dict(text=text, pcm_sha256=digest(path), seconds=len(x)/RATE,
                            first=first, compute=compute+flush, flush=flush)
    (CACHE/f"{name}.json").write_text(json.dumps(records, indent=2)+"\n")
    print(name, len(records), "utterances")


def score():
    from benchmarks.slurp6 import errors
    from toodles.runtime import Engine, default_tools, PACKAGE
    from toodles.data import words
    from toodles.evaluate3 import measure

    expected = {r["name"]: r["expected"] for r in json.loads((RESULT/"voice.json").read_text())
                if r["lang"] == "en"}
    refs = {k: v["reference"] for k, v in json.loads((ROOT/"speech/en/commands.json").read_text()).items()}
    assert len(refs) == len(expected) == 12
    assert expected["slurp-10285"].get("arguments") == {"percent": 35}
    pilot = set(refs)
    for r in json.loads((ROOT/".local/slurp6/plan.json").read_text()):
        key = "slurp-" + str(r["row"])
        refs[key] = r["text"]
        expected[key] = r["expected"]
    assert len(refs) == 30
    manifest = json.loads((PACKAGE/"checksums.json").read_text())["en"]
    if any(digest(PACKAGE/"en"/f) != sha for f, sha in manifest.items()):
        raise ValueError("Frozen weights required")
    model = Engine().open("en", default_tools("en"))
    stats, records = {}, {}
    for name in ("ctc", *MODELS):
        inputs = json.loads((CACHE/f"{name}.json").read_text())
        stats[name], records[name] = {}, []
        for key, path in files():
            row = inputs[key].copy()
            if row["pcm_sha256"] != digest(path):
                raise ValueError("WAV mismatch")
            text = row.pop("text")
            ref = words(refs[key])
            pred = model.predict(text)
            row.update(key=key, expected=expected[key], predicted=pred, pilot=key in pilot,
                       words=len(ref), edits=errors(ref, words(text)))
            records[name].append(row)
        for group, subset in (("pilot", True), ("fresh", False), ("all", None)):
            rows = [r for r in records[name] if subset is None or r["pilot"] == subset]
            s = measure([r["expected"] for r in rows], [r["predicted"] for r in rows])
            first = [r["first"] for r in rows if r["first"] is not None and r["first"] < r["seconds"]]
            s.update(before_end=len(first), first_p50_p95_s=np.percentile(first, [50, 95]).tolist(),
                     flush_p50_p95_ms=(1000*np.percentile([r["flush"] for r in rows], [50,95])).tolist(),
                     wer=sum(r["edits"] for r in rows)/sum(r["words"] for r in rows),
                     rtf=sum(r["compute"] for r in rows)/sum(r["seconds"] for r in rows))
            stats[name][group] = s
            print(name, group, s["hits"], s["false_calls"], s["incomplete_neg"], s["before_end"],
                  s["first_p50_p95_s"], s["wer"], s["rtf"], s["flush_p50_p95_ms"], flush=True)
    file = RESULT/"alt_en.json"
    file.write_text(json.dumps(dict(models=MODELS, weights=manifest, stats=stats, records=records),
                               ensure_ascii=False, indent=2, allow_nan=False) + chr(10))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", choices=("fetch", "ctc", "alt", "score"))
    step = p.parse_args().step
    if step == "fetch":
        for name in MODELS:
            assets(name, True)
    elif step == "ctc":
        transcribe("ctc")
    elif step == "alt":
        for name in MODELS:
            transcribe(name)
    else:
        score()
