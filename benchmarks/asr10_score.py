"""Pair ASR and parser results and separate spelling/formatting from other errors."""
from collections import Counter
import hashlib
import re
from time import perf_counter

import numpy as np

from benchmarks.asr8 import describe, errors, paired
from benchmarks.asr10 import OUT, PREVIOUS, ROOT, WHISPER, audio, checksum, read, samples, write
from benchmarks.asr10_offsets import variants
from speech.en.transducer import RATE
from toodles.data import words

SMALL = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()


def expand(match):
    n = int(match.group())
    if n < len(SMALL):
        return SMALL[n]
    return TENS[n//10] + (" "+SMALL[n%10] if n%10 else "")


def canonical(text):
    """Diagnostic normalization, no changes to Toodles or the production transcript."""
    text = re.sub(r"(?<=\d)([ap])\.?m\b", r" \1m", text.lower().replace("%", " percent "))
    text = re.sub(r"\b(?:0|[1-9][0-9]?)\b", expand, text)
    text = " ".join(words(text))
    text = re.sub(r"\b(what|where|when|who|how|why) s\b", r"\1 is", text)
    return re.sub(r"\b(a|p) m\b", r"\1m", text)


def score_group(rows):
    words_count = sum(r["words"] for r in rows)
    canonical_count = sum(r["canonical_words"] for r in rows)
    edits = sum(r["edits"] for r in rows)
    canon_edits = sum(r["canonical_edits"] for r in rows)
    return dict(n=len(rows), words=words_count, edits=edits, wer=edits/words_count,
                canonical_words=canonical_count, canonical_edits=canon_edits, canonical_wer=canon_edits/canonical_count,
                only_format=sum(r["edits"] > 0 and not r["canonical_edits"] for r in rows))


def summary(rows, gold):
    supported = [r for r in rows if r["expected"]["status"] == "call"]
    rejected = [r for r in rows if r["expected"]["status"] == "no_call"]
    lost = [r for r, ref in zip(rows, gold, strict=True) if r["expected"]["status"] == "call"
            and r["predicted"] != r["expected"] and ref["predicted"] == r["expected"]]
    locations = [r for r in supported if r["place_correct"] is not None]
    return dict(all=describe(rows), supported=score_group(supported), rejected=score_group(rejected),
                formatting=score_group(rows), lost_from_gold=[r["key"] for r in lost],
                lost_reasons=dict(Counter(r["reason"] for r in lost)),
                lost_by_tool=dict(Counter(r["expected"]["tool"] for r in lost)),
                missing_place=[r["key"] for r in locations if not r["place_correct"]],
                locations=len(locations), errors_by_stage=dict(Counter(
                    r["reason"] for r in supported if r["predicted"] != r["expected"])),
                parser_ms=np.percentile([r["parse_ms"] for r in rows], [50,95]).tolist(),
                endpoint_ms=np.percentile([r["parse_ms"] + 1000*r.get("flush",0) for r in rows], [50,95]).tolist())


def score():
    from toodles.runtime import Engine, default_tools, PACKAGE

    frozen = read(PREVIOUS/"english.json")
    tools = default_tools("en")
    if tools != frozen["tools"] or any(checksum(PACKAGE/"en"/f) != sha for f,sha in frozen["weights"].items()):
        raise ValueError("Restore the same catalog and parser weights as ASR8")
    model = Engine(normalize_timers=True).open("en", tools)
    model.predict("tell me a joke", trace={})
    tracks = read(ROOT/"transcripts.json") | read(ROOT/"variants.json") | read(ROOT/"offsets.json")
    cases = samples()
    pcm = audio(cases)["vad"]
    rows = {name: [] for name in ("reference", *tracks)}
    for i, (key, case) in enumerate(cases.items()):
        control = frozen["records"]["kroko-vad"][i]
        if control["key"] != key or control["uid"] != case["uid"] or control["expected"] != case["expected"]:
            raise ValueError("Changed evaluation plan")
        conditions = variants(pcm[key]) | {"padded": bytes(RATE)+pcm[key]}
        for name in (rows if i%2 == 0 else reversed(rows)):
            row = {} if name == "reference" else tracks[name][key].copy()
            expected_pcm = hashlib.sha256(conditions.get(name, pcm[key])).hexdigest()
            if row and row["pcm"] != expected_pcm:
                raise ValueError("Different capture")
            text = row.pop("text", case["reference"])
            trace = {}
            t = perf_counter()
            predicted = model.predict(text, trace=trace)
            elapsed = (perf_counter()-t)*1000
            ref, hyp = words(case["reference"]), words(text)
            canon, guess = words(canonical(case["reference"])), words(canonical(text))
            place = case["expected"].get("arguments", {}).get("place")
            row.update(key=key, uid=case["uid"], group=case["group"], expected=case["expected"],
                       words=len(ref), edits=errors(ref, hyp), predicted=predicted, parse_ms=elapsed,
                       reason=trace["reason"], canonical_words=len(canon), canonical_edits=errors(canon, guess),
                       place_correct=place in hyp if place else None)
            if name in ("reference", "kroko"):
                old = control if name == "kroko" else frozen["records"]["reference"][i]
                if old["edits"] != row["edits"] or old["predicted"] != predicted:
                    raise ValueError(f"{name} control no longer matches ASR8 for {key}")
            rows[name].append(row)
    stats = {name: summary(items, rows["reference"]) for name, items in rows.items()}
    comparisons = {}
    def normalized(name):
        return [r | dict(edits=r["canonical_edits"], words=r["canonical_words"]) for r in rows[name]]
    comparisons["canonical_kroko_to_whisper"] = paired(normalized("kroko"), normalized("whisper"))
    comparisons["padded_to_gate500"] = paired(rows["padded"], rows["gate500"])
    for name in tracks:
        comparisons["gold_to_"+name] = paired(rows["reference"], rows[name])
        if name != "kroko":
            comparisons["kroko_to_"+name] = paired(rows["kroko"], rows[name])
    out = dict(dataset=frozen["dataset"], revision=frozen["revision"], split=frozen["split"],
               weights=frozen["weights"], whisper=WHISPER, stats=stats, pairs=comparisons, records=rows)
    write(OUT/"english.json", out)
    for name, data in stats.items():
        print(name, data)
    print(comparisons)


if __name__ == "__main__":
    score()
