"""Descriptive stress test on earlier schemas as menu sizes and text prefixes vary."""
from random import Random
from time import perf_counter
import numpy as np
from benchmarks import freeze28, novel26, novel27
from benchmarks.compare8 import save, assess
from benchmarks.pair28 import Engine
from benchmarks.fit28 import OUT
from benchmarks.tact10 import fingerprint
from toodles.data import words


def selected(lang):
    sources = (novel26, novel27)
    tools = [t for module in sources for t in module.catalog(lang)]
    examples = {}
    for module in sources:
        for r in module.cases(lang):
            if r["group"] == "call":
                examples.setdefault(r["target"], []).append(r)
    assert len(examples) == len(tools) == 32
    # One deterministic held-out utterance per tool, kept fixed for every menu size.
    rng = Random(2811)
    for t in tools:
        row = rng.choice(examples[t["name"]])
        rest = [u for u in tools if u != t]
        rng.shuffle(rest)
        yield t, rest, row


def ms(start):
    return (perf_counter()-start)*1000


def times(values):
    return dict(n=len(values), p50=round(float(np.median(values)),3),
                p95=round(float(np.percentile(values,95)),3), max=round(max(values),3))


def profile(lang):
    engine = Engine()
    rows = list(selected(lang))
    engine.open(lang, [rows[0][0]]).predict(rows[0][2]["text"])
    samples = {}
    anchors = {}
    by_size = {}
    for n in (1, 2, 4, 8, 16, 32):
        ready, draft, final = [], [], []
        outcomes = []
        for i, (target, others, row) in enumerate(rows):
            menu = [*others[:n-1]]
            menu.insert((i*17+2) % n, target)
            start = perf_counter()
            session = engine.open(lang, menu)
            ready.append(ms(start))
            seq = words(row["text"])
            for j in range(1,len(seq)):
                trace = {}
                text = " ".join(seq[:j])
                start = perf_counter()
                session.predict(text, trace=trace)
                draft.append(ms(start))
            trace = {}
            start = perf_counter()
            result = session.predict(row["text"], trace=trace)
            final.append(ms(start))
            stats = assess(dict(row,tools=menu),result)
            outcomes.append(dict(id=row["id"], menu=fingerprint(menu), prediction=result,
                                 hit=stats["hit"], reject=stats["reject"], selected=stats["selected"]))
            local, null, *_ = session.selector.scores(" ".join(seq))
            pair = (float(local[(i*17+2)%n]), null)
            assert pair == anchors.setdefault(row["id"],pair)
        by_size[n] = dict(open_ms=times(ready),draft_ms=times(draft),final_ms=times(final),
                          **{k:sum(r[k] for r in outcomes) for k in ("hit","reject","selected")})
        samples[n] = outcomes
        print(lang,n,by_size[n]["hit"],by_size[n]["draft_ms"],flush=True)
    return dict(summary=by_size,rows=samples)


if __name__ == "__main__":
    freeze28.verify()
    save(OUT/"scaling.json",{lang:profile(lang) for lang in ("en","ru")})

