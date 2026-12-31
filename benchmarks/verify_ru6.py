"""One fixed follow-up on unused local Golos recordings. Run from repo root."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess

from .golos6 import SHARDS, digest, measure

CACHE = Path(".local/verify_ru6")
FROZEN = CACHE / "manifest.json"
OUT = Path("results/exp6/verify_ru.json")
LOCK = "866042dfdbbc6a81cd4f916334f44eb9ffbe68bd397d46569e3125b6ad135dad"


def call(tool, **args):
    return dict(status="call", tool=tool, arguments=args)


LABELS = {
    "0-1867": call("set_timer", seconds=60),
    "0-2222": call("set_timer", seconds=3400),
    "1-633": call("set_timer", seconds=480),
    "0-1794": call("get_local_time", place="москве"),
    "1-608": call("get_local_time", place="днепродзержинске"),
    "1-1050": call("get_local_time", place="талице"),
    "1-189": call("get_weather", place="турции"),
    "1-1106": call("get_weather", place="мальдивах"),
    "0-1861": call("tell_joke"),
    "1-3046": call("set_volume", percent=100),
    **{uid: {"status": "no_call"} for uid in
       "0-885 0-1675 0-1730 0-1926 0-2006 1-381 1-440 1-2214 1-2715 1-3003".split()},
}


def shards():
    import pyarrow.parquet as pq
    for shard, expected in enumerate(SHARDS):
        path = Path(f".local/ru/golos{shard}.parquet")
        if digest(path) != expected:
            raise ValueError(f"Unknown shard {shard}")
        yield shard, pq.ParquetFile(path)


def references():
    refs = {}
    for shard, source in shards():
        table = source.read(columns=["transcription"])
        refs.update({f"{shard}-{i}": item.as_py() for i, item in enumerate(table["transcription"])
                     if f"{shard}-{i}" in LABELS})
    print(json.dumps(refs))


def freeze():
    from toodles.corpus5 import training
    from toodles.data import words

    def key(text):
        return re.sub(r"^(?:(?:сбер|салют|джой|афина|пожалуйста) )+", "", " ".join(words(text)))
    refs = json.loads(subprocess.check_output([".local/ru/venv/bin/python", "-B", "-m",
                                               "benchmarks.verify_ru6", "references"]))
    train, _ = training("ru")
    seen = {key(" ".join(c.chunks[:i])) for part in train.values() for c in part for i in (1, 2, 3)}
    prior = json.loads(Path("results/exp6/golos.json").read_text())["rows"]
    prior += json.loads(Path(".local/ru/golos/manifest.json").read_text())
    ids = {r["uid"] if "uid" in r else f"{r['shard']}-{r['index']}" for r in prior}
    assert len(ids) == 59 and ids.isdisjoint(LABELS)
    seen.update(key(r["reference"]) for r in prior)
    rows = []
    for uid, expected in LABELS.items():
        text = refs[uid]
        if key(text) in seen:
            raise ValueError("Text collision at " + uid)
        seen.add(key(text))
        rows.append(dict(uid=uid, reference=text, expected=expected))
    raw = (json.dumps(rows, indent=2, ensure_ascii=False) + "\n").encode()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != LOCK:
        raise ValueError("Changed inputs")
    CACHE.mkdir(parents=True, exist_ok=True)
    FROZEN.write_bytes(raw)
    print(sha)


def locked():
    if digest(FROZEN) != LOCK:
        raise ValueError("Manifest mismatch")
    return json.loads(FROZEN.read_text())


def extract():
    rows = locked()
    from speech.ru.probe import RussianCTC, mono, extract as transcribe
    import torch
    torch.set_num_threads(3)
    model = RussianCTC()
    log = {}
    for shard, source in shards():
        audio = source.read(columns=["audio"])["audio"]
        for r in rows:
            uid = r["uid"]
            n, i = map(int, uid.split("-"))
            if n == shard:
                raw = audio[i].as_py()["bytes"]
                result = transcribe(model, mono(io.BytesIO(raw)), CACHE / f"{uid}.npz")
                log[uid] = dict(audio_sha256=hashlib.sha256(raw).hexdigest(), **result)
                print("Extracted", len(log), flush=True)
    (CACHE / "extract.json").write_text(json.dumps(log))


def score():
    from toodles.runtime import Engine, default_tools, PACKAGE
    from toodles.adapter import recording
    from toodles.duration6 import normalize_duration
    from toodles.data import words

    checksums = json.loads((PACKAGE / "checksums.json").read_text())["ru"]
    for name, sha in checksums.items():
        if digest(PACKAGE / "ru" / name) != sha:
            raise ValueError(f"Different weights at {name}")
    frozen = locked()
    logs = json.loads((CACHE / "extract.json").read_text())
    old = json.loads(Path("results/exp6/golos.json").read_text())["rows"]
    hashes = {row["audio_sha256"] for row in old}
    tools = default_tools("ru")
    recognizer = Engine(normalize_timers=True).open("ru", tools)
    rows = []
    for item in frozen:
        uid = item["uid"]
        log = logs[uid]
        assert log["audio_sha256"] not in hashes
        hashes.add(log["audio_sha256"])
        packets, changes = 0, []
        for sec, text, matrix in recording(CACHE / f"{uid}.npz", recognizer.vocab, "ru"):
            prediction = recognizer.predict(text, matrix)
            packets += 1
            if not changes or changes[-1]["prediction"] != prediction:
                changes.append(dict(sec=round(sec, 4), transcript=text, prediction=prediction))
        assert packets == log["chunks"] and words(text) == words(log["transcript"])
        ref = item["reference"]
        rows.append(dict(**item, transcript=text, ctc=prediction, changes=changes, packets=packets,
                         audio_s=log["audio_s"], audio_sha256=log["audio_sha256"],
                         normalized_ctc=normalize_duration(text.split(), "ru") != text.split(),
                         normalized_ref=normalize_duration(words(ref), "ru") != words(ref),
                         reference_prediction=recognizer.predict(ref)))
    report = dict(manifest_sha256=LOCK, shard_sha256=SHARDS, normalize_timers=True,
                  model_sha256=checksums, tools=tools, packets=sum(r["packets"] for r in rows),
                  audio_s=round(sum(r["audio_s"] for r in rows), 4),
                  transcript_matches=sum(words(r["transcript"]) == words(r["reference"]) for r in rows),
                  metrics={k: measure(rows, k) for k in ("ctc", "reference_prediction")}, rows=rows)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(report["metrics"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", choices=("references", "freeze", "extract", "score"))
    step = p.parse_args().step
    {"references": references, "freeze": freeze, "extract": extract, "score": score}[step]()
