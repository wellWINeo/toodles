"""Role-aware variants on top of frozen multilingual late interaction."""
import json
from pathlib import Path
import re
import time

import numpy as np

from . import corpus3, holdout4, real4
from .data import words
from .values3 import candidates
from .exp4 import ROOT, rows, calibrate, evaluate
from .router4 import clean, veto, pair_features, linear
from .semantic4 import Semantic

VARIANTS = ("trim", "roles", "fields", "agreement", "margin")
CORRECTION = re.compile(r" (?:нет|точнее|погоди|ой|лучше|поправка|actually|i meant|no|sorry|wait|rather|instead) ")
DURATION = re.compile(r"\b(?:секунд|минут|час|second|minute|hour|duration|врем[яе]|длительность|продолжительность)")
PERCENT = re.compile(r"\b(?:процент|percent)")
ROOM = re.compile(r"\b(?:room|комнат|помещени)")
BOOLEAN = re.compile(r"\b(?:включи|выключи|активируй|отключи|открой|закрой|зажги|погаси|подними|опусти|turn on|turn off|switch on|switch off|arm|disarm|enable|disable|open|close|raise|lower)\b")


def intent(text, lang):
    s = clean(text, lang)
    s = re.sub(r"^(?:(?:прошу|будь добр|можешь|сбер|салют|алиса|kindly|and now|olly|alexa|hey|please|can you|could you) )+", "", s)
    s = re.sub(r" (?:без задержки|немедленно|прямо сейчас|without delay|right away|right now|now)$", "", s)
    if veto(s, lang) or re.search(r"\b(?:передумал[аи]?|отбой|отменяю|передумали|never mind|nevermind|cancel that|forget it)$", s):
        return ""
    return CORRECTION.split(" " + s, maxsplit=1)[0].strip()


def cues(q, lang):
    cs = candidates(q.split(), lang)
    nums = sum(op == "number" for _,op,_ in cs)
    return (nums, bool(DURATION.search(q) and nums), bool(PERCENT.search(q)),
            any(op=="room" for _,op,_ in cs), bool(BOOLEAN.search(q)))


def describe(tool):
    props = list(tool["parameters"]["properties"].values())
    text = " ".join(words(tool["description"]))
    roles = " ".join(sorted(" ".join(words(p["description"])) for p in props))
    integer = " ".join(p["description"].lower() for p in props if p["type"]=="integer")
    spec = (sum(p["type"]=="integer" for p in props), bool(DURATION.search(integer)),
            bool(PERCENT.search(integer)), bool(ROOM.search(roles)),
            any(p["type"]=="boolean" for p in props))
    return text, (text+" "+roles).strip(), spec


def compatibility(observed, expected):
    n, duration, percent, room, boolean = observed
    k, time, scale, place, switch = expected
    # In a prefix a value may not yet be spoken. Extra supplied arguments
    # without any suitable slot count more than an as yet missing value.
    return (1.3*(n==k and n>0) - 2.8*max(0,n-k) - 1.0*max(0,k-n)
            + 1.2*(time and duration) - 2.6*(duration and not time) - .8*(time and not duration)
            + 1.1*(scale and percent) - 2.1*(percent and not scale)
            + 1.3*(room and place) - 2.3*(room and not place) - .7*(place and not room)
            + .8*(switch and boolean) - .5*(switch and not boolean))


def score_one(q, lang, descs, enc, model):
    if not q:
        return {k:np.full(len(descs), -np.inf) for k in VARIANTS}
    observed = cues(q, lang)
    x = np.asarray([pair_features(q, d, enc) for d,_,_ in descs])
    late = linear(model["late"], x)
    semantic = x[:,8]
    more = np.asarray([enc[q][0] @ enc[f][0] for _,f,_ in descs])
    match = np.array([compatibility(observed, spec) for _,_,spec in descs])
    agree = late*.5 + 6*semantic + 5*more + match
    gap = np.zeros(len(descs))
    if len(descs)>1:
        top = np.argsort(agree)[-2:]
        gap[top[-1]] = agree[top[-1]]-agree[top[-2]]
    return dict(trim=late, roles=late + match, fields=late+6*(more-semantic)+match,
                agreement=agree, margin=agree + .35*gap)


def score_many(groups, model, encoder):
    lang = model["lang"]
    prepared = [(intent(text,lang), [describe(t) for t in tools]) for text,tools in groups]
    strings = dict.fromkeys(s for q,descs in prepared for d,f,_ in descs for s in (d,f,q) if s)
    enc = dict(zip(strings, encoder.encode(list(strings)), strict=True))
    output = {k:[] for k in VARIANTS}
    for q, descs in prepared:
        for key, scores in score_one(q, lang, descs, enc, model).items():
            output[key].append(scores)
    return output


class Matcher:
    def __init__(self, encoder, model, tools):
        self.encoder = encoder
        self.model = model
        self.descs = [describe(t) for t in tools]
        strings = list(dict.fromkeys(t for d,f,_ in self.descs for t in (d,f)))
        self.cache = dict(zip(strings, encoder.encode(strings), strict=True))

    def scores(self, text):
        q = intent(text, self.model["lang"])
        enc = {**self.cache, q:self.encoder.encode([q])[0]} if q else self.cache
        return score_one(q,self.model["lang"],self.descs,enc,self.model)


def compare():
    net = Semantic(bits=4)
    for lang in ("ru", "en"):
        model = json.loads((ROOT/f"{lang}-4.json").read_text())["model"]
        held, ds, natural = holdout4.samples(lang), corpus3.dataset(lang), real4.dataset(lang)
        stats = {}
        for k, cases in (("calibration",held["calibration"]), ("challenge",held["challenge"]),
                         ("known",ds["test"]), ("unseen",ds["unseen"]), ("domains",ds["domains"]),
                         ("real_dev",natural["dev"])):
            score = score_many(rows(cases), model, net)
            if k == "calibration":
                calibrate(model,score,cases)
            stats[k] = evaluate(model,score,cases)
            print(lang,k,[(m,s["hits"],s["false"]) for m,s in stats[k].items()],flush=True)
        examples = [c for c in ds["train"] if len(c.tools)==32 and c.labels[-1].get("tool")]
        matcher = Matcher(net,model,examples[0].tools)
        ms=[]
        for i in range(-4,40):
            start=time.perf_counter_ns()
            matcher.scores(examples[i%len(examples)].text)
            if i>=0:
                ms.append((time.perf_counter_ns()-start)/1e6)
        (ROOT/f"{lang}-typed.json").write_text(json.dumps(dict(model=model,stats=stats,ms=ms), indent=2)+"\n")


if __name__ == "__main__":
    compare()
