"""Catalog interventions. None of these cases enter the training batches."""
from dataclasses import replace
import random

import numpy as np

from .codec3 import Batch, text_rows
from .corpus3 import Case, KNOWN, catalog


def vary_size(lang, cases, n):
    """Same held-out commands and nested sets of familiar distractors."""
    known = [row[0] for row in KNOWN]
    tools = catalog(lang)
    result = []
    for i, c in enumerate(cases):
        rng = random.Random(f"size/{lang}/{i}")
        intent = next((y["tool"] for y in c.labels if "tool" in y), None)
        assert intent not in known
        names = rng.sample(known, 32)[:n - int(intent is not None)]
        if intent:
            names.insert(rng.randrange(n), intent)
        result.append(replace(c, tools=tuple(tools[key] for key in names)))
    return result


def alter(tool, method, index):
    items = list(tool["parameters"]["properties"].items())
    name, description = tool["name"], tool["description"]
    if method == "rename":
        name = f"f{index}"
        items = [(f"a{j}", v) for j, (_, v) in enumerate(items)]
    elif method == "blank":
        description = ""
        items = [(k, dict(v, description="")) for k, v in items]
    elif method == "fields":
        items.reverse()
    else:
        raise ValueError(method)
    props = dict(items)
    return dict(name=name, description=description,
                parameters=dict(type="object", properties=props, required=list(props)))


def change(cases, method, lang):
    known = catalog(lang)
    result = []
    for c in cases:
        if method == "order":
            tools = c.tools[::-1]
        elif method == "withdraw":
            # All inputs here are positives. Keep the catalog size fixed.
            names = {t["name"] for t in c.tools}
            pool = [known[k] for k, *_ in KNOWN if k not in names]
            other = random.Random(f"withdraw/{lang}/{c.text}").choice(pool)
            tools = tuple(other if t["name"] == c.labels[-1]["tool"] else t for t in c.tools)
        else:
            tools = tuple(alter(t, method, i) for i, t in enumerate(c.tools))
        result.append(replace(c, tools=tools))
    return result


def timer_probes(lang):
    ru = lang == "ru"
    timer = catalog(lang)["set_timer"]
    def make(name, arg, desc, alarm=False):
        prop = dict(type="string" if alarm else "integer", description=desc)
        description = ("установи будильник" if ru else "set an alarm") if alarm else timer["description"]
        return dict(name=name, description=description,
                    parameters=dict(type="object", properties={arg: prop}, required=[arg]))

    seconds = "длительность в секундах" if ru else "duration in seconds"
    minutes = "длительность в минутах" if ru else "duration in minutes"
    alarm = make("set_alarm", "time", "время срабатывания" if ru else "time of day", True)
    variants = [timer, make("create_timer", "minutes", minutes),
                make("schedule_countdown", "duration", seconds), alarm]

    def case(text, tool, value):
        y = {"status": "no_call"}
        if value is not None:
            key = tool["parameters"]["required"][0]
            y = dict(status="call", tool=tool["name"], arguments={key: value})
        return Case((text, "", ""), (tool,), (y,)*3, "probe")

    phrase = "Поставь таймер на пять минут" if ru else "Set a timer for five minutes"
    probes = [case(phrase, t, n) for t, n in zip(variants, (300, 5, 300, None))]
    for n in range(1, 41):
        ending = "minutes" if n != 1 else "minute"
        if ru:
            ending = ("минут" if 11 <= n <= 14 else "минуту" if n % 10 == 1 else
                      "минуты" if 2 <= n % 10 <= 4 else "минут")
        command = ("Поставь таймер на" if ru else "Set a timer for") + f" {n} {ending}"
        for desc, value in ((seconds, n * 60), (minutes, n)):
            probes.append(case(command, make("f", "v", desc), value))
    return probes


def lexical_scores(cases, lang):
    data = Batch(list(text_rows(cases)), lang)
    ids, cats, *_ = data.inputs
    bank, schemas, _ = data.banks
    bag = bank[ids].sum(1)
    unit = bag / np.sqrt((bag * bag).sum(1, keepdims=True) + 1e-6)
    score = np.take_along_axis(unit @ schemas[:, 0].T, cats, axis=1)
    score[cats == 0] = -np.inf
    return score.max(1), np.array([c.tools[i]["name"] for c, i in zip(cases, score.argmax(1))])


def lexical_baseline(splits, lang):
    """Tool choice only. Choose a rejection threshold exclusively on dev."""
    def measure(conf, best, cases, threshold):
        match = np.array([c.labels[-1].get("tool", "") for c in cases])
        accept = conf >= threshold
        route = np.where(accept, best, "")
        return dict(tool=float((route == match).mean()),
                    recall=float((route == match)[match != ""].mean()),
                    accept_neg=float(accept[match == ""].mean()))

    dev = lexical_scores(splits["dev"], lang)
    threshold = max(np.linspace(0, 1, 101).tolist(),
                    key=lambda t: measure(*dev, splits["dev"], t)["tool"])
    return dict(threshold=threshold, **{
        k: measure(*lexical_scores(splits[k], lang), splits[k], threshold)
        for k in ("dev", "test", "unseen", "domains")})
