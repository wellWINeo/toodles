"""One fixed follow-up with Kroko only, no tuning or baseline search."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path

from benchmarks import slurp6
from speech.en.fetch import DATA_REV, checksum

ROOT = Path(".local/verify-en6")
OUT = Path("results/exp6/verify_en.json")
# Fixed by text and category, before any STT on this set.
ROWS = {63: 6730, 1483: 2405, 527: 12692, 1537: 12883, 1014: 1781, 4362: 10316,
        3338: 6670, 4168: 11916, 4412: 2464, 12963: 7057, 12986: 12041, 13165: 987,
        399: 12588, 884: 1458, 1071: 8757, 964: 1897, 1630: 3108, 5219: 3001}


def plan():
    # Reuse the same exclusion checks and deterministic order as slurp6.
    from toodles.real4 import _normalize
    seen = json.loads((slurp6.ROOT/"plan.json").read_text())
    ids = {r["uid"] for r in seen}
    texts = {_normalize(r["text"]) for r in seen}
    if ids.intersection(ROWS):
        raise ValueError("Reused SLURP ID")
    with configured():
        slurp6.plan()
    records = json.loads((ROOT/"plan.json").read_text())
    if texts.intersection(_normalize(r["text"]) for r in records):
        raise ValueError("Reused reference")
    for record in records:
        print(record["uid"], record["kind"], record["intent"])


@contextmanager
def configured():
    """Temporarily reuse the SLURP loader with a separate plan and cache."""
    saved = slurp6.ROWS, slurp6.ROOT, slurp6.OUT
    try:
        slurp6.ROWS, slurp6.ROOT, slurp6.OUT = ROWS, ROOT, OUT
        yield
    finally:
        slurp6.ROWS, slurp6.ROOT, slurp6.OUT = saved


def fetch():
    with configured():
        slurp6.fetch()


def stt():
    import numpy as np
    import wave
    from speech.en.transducer import Transducer
    model = Transducer("kroko")
    transcripts = {}
    for row in ROWS.values():
        stream = model.stream()
        with wave.open(str(ROOT/f"{row}.wav"), "rb") as wav:
            if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (16000, 1, 2):
                raise ValueError("Expected PCM16 mono 16kHz")
            while chunk := wav.readframes(320):
                stream.push(np.frombuffer(chunk, "<i2").astype(np.float32)/32768.)
        stream.push([], final=True)
        transcripts[str(row)] = stream.text
    (ROOT/"transcripts.json").write_text(json.dumps(transcripts)+"\n")


def score():
    from speech.en.transducer import MODELS
    from toodles.runtime import Engine, default_tools, PACKAGE
    from toodles.data import words
    from toodles.evaluate3 import measure
    from collections import Counter

    manifest = json.loads((PACKAGE/"checksums.json").read_text())["en"]
    if any(checksum(PACKAGE/"en"/f) != sha for f, sha in manifest.items()):
        raise ValueError("Frozen weights required")
    model = Engine().open("en", default_tools("en"))
    transcripts = json.loads((ROOT/"transcripts.json").read_text())
    samples = []
    for case in json.loads((ROOT/"plan.json").read_text()):
        row = case["row"]
        transcript = transcripts[str(row)]
        reference = words(case["text"])
        edits = slurp6.errors(reference, words(transcript))
        samples.append(dict(uid=case["uid"], row=row, intent=case["intent"], expected=case["expected"],
                            sha256=checksum(ROOT/f"{row}.flac"), words=len(reference), edits=edits,
                            text=model.predict(case["text"]), kroko=model.predict(transcript)))
    stats = {k: measure([s["expected"] for s in samples], [s[k] for s in samples])
             for k in ("text", "kroko")}
    result = dict(source="marcel-gohsen/slurp", revision=DATA_REV, split="test", lang="en",
                  selection_sha256=checksum(ROOT/"plan.json"), weights=manifest, stt=MODELS["kroko"],
                  wer=sum(s["edits"] for s in samples)/sum(s["words"] for s in samples),
                  verbatim=sum(not r["edits"] for r in samples), stats=stats, samples=samples)
    OUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["wer"], result["verbatim"], stats)
    print(Counter((s["text"]==s["expected"],s["kroko"]==s["expected"]) for s in samples))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    steps = dict(plan=plan, fetch=fetch, stt=stt, score=score)
    parser.add_argument("step", choices=steps)
    step = parser.parse_args().step
    if step != "plan" and checksum(ROOT/"plan.json") != (
            "3f4f2e762ea88bba61b3fb34ce2c90581475c33e6fa6744332659718e5fe0cba"):
        raise ValueError("Selection changed")
    steps[step]()
