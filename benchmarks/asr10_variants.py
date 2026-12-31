"""Exploratory paired ablations for the unchanged streaming Kroko weights."""
import hashlib
from pathlib import Path

import numpy as np

from benchmarks.asr10 import PREVIOUS, ROOT, Transducer, audio, decode, raw, read, samples, write
from speech.en.transducer import MODELS, RATE, assets


class Beam(Transducer):
    def __init__(self, paths):
        import sherpa_onnx
        self.net = sherpa_onnx.OnlineRecognizer.from_transducer(
            **assets("kroko"), num_threads=1, sample_rate=RATE, feature_dim=80, provider="cpu",
            enable_endpoint_detection=False, decoding_method="modified_beam_search",
            max_active_paths=paths)
        self.tail = np.zeros(round(RATE*MODELS["kroko"]["flush"]), np.float32)


def run():
    baseline = read(PREVIOUS/"english.json")["records"]["kroko-vad"]
    pcm = audio(samples())["vad"]
    models = {"padded": Transducer(), "beam4": Beam(4), "beam12": Beam(12)}
    for model in models.values():
        decode(model, raw(Path(".local/en/0.wav")))
    results = {name: {} for name in models}
    for i, record in enumerate(baseline):
        key = record["key"]
        if hashlib.sha256(pcm[key]).hexdigest() != record["pcm"]:
            raise ValueError(f"Different source audio: {key}")
        order = list(models)
        shift = i%len(order)
        for name in order[shift:]+order[:shift]:
            prefix = bytes(RATE) if name == "padded" else b""  # 500 ms, mono PCM16.
            results[name][key] = decode(models[name], prefix+pcm[key])
    write(ROOT/"variants.json", results)


if __name__ == "__main__":
    run()
