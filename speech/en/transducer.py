"""Streaming CPU transducers. One model, fresh stream per utterance."""
import hashlib
from pathlib import Path
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT/".local/en-alt"
RATE = 16000
MODELS = {
    "kroko": dict(
        repo="csukuangfj/sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06",
        rev="572aaf4e2e0c603c3fc2a574d096e755a178faa1",
        flush=2.,
        sha256={
            "encoder.onnx": "d4881c57449d581e0770fd53fa66c2fdc6cd167d92ece7c715e603defc96d9d4",
            "decoder.onnx": "455ba38466fce8d5a57e7db68a323b684079ca4d9e1dd93a740d9b2429aae3b1",
            "joiner.onnx": "d406f616736350e2a7df3e39398b78eb2fc1a2ca6973a19d3853fa3227e25b52",
            "tokens.txt": "396dbeb5f4858875690716084f54e90d339679d0ba3e6b5b584f3d7589254d2d",
        }),
    "libri": dict(
        repo="csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26",
        rev="672fbf1b30579d6585301139bb363f42a0ad4a24",
        flush=.8,
        sha256={
            "encoder-epoch-99-avg-1-chunk-16-left-128.int8.onnx": "563fde436d16cf7607cf408cd6b30909819d03162652ef389c2450ced3f45ac1",
            "decoder-epoch-99-avg-1-chunk-16-left-128.onnx": "7bf787f90b194b307e5a4ad6a34fadb4e748304c35f78a8d66358a05b13ee6ef",
            "joiner-epoch-99-avg-1-chunk-16-left-128.int8.onnx": "d944208d660d67c8d72cd2acaeac971fa5ceb8c80e76c1968148846fedd6e297",
            "tokens.txt": "49e3c2646595fd907228b3c6787069658f67b17377c60aeb8619c4551b2316fb",
        }),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def assets(name, fetch=False):
    model = MODELS[name]
    folder = CACHE if name == "kroko" else CACHE/name
    if fetch:
        folder.mkdir(exist_ok=True, parents=True)
    paths = {}
    for filename, sha in model["sha256"].items():
        path = folder/filename
        if fetch and not path.exists():
            tmp = folder/(filename + ".part")
            url = f"https://huggingface.co/{model['repo']}/resolve/{model['rev']}/{filename}"
            subprocess.run(["curl", "-q", "--proto", "=https", "-fsSL", "--max-time", "120",
                            "--retry", "1", "-o", str(tmp), url], check=True)
            if digest(tmp) != sha:
                raise ValueError(f"Bad download: {filename}")
            tmp.replace(path)
        if digest(path) != sha:
            raise ValueError(f"Unexpected STT asset: {filename}")
        paths[filename.split("-")[0].split(".")[0]] = str(path)
    return paths


class Transducer:
    def __init__(self, name="kroko"):
        import sherpa_onnx
        self.net = sherpa_onnx.OnlineRecognizer.from_transducer(
            **assets(name), num_threads=1, sample_rate=RATE, feature_dim=80, provider="cpu",
            enable_endpoint_detection=False, decoding_method="greedy_search")
        self.tail = np.zeros(round(RATE * MODELS[name]["flush"]), np.float32)

    def stream(self):
        return Stream(self)


class Stream:
    def __init__(self, model):
        self.model = model
        self.state = model.net.create_stream()
        self.closed = False
        self.text = ""

    def push(self, samples, *, final=False):
        """Return changed, cumulative hypotheses. Read self.text after the last push."""
        if self.closed:
            raise RuntimeError("Start a new stream")
        x = np.asarray(samples, np.float32)
        if x.ndim != 1 or not np.isfinite(x).all() or np.abs(x).max(initial=0) > 1:
            raise ValueError("Expected normalized mono PCM")
        if x.size:
            self.state.accept_waveform(RATE, x)
        if final:
            self.closed = True
            self.state.accept_waveform(RATE, self.model.tail)
            self.state.input_finished()
        updates = []
        while self.model.net.is_ready(self.state):
            self.model.net.decode_stream(self.state)
            value = self.model.net.get_result(self.state).strip().lower()
            if value != self.text:
                self.text = value
                updates.append(value)
        return updates
