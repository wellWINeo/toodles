"""Reproduce the v0.2 external Golos check from local artifacts only.

Use the main interpreter for freeze and score, and the isolated RU interpreter
for extract. The reference manifest digest is locked before GigaAM is loaded.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".local/golos6"
FROZEN = CACHE / "frozen.json"
OUT = ROOT / "results/exp6/golos.json"
SHARDS = ("d1bcd8dbcaf74eb62300d9e007e5fd4de50290c8b8089bdda9147def46428a6d",
          "8f1d6e4d5ba06ab92787b509fb267fad221a4eba9e52bdc6d4b8d11f224d2ced")
LOCK = "32f0da7fa1b7dd8a58e87a7af22f702d9fbbf66a35c4ec90a46e56e5e226010c"
# Hand labels based exclusively on the original transcriptions. Keys use
# zero-based shard and row, with the original inflection for copied slots.
TIMERS = {"0-199": 310, "0-396": 7200, "0-1189": 3600, "0-2463": 3600,
          "0-2603": 1500, "0-2790": 240, "1-82": 1505, "1-1066": 86400}
CLOCKS = {"0-11": "дубае", "0-358": "тюмени", "0-527": "екатеринбурге", "0-1100": "талица",
          "0-2094": "омске", "1-1407": "перми", "1-2904": "астрахани"}
WEATHER = {"0-341": "сочи", "0-1885": "ставрополе", "1-1987": "питере", "1-2142": "барнаул"}
NEGATIVES = {
    "alarm_change": "0-29 0-49 0-441 0-1396 0-2133 0-2676",
    "timer_query_or_change": "0-1422 0-1897 1-953 1-1348 1-2324 1-2687 1-2742",
    "brightness_or_subzone": "0-950 0-1103 0-1298 1-1191 1-1839",
    "relative_volume": "0-1862 1-783 1-928 1-934 1-2716",
    "meta_question": "0-1019 0-3117",
}


def selection():
    rows = {}
    def add(tool, slot, values):
        for uid, value in values.items():
            rows[uid] = (tool, dict(status="call", tool=tool, arguments={slot: value} if slot else {}))
    add("set_timer", "seconds", TIMERS)
    add("get_local_time", "place", CLOCKS)
    add("get_weather", "place", WEATHER)
    add("tell_joke", None, dict.fromkeys(["0-267", "0-2306", "1-1942"]))
    add("list_alarms", None, dict.fromkeys(["0-1365", "0-2596"]))
    add("define_word", "word", {"1-3075": "шатапнись"})
    for group, ids in NEGATIVES.items():
        for uid in ids.split():
            rows[uid] = group, {"status": "no_call"}
    assert len(rows) == 50
    return rows


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def references():
    import pyarrow.parquet as pq
    refs = {}
    for shard, expected in enumerate(SHARDS):
        path = ROOT / f".local/ru/golos{shard}.parquet"
        if digest(path) != expected:
            raise ValueError(f"Unexpected shard {shard}")
        rows = pq.ParquetFile(path).read(columns=["transcription"])["transcription"]
        refs.update({f"{shard}-{i}": text.as_py() for i, text in enumerate(rows)})
    print(json.dumps({k: refs[k] for k in selection()}, ensure_ascii=False))


def freeze():
    from toodles.corpus5 import training
    from toodles.data import words
    refs = json.loads(subprocess.check_output([ROOT / ".local/ru/venv/bin/python", "-B",
                                               "-m", "benchmarks.golos6", "references"], cwd=ROOT))
    training_sets, _ = training("ru")
    def key(text):
        return re.sub(r"^(?:(?:сбер|салют|джой|афина|пожалуйста) )+", "", " ".join(words(text)))
    excluded = {key(" ".join(c.chunks[:i])) for part in training_sets.values()
                for c in part for i in (1, 2, 3)}
    pilot = json.loads((ROOT / ".local/ru/golos/manifest.json").read_text())
    assert len(pilot) == 9
    excluded.update(key(c["reference"]) for c in pilot)
    prior = {f"{c['shard']}-{c['index']}" for c in pilot}
    manifest = []
    for uid, (group, label) in selection().items():
        text = refs[uid]
        if uid in prior or key(text) in excluded:
            raise ValueError(f"Overlap {uid}: {text}")
        excluded.add(key(text))
        manifest.append(dict(uid=uid, group=group, reference=text, expected=label))
    data = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
    sha = hashlib.sha256(data).hexdigest()
    if sha != LOCK:
        raise ValueError("Reference set changed")
    CACHE.mkdir(parents=True, exist_ok=True)
    FROZEN.write_bytes(data)
    print(sha, len(manifest), {k: len(v) for k,v in training_sets.items()})


def locked():
    if digest(FROZEN) != LOCK:
        raise ValueError("Run freeze first with the pinned transcripts")
    return json.loads(FROZEN.read_text())


def extract():
    rows = locked()
    import pyarrow.parquet as pq
    import torch
    from speech.ru.probe import RussianCTC, mono, extract as transcribe, checked
    torch.set_num_threads(3)
    model = RussianCTC()
    log = {}
    for shard in range(2):
        data = pq.ParquetFile(checked(f"golos{shard}.parquet")).read(columns=["audio", "transcription"])
        for row in rows:
            uid = row["uid"]
            n, i = map(int, uid.split("-"))
            if n != shard:
                continue
            assert data["transcription"][i].as_py() == row["reference"]
            raw = data["audio"][i].as_py()["bytes"]
            result = transcribe(model, mono(io.BytesIO(raw)), CACHE / f"{uid}.npz")
            log[uid] = dict(audio_sha256=hashlib.sha256(raw).hexdigest(), **result)
            print("Extracted", len(log), "of", len(rows), flush=True)
    assert len({x["audio_sha256"] for x in log.values()}) == len(rows)
    (CACHE / "extract.json").write_text(json.dumps(log, ensure_ascii=False, indent=2))


def measure(rows, method):
    pos = [r for r in rows if r["expected"]["status"] == "call"]
    neg = [r for r in rows if r["expected"]["status"] == "no_call"]
    return dict(n=len(rows), exact=sum(r["expected"] == r[method] for r in rows),
                positive=len(pos), hits=sum(r["expected"] == r[method] for r in pos),
                correct_route=sum(r["expected"]["tool"] == r[method].get("tool") for r in pos),
                positive_status=dict(Counter(r[method]["status"] for r in pos)),
                negative=len(neg), false_calls=sum(r[method]["status"] == "call" for r in neg),
                negative_status=dict(Counter(r[method]["status"] for r in neg)))


def score():
    from toodles.runtime import Engine, default_tools, PACKAGE
    from toodles.adapter import recording
    from toodles.data import words

    frozen = locked()
    logs = json.loads((CACHE / "extract.json").read_text())
    checksums = json.loads((PACKAGE / "checksums.json").read_text())["ru"]
    for filename, expected in checksums.items():
        if digest(PACKAGE / "ru" / filename) != expected:
            raise ValueError(f"Unverified model file {filename}")
    tools = default_tools("ru")
    model = Engine().open("ru", tools)
    rows = []
    for ref in frozen:
        uid = ref["uid"]
        log = logs[uid]
        packets, drafts = 0, []
        for elapsed, transcript, soft in recording(CACHE / f"{uid}.npz", model.vocab, "ru"):
            result = model.predict(transcript, soft)
            packets += 1
            if not drafts or result != drafts[-1]["prediction"]:
                drafts.append(dict(at_s=round(elapsed, 4), transcript=transcript, prediction=result))
        if words(transcript) != words(log["transcript"]) or not packets:
            raise ValueError(f"CTC replay mismatch at {uid}")
        rows.append(dict(**ref, packets=packets, transcript=transcript, audio_s=log["audio_s"],
                         audio_sha256=log["audio_sha256"], ctc=result, changes=drafts,
                         greedy=model.predict(transcript.split()),
                         reference_prediction=model.predict(ref["reference"])))
    metrics = {m: measure(rows, m) for m in ("ctc", "greedy", "reference_prediction")}
    summary = {k: measure([r for r in rows if r["group"] == k], "ctc")
               for k in sorted({r["group"] for r in rows})}
    report = dict(manifest_sha256=LOCK, shard_sha256=SHARDS, model_sha256=checksums,
                  tools=tools, metrics=metrics, by_group=summary,
                  transcript_matches=sum(words(r["transcript"]) == words(r["reference"]) for r in rows),
                  packets=sum(r["packets"] for r in rows),
                  audio_s=round(sum(r["audio_s"] for r in rows), 4), rows=rows)
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(metrics, summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("references", "freeze", "extract", "score"))
    step = parser.parse_args().step
    {"references": references, "freeze": freeze, "extract": extract, "score": score}[step]()
