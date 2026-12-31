"""English STT ablation with the same 48 local SLURP test files and decoder."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter
import wave

import numpy as np

from benchmarks.slurp6 import errors
from speech.en.fetch import DATA_REV, FILES, REV, checksum
from speech.en.transducer import MODELS, RATE, Transducer

ROOT = Path(".local/asr8")
OUT = Path("results/asr8")
OLD = Path("results/exp6")
SYSTEMS = ("ctc", "libri", "kroko", "nemotron", "hybrid")
NEMO = dict(
    repo="csukuangfj2/sherpa-onnx-nemotron-speech-streaming-en-0.6b-560ms-int8-2026-04-25",
    rev="52056fdc070914a48dcd68b31b44d6a6f5b85902",
    flush=1.12,  # Two 560 ms chunks to avoid truncating partial windows on short clips.
    sha256={
        "encoder.int8.onnx": "7d932213491ad355c6e5576705dc3494731a52af87d7a1b954559340147909d8",
        "decoder.int8.onnx": "0be9702c2f427a2b6bb241d298e0d3836a558de1f5b9fd3018f1cce6e2b3fa98",
        "joiner.int8.onnx": "a35eac38a22ebceb04d230ed7afe0d68f446ba6914a036b97f14fece95967e23",
        "tokens.txt": "dc0b4584ab2e4ddbf888425c076c61b736e7356a015250db7d307e6f1a8188ff",
    })
PARAKEET = dict(
    repo="csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8",
    rev="c71fb9dd741f3f98f5149db796c59affd29341f3",
    sha256={
        "encoder.int8.onnx": "928beda4b0aeebed5f577a60d7047a798228073fc3d32782ed3e7526f5760353",
        "decoder.int8.onnx": "4d097bae3bac5c96018d5293ba39f1b657296102b142affda40378f38b020f41",
        "joiner.int8.onnx": "77a29f3e5ac7d37074e0af465391b80f314015d5b97f0f90c6c7767f1d56f428",
        "tokens.txt": "ec182b70dd42113aff6c5372c75cac58c952443eb22322f57bbd7f53977d497d",
    })


def paths_for(model, fetch=False):
    folder = ROOT/("nemotron" if model==NEMO else "parakeet")
    if fetch:
        folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, digest in model["sha256"].items():
        path = folder/name
        if fetch and not path.exists():
            tmp = path.with_suffix(path.suffix+".part")
            url = f"https://huggingface.co/{model['repo']}/resolve/{model['rev']}/{name}"
            subprocess.run(["curl", "-q", "--proto", "=https", "-fsSL", "--retry", "2",
                            "--max-time", "240", "-o", str(tmp), url], check=True)
            if checksum(tmp) != digest:
                raise ValueError(f"Bad download: {name}")
            tmp.replace(path)
        if checksum(path) != digest:
            raise ValueError(f"Unexpected model asset: {name}")
        paths[name.split(".")[0]] = str(path)
    return paths


class Nemotron(Transducer):
    """Same online greedy decoder and stream protocol used by Kroko."""
    def __init__(self):
        import sherpa_onnx
        self.net = sherpa_onnx.OnlineRecognizer.from_transducer(
            **paths_for(NEMO), num_threads=1, sample_rate=RATE, feature_dim=80, provider="cpu",
            enable_endpoint_detection=False, decoding_method="greedy_search")
        self.tail = np.zeros(round(RATE*NEMO["flush"]), np.float32)


class Hybrid:
    """Stream drafts through Kroko. At the endpoint, use exactly one full Parakeet pass."""
    def __init__(self):
        import sherpa_onnx
        self.drafter = Transducer("kroko")
        self.finalizer = sherpa_onnx.OfflineRecognizer.from_transducer(
            **paths_for(PARAKEET), num_threads=1, sample_rate=RATE, provider="cpu",
            model_type="nemo_transducer", decoding_method="greedy_search")

    def stream(self):
        return HybridStream(self)


class HybridStream:
    def __init__(self, model):
        self.draft = model.drafter.stream()
        self.finalizer = model.finalizer
        self.frames = []
        self.closed = False
        self.text = ""

    def push(self, samples, *, final=False):
        if self.closed:
            raise RuntimeError("Start a new stream")
        x = np.asarray(samples, dtype=np.float32)
        if x.size:
            self.frames.append(x.copy())
        if not final:
            updates = self.draft.push(x)
            self.text = self.draft.text
            return updates
        self.closed = True
        if not self.frames:
            return []
        stream = self.finalizer.create_stream()
        stream.accept_waveform(RATE, np.concatenate(self.frames))
        self.finalizer.decode_stream(stream)
        previous, self.text = self.text, stream.result.text.strip().lower()
        return [self.text] if self.text != previous else []


def read(path):
    return json.loads(path.read_text())


def write(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n")


def samples():
    pilot = {r["name"]: r["expected"] for r in read(OLD/"voice.json") if r["lang"] == "en"}
    items = {}
    for key, entry in read(Path("speech/en/commands.json")).items():
        items[key] = dict(group="pilot", path=Path(".local/en")/(key+".wav"),
                          reference=entry["reference"], expected=pilot[key],
                          uid=entry["slurp_id"], flac=entry["sha256"])
    for folder, set_name in (("slurp6", "slurp"), ("verify-en6", "verify_en")):
        path = Path(".local")/folder
        frozen = read(OLD/(set_name+".json"))
        if frozen["revision"] != DATA_REV or checksum(path/"plan.json") != frozen["selection_sha256"]:
            raise ValueError("SLURP plan changed")
        hashes = {e["row"]: e["sha256"] for e in frozen["samples"]}
        for r in read(path/"plan.json"):
            key = "slurp-"+str(r["row"])
            items[key] = dict(group=set_name, path=path/f"{r['row']}.wav", reference=r["text"],
                              expected=r["expected"], uid=r["uid"], flac=hashes[r["row"]])
    if len(items) != 48 or len({e["uid"] for e in items.values()}) != 48:
        raise ValueError("Expected 48 different SLURP IDs")
    for e in items.values():
        if checksum(e["path"].with_suffix(".flac")) != e["flac"]:
            raise ValueError(f"Source changed: {e['path']}")
    return items


def raw(path):
    with wave.open(str(path), "rb") as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (RATE, 1, 2):
            raise ValueError("Expected mono PCM16 at 16 kHz")
        return f.readframes(f.getnframes())


def audio(items):
    wav = {key: raw(e["path"]) for key, e in items.items()}
    if len(set(wav.values())) != 48:
        raise ValueError("Duplicated waveforms")
    encoded = {k: base64.b64encode(v).decode() for k,v in wav.items()}
    simulated = json.loads(subprocess.check_output(
        ["node", "benchmarks/asr8.mjs"], input=json.dumps(encoded).encode()))
    return {"wav": wav, "vad": {k: base64.b64decode(v) for k,v in simulated.items()}}


def decode(model, data):
    x = np.frombuffer(data, "<i2").astype(np.float32)/32768.
    stream = model.stream()
    text = ""
    first = None
    before = 0
    compute = 0.
    for start in range(0, len(x), 320):
        chunk = x[start:start+320]
        t = perf_counter()
        stream.push(chunk)
        compute += perf_counter()-t
        current = stream.text.strip().lower()
        if current != text and start+len(chunk) < len(x):
            before += 1
            if current and first is None:
                first = (start+len(chunk))/RATE
        text = current
    t = perf_counter()
    stream.push([], final=True)
    tail = perf_counter()-t
    return dict(pcm=hashlib.sha256(data).hexdigest(), seconds=len(x)/RATE, first=first,
                changes=before, flush=tail, total=compute+tail, text=stream.text.strip().lower())


def transcribe(name):
    streams = audio(samples())
    if name == "ctc":
        from speech.en.probe import MODEL, Zipformer
        for file, digest in FILES.items():
            if Path(file).name in (MODEL, "tokens.txt") and checksum(Path(".local/en")/Path(file).name) != digest:
                raise ValueError("Changed Zipformer CTC weights")
        model = Zipformer()
    elif name == "hybrid":
        model = Hybrid()
    else:
        model = Nemotron() if name == "nemotron" else Transducer(name)
    # Warm up on unrelated speech, without measuring model loading or first-run setup.
    decode(model, raw(Path(".local/en/0.wav")))
    for condition, files in streams.items():
        outputs = {key: decode(model, pcm) for key, pcm in files.items()}
        write(ROOT/f"{name}-{condition}.json", outputs)
        print(name, condition, len(outputs), "files processed", flush=True)


def describe(rows):
    from toodles.evaluate3 import measure

    s = measure([r["expected"] for r in rows], [r["predicted"] for r in rows])
    first = [r["first"] for r in rows if r.get("first") is not None]
    word_count = sum(r["words"] for r in rows)
    edits = sum(r["edits"] for r in rows)
    s.update(words=word_count, edits=edits, wer=edits/word_count,
             verbatim=sum(r["edits"] == 0 for r in rows))
    if "total" in rows[0]:
        seconds = sum(r["seconds"] for r in rows)
        s.update(seconds=seconds, before_end=len(first),
                 first_p50_p95_s=np.percentile(first, [50, 95]).tolist() if first else None,
                 flush_p50_p95_ms=(1000*np.percentile([r["flush"] for r in rows], [50,95])).tolist(),
                 rtf=sum(r["total"] for r in rows)/seconds)
    return s


def paired(before, after):
    # Bootstrap complete paired utterances. No claim of unseen speakers or domains.
    if [r["uid"] for r in before] != [r["uid"] for r in after]:
        raise ValueError("Unpaired conditions")
    delta_edits = np.array([a["edits"]-b["edits"] for b,a in zip(before, after)])
    words = np.array([r["words"] for r in before])
    def hit(r):
        return r["predicted"] == r["expected"]
    delta_hits = [int(hit(a))-int(hit(b)) for b,a in zip(before, after) if b["expected"]["status"]=="call"]
    indexes = np.random.default_rng(814).integers(len(before), size=(10000,len(before)))
    wer_delta = delta_edits[indexes].sum(1)/words[indexes].sum(1)
    return dict(wer_delta=float(delta_edits.sum()/words.sum()),
                wer_delta_interval=np.percentile(wer_delta, [2.5,97.5]).tolist(),
                fewer_edits=int((delta_edits < 0).sum()), more_edits=int((delta_edits > 0).sum()),
                gained=delta_hits.count(1), lost=delta_hits.count(-1))


def score():
    from toodles.runtime import Engine, default_tools, PACKAGE
    from toodles.data import words

    items = samples()
    files = audio(items)
    manifest = read(PACKAGE/"checksums.json")["en"]
    if any(checksum(PACKAGE/"en"/f) != sha for f, sha in manifest.items()):
        raise ValueError("Frozen weights required")
    tools = default_tools("en")
    model = Engine(normalize_timers=True).open("en", tools)
    records, stats = {}, {}
    predictions = {}
    def evaluate(name, outputs=None, pcm=None):
        records[name] = rows = []
        for key, sample in items.items():
            row = {} if outputs is None else outputs[key].copy()
            if pcm is not None and row["pcm"] != hashlib.sha256(pcm[key]).hexdigest():
                raise ValueError("Changed audio")
            text = row.pop("text", sample["reference"])
            if text not in predictions:
                predictions[text] = model.predict(text)
            ref = words(sample["reference"])
            row.update(key=key, uid=sample["uid"], group=sample["group"], expected=sample["expected"],
                       predicted=predictions[text], words=len(ref), edits=errors(ref, words(text)))
            rows.append(row)
        by_set = {group: describe([r for r in rows if r["group"] == group])
                  for group in ("pilot", "slurp", "verify_en")}
        stats[name] = dict(all=describe(rows), **by_set)
        print(name, stats[name]["all"], flush=True)
    evaluate("reference")
    for mode, pcm in files.items():
        for system in SYSTEMS:
            name = system+"-"+mode
            evaluate(name, read(ROOT/(name+".json")), pcm)
    comparisons = {}
    for mode in files:
        for system in ("nemotron","hybrid"):
            for before in ("kroko-"+mode, "reference"):
                after = system+"-"+mode
                comparisons[before+" to "+after] = paired(records[before], records[after])
    for system in SYSTEMS:
        comparisons[system+" wav to vad"] = paired(records[system+"-wav"], records[system+"-vad"])
    print(comparisons, flush=True)
    result = dict(dataset="marcel-gohsen/slurp", split="test", revision=DATA_REV, models={
        "ctc": dict(rev=REV, sha256=FILES), **{k: MODELS[k] for k in ("kroko","libri")},
        "nemotron": NEMO, "hybrid": dict(draft="kroko", final=PARAKEET)},
        weights=manifest, tools=tools, stats=stats, pairs=comparisons, records=records)
    write(OUT/"english.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("fetch", "score", *SYSTEMS))
    step = parser.parse_args().step
    if step == "fetch":
        paths_for(NEMO, True)
        paths_for(PARAKEET, True)
    elif step == "score":
        score()
    else:
        transcribe(step)
