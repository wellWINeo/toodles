"""Vary only pre-speech silence. Try a short input buffer before opening the stream."""
import hashlib
from pathlib import Path

import numpy as np

from benchmarks.asr10 import PREVIOUS, ROOT, Transducer, audio, decode, raw, read, samples, write
from speech.en.transducer import RATE


def prefix(ms):
    return bytes(ms*RATE//1000*2)


def gate(pcm):
    """Keep 150 ms before the first 50 ms above RMS .012. No reference or STT feedback."""
    frame = RATE//20
    x = np.frombuffer(pcm, "<i2").astype(np.float32)/32768.
    frames = x.reshape(-1, frame)
    active = np.flatnonzero(np.mean(frames**2, axis=1) > .012**2)
    if not len(active):
        return pcm
    return pcm[max(0, int(active[0])-3)*frame*2:]


def variants(pcm):
    return ({f"pad{ms}": prefix(ms)+pcm for ms in (100, 250, 750, 1000, 1250, 1500)}
            | {"gate0": gate(pcm), "gate500": gate(prefix(500)+pcm)})


def run():
    baseline = read(PREVIOUS/"english.json")["records"]["kroko-vad"]
    pcm = audio(samples())["vad"]
    model = Transducer()
    decode(model, raw(Path(".local/en/0.wav")))
    results = {}
    for i, record in enumerate(baseline):
        key = record["key"]
        if hashlib.sha256(pcm[key]).hexdigest() != record["pcm"]:
            raise ValueError(f"Different source audio: {key}")
        for name, data in variants(pcm[key]).items():
            results.setdefault(name, {})[key] = decode(model, data)
        if (i+1) % 12 == 0:
            print(i+1, "groups decoded", flush=True)
    write(ROOT/"offsets.json", results)


if __name__ == "__main__":
    run()
