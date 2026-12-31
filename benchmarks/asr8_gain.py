"""Kroko input-level stress test, fixed WAV boundaries, synthetic attenuation."""
import numpy as np

from benchmarks.asr8 import OUT, ROOT, Transducer, decode, errors, raw, read, samples, write
from toodles.data import words


def volume(pcm, factor):
    a = np.frombuffer(pcm, "<i2").astype(np.float32)
    return np.rint(a*factor).clip(-32768,32767).astype("<i2").tobytes()


def run():
    model = Transducer("kroko")
    items = samples()
    wav = {key: raw(row["path"]) for key,row in items.items()}
    peak = [20*np.log10(abs(np.frombuffer(x, "<i2").astype(np.float32)/32768.).max()) for x in wav.values()]
    result = dict(peak_dbfs=[float(min(peak)),float(max(peak))], system="kroko", levels={})
    for level in (0,-20,-30,-40):
        scale = 10**(level/20)
        outputs, rows = {}, []
        for key, pcm in wav.items():
            heard = decode(model, volume(pcm,scale))
            outputs[key] = heard
            ref = words(items[key]["reference"])
            edits = errors(ref, words(heard["text"]))
            rows.append(dict(key=key, words=len(ref), edits=edits, first=heard["first"]))
        write(ROOT/f"kroko-gain{level}.json", outputs)
        count = sum(r["words"] for r in rows)
        edits = sum(r["edits"] for r in rows)
        summary = dict(words=count, edits=edits, wer=edits/count,
                       verbatim=sum(r["edits"]==0 for r in rows),
                       draft=sum(r["first"] is not None for r in rows))
        print(level, summary, flush=True)
        result["levels"][str(level)] = dict(summary=summary, rows=rows)
    if read(ROOT/"kroko-gain0.json").keys() != read(ROOT/"kroko-wav.json").keys():
        raise ValueError("Mismatched audio")
    write(OUT/"gain.json", result)


if __name__ == "__main__":
    run()
