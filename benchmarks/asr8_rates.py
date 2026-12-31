"""Vary only the simulated microphone sample rate before the real client worklet."""
import base64
import hashlib
import json
import math
import subprocess
import sys

import numpy as np

from benchmarks.asr8 import OUT, RATE, ROOT, Transducer, decode, errors, raw, read, samples, write
from toodles.data import words


def resampled(rate):
    """Run in the existing SciPy environment. Keep float32 until the browser's PCM16 conversion."""
    from scipy.signal import resample_poly
    ratio = math.gcd(rate, RATE)
    encoded = {}
    for key, row in samples().items():
        signal = np.frombuffer(raw(row["path"]), "<i2").astype(np.float32)/32768.
        high = resample_poly(signal, rate//ratio, RATE//ratio)
        encoded[key] = base64.b64encode(high.astype("<f4").tobytes()).decode()
    return json.dumps(encoded).encode()


def capture(rate):
    signal = subprocess.check_output([".local/ru/venv/bin/python", "-B", "-m",
                                      "benchmarks.asr8_rates", "--resample", str(rate)])
    data = subprocess.check_output(["node", "benchmarks/asr8.mjs", str(rate), "--f32"], input=signal)
    return {key:base64.b64decode(value) for key,value in json.loads(data).items()}


def run():
    cases = samples()
    base = read(ROOT/"kroko-vad.json")
    model = Transducer("kroko")
    report = {}
    for rate in (16000, 44100, 48000):
        rendered = capture(rate)
        outputs = {key:decode(model, data) for key,data in rendered.items()}
        rows = []
        for key, case in cases.items():
            ref = words(case["reference"])
            earlier = words(base[key]["text"])
            current = words(outputs[key]["text"])
            if rate == RATE and (hashlib.sha256(rendered[key]).hexdigest() != base[key]["pcm"] or earlier != current):
                raise ValueError(f"Unexpected change in 16 kHz control: {key}")
            length = len(rendered[key])
            rows.append(dict(key=key, pcm=outputs[key]["pcm"], words=len(ref), edits=errors(ref,current),
                             delta=errors(ref,current)-errors(ref,earlier), changed=current != earlier,
                             seconds=outputs[key]["seconds"], cut=length<len(raw(case["path"])),
                             end_shifted=outputs[key]["seconds"] != base[key]["seconds"]))
        write(ROOT/f"kroko-rate{rate}.json", outputs)
        delta = np.asarray([r["delta"] for r in rows])
        word_counts = np.asarray([r["words"] for r in rows])
        indices = np.random.default_rng(814).integers(len(rows),size=(10000,len(rows)))
        diffs = delta[indices].sum(1)/word_counts[indices].sum(1)
        edits = sum(r["edits"] for r in rows)
        summary = dict(n=len(rows), words=int(word_counts.sum()), edits=edits, wer=edits/int(word_counts.sum()),
                       verbatim=sum(r["edits"] == 0 for r in rows), changed=sum(r["changed"] for r in rows),
                       fewer_edits=int((delta<0).sum()), more_edits=int((delta>0).sum()),
                       cut=sum(r["cut"] for r in rows), end_shifted=sum(r["end_shifted"] for r in rows),
                       wer_delta_interval=np.percentile(diffs,[2.5,97.5]).tolist())
        report[str(rate)] = dict(summary=summary, rows=rows)
        print(rate, summary, flush=True)
    write(OUT/"rates.json",report)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--resample"]:
        sys.stdout.buffer.write(resampled(int(sys.argv[2])))
    else:
        run()
