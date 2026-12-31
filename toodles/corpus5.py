"""Deterministic mix for role extraction. Hold out entire phrases before augmentation."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

import numpy as np

from . import corpus3, holdout4, real4
from .codec3 import Batch
from .data import words


def key(text):
    return hashlib.sha256(" ".join(words(text)).encode()).digest()


def protected(lang, closed, real):
    # Holdout content only contributes exclusion hashes, never training pairs.
    exclude = {key(c.text) for group in (closed, real, holdout4.samples(lang))
               for name, cases in group.items() if name != "train" for c in cases}
    for line in Path("results/exp3/speech.jsonl").read_text().splitlines():
        obj = json.loads(line)
        if obj["run"].startswith(lang) and obj["expected"] is not None:
            exclude.update(key(s) for s in (obj["reference"], obj["transcript"]) if s)
    return exclude


def training(lang, extra=True):
    closed = corpus3.dataset(lang)
    natural = real4.dataset(lang)
    blocked = protected(lang, closed, natural)
    seen = blocked.copy()
    sources = {"natural":natural["train"], "synthetic":closed["train"]}
    if extra:
        from .augment4 import extra as supplement
        sources["augment"] = supplement(lang)
    result = {}
    for name,cases in sources.items():
        result[name]=[]
        for c in cases:
            final = key(c.text)
            if final in seen:
                continue
            seen.add(final)
            result[name].append(c)
    return result, blocked


def shuffled(tool, rng):
    props = list(tool["parameters"]["properties"].items())
    rng.shuffle(props)
    return dict(tool, parameters=dict(tool["parameters"],properties=dict(props)))


def prepare(lang, variant):
    mix, blocked = training(lang, extra=variant!="base")
    rng = random.Random(971)
    rows, labels, weights, stats = [], [], [], Counter()
    seen = set()
    for name, cases in mix.items():
        if variant != "mix" and name == "natural":
            continue
        for c in cases:
            for i, label in enumerate(c.labels):
                if name=="natural" and i<2 or "tool" not in label:
                    continue
                text = " ".join(c.chunks[:i+1])
                entry = (key(text), label["tool"])
                if entry in seen or entry[0] in blocked:
                    continue
                seen.add(entry)
                tool = next(t for t in c.tools if t["name"]==label["tool"])
                if not tool["parameters"]["properties"]:
                    continue
                if variant!="base":
                    tool = shuffled(tool,rng)
                rows.append((words(text), (tool,), None))
                labels.append(label)
                weights.append(9 if name=="natural" else 3 if i==2 else 1)
                stats[name]+=1
    batch=Batch(rows, lang)
    targets=batch.targets(labels)
    ids,cats,pos,op=batch.inputs
    nt=int((ids>0).sum(1).max())
    nc=max(map(len,batch.choices))
    batch.inputs=ids[:,:nt],cats[:,:1],pos[:,:nc],op[:,:nc]
    return batch,targets,np.array(weights)/sum(weights),dict(phrases={k:len(v) for k,v in mix.items()}, supervised=dict(stats))
