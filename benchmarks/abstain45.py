"""E45. Reject calls that drop an explicit constraint or reverse an action."""
from collections import Counter
import json
from pathlib import Path
import re

from benchmarks import replication37 as archive
from benchmarks.polarity14 import _concept, _OPPOSITE, _ACTIONS, _CLOSE
from benchmarks.run38 import cases
from benchmarks.scope30 import READ, ACTION
from tools.check_release import fingerprint, read, score
from toodles.data import words

OUT = Path(__file__).resolve().parents[1] / "results/exp45"
EXPLORATORY = {"revision", "state", "rate", "total", "relative", "dimension"}


def pattern(s):
    return re.compile(r"\b(?:" + s + r")\b")


# Pairs of inverse operations, derived from exploratory E37 error categories.
INVERSE = [
    (pattern(x), pattern(y)) for x, y in (
        ("enter|activate|enable|включ\\w*|введ\\w*", "exit|leave|deactivate|disable|выключ\\w*|вывед\\w*"),
        ("book|reserve|заброниру\\w*|занять|займи", "release|free|освобод\\w*"),
        ("into|insert|полож\\w*|влож\\w*|закин\\w*", "out of|extract|вын\\w*|забери"),
        ("min|minimum|at least|lower bound|миним\\w*|нижн\\w*", "max|maximum|at most|upper bound|максим\\w*|верхн\\w*"),
        ("open|start|begin|запусти\\w*|нач\\w*|откр\\w*", "stop|finish|end|close|останов\\w*|закр\\w*"),
    )
]
CONSTRAINTS = {
    "delay": pattern("tomorrow|tonight|later|yesterday|завтра|вечером|позже|вчера"),
    "exception": pattern("except|excluding|instead of|кроме|исключая|вместо"),
    "recurrence": pattern("always|daily|weekly|every|постоянно|ежедневно|кажд\\w*|всегда"),
    "comparison": pattern("average|median|total|sum|средн\\w*|медиан\\w*|сумм\\w*"),
    "explanation": pattern("why|explain|how to|почему|объясни|зачем"),
    "count": pattern("how many|count|количеств\\w*|сколько"),
    "condition": pattern("if|unless|provided|если"),
    "scope": pattern("all|both|whole|entire|all of|все|всех|оба|обе|целиком"),
}
WITHDRAW = pattern("no|wait|hold on|actually|cancel that|never mind|погоди|подожди|нет|стой|стоп|отбой|отмена")
QUERY = pattern("who|what|when|where|has|is|whether|how|check|ли|проверь|что|сколько|где|когда|како\\w*")
CHANGE = pattern("set|change|start|enable|turn|add|delete|установ\\w*|включ\\w*|запуст\\w*|измен\\w*|сдела\\w*")
UNIT = pattern("s|secs?|mins?|hours?|seconds?|minutes?|с|сек|мин|секунд\\w*|минут\\w*|час\\w*")
RATE = pattern(r"per|each|every|в (?:одн|кажд)\w*|на кажд\w*")
TOTAL = pattern(r"number of|quantity of|count of|число|количество")
DELTA = pattern(r"more|less|thinner|thicker|taller|shorter|longer|wider|narrower|тоньше|толще|больше|меньше|длиннее|короче|шире|уже на")
MEASURE = pattern(r"millimet\w*|centimet\w*|millilit\w*|kilomet\w*|миллиметр\w*|сантиметр\w*|километр\w*|миллилитр\w*")


def extra_cues(q, desc, fields):
    """Post hoc after inspecting E32–35. Keep separate from original policy."""
    cues = set()
    if re.search(r"\b(?:wait|постой|no don t)\s", " ".join(q.split()[2:])):
        cues.add("revision")
    if re.search(r"\b\d+ (?:already|уже)\b", q) and not READ.search(desc):
        cues.add("state")
    if len(fields) != 1 or next(iter(fields))["type"] != "integer":
        return cues
    field = " ".join(words(next(iter(fields))["description"]))
    if not any(w.isdecimal() for w in q.split()):
        return cues
    if UNIT.search(field) and UNIT.search(q):
        return cues
    rate = RATE.search(field)
    if rate and not RATE.search(q) and not re.search(r"\b(?:по \d+|\w+s of \d+)\b", q):
        # A bare count of containers differs from a count per container.
        tail = field[rate.end():].split()
        numerator = TOTAL.sub("", field[:rate.start()]).strip()
        if tail and numerator not in q and any(w.startswith(tail[0][:3]) for w in q.split()):
            cues.add("rate")
    if TOTAL.search(field) and not rate:
        target = TOTAL.split(field)[-1].split()
        if target and any(w.startswith(target[0][:3]) for w in q.split()):
            per = rf"\b(?:число|количество) \w+ в {re.escape(target[0][:3])}\w*\b"
            if RATE.search(q) or re.search(r"\b(?:по \d+|\w+s of \d+|номер \d+)\b", q) or re.search(per, q):
                cues.add("total")
    if MEASURE.search(field) and not MEASURE.search(q) and re.search(r"\b\d+ \w{4,}\b", q):
        cues.add("dimension")
    if DELTA.search(q) and not DELTA.search(desc) and re.search(r"\b(?:set|задать|установить)\b", desc):
        cues.add("relative")
    return cues


def conflicts(text, tool, args):
    """No menu size, ranking, tool name, parameter keys or reference labels."""
    tokens = words(text)
    q = " ".join(tokens)
    d = " ".join(words(tool["description"]))
    fields = tool["parameters"]["properties"].values()
    full = d + " " + " ".join(" ".join(words(f["description"])) for f in fields)
    flags = extra_cues(q, d, fields)
    for name, cue in CONSTRAINTS.items():
        if cue.search(q) and not cue.search(full):
            flags.add(name)
    if WITHDRAW.search(" ".join(tokens[2:])) and not WITHDRAW.search(d):
        flags.add("withdraw")
    digits = Counter(w for w in tokens if w.isdecimal())
    bound = Counter(w for v in args.values() for w in words(str(v)) if w.isdecimal())
    # Duration adapters may legitimately combine several numbers in seconds.
    if digits - bound - Counter(words(full)) and not (UNIT.search(q) and UNIT.search(full)):
        flags.add("unbound_number")
    if QUERY.search(q) and ACTION.search(d) and not READ.search(d) and not CHANGE.search(q):
        flags.add("query_vs_action")
    if CHANGE.search(q) and READ.search(d) and not ACTION.search(d) and not QUERY.search(q):
        flags.add("action_vs_query")
    if any(f["type"] == "boolean" for f in fields):
        return flags
    a = {_concept(w) for w in tokens}
    b = {_concept(w) for w in words(d)}
    if any(_OPPOSITE.get(c) in b - a for c in a - b):
        flags.add("opposite")
    for pos, neg in INVERSE:
        sign = lambda s: int(bool(pos.search(s))) - int(bool(neg.search(s)))
        if sign(q) * sign(d) < 0:
            flags.add("inverse")
    left, right = a & _ACTIONS, b & _ACTIONS
    if left and right and not any((_CLOSE[c] | {c}) & right for c in left):
        flags.add("different_action")
    return flags


def inspect(text, tools, pred):
    if pred["status"] != "call":
        return set()
    tool = next(t for t in tools if t["name"] == pred["tool"])
    return conflicts(text, tool, pred["arguments"])


def abstain(text, tools, pred, excluded, *, posthoc=False):
    remaining = inspect(text, tools, pred) - set(excluded)
    if not posthoc:
        remaining -= EXPLORATORY
    return {"status": "no_call"} if remaining else pred


def calibrate(lang):
    """Reject only on cues that never fire on a gold positive in E26–31."""
    from benchmarks.dev32 import extra
    train = [r for r in extra(lang) if r["expected"]["status"] == "call"]
    bad = Counter(f for r in train for f in sorted(inspect(r["text"], r["tools"], r["expected"])))
    return dict(n=len(train), inputs=fingerprint(train), excluded=dict(bad))


def rows(panel, lang):
    if panel == "regression":
        for row in cases(panel, lang):
            yield row, row["archived"]
    elif panel == "replication":
        logs = map(json.loads, (archive.OUT / f"{lang}.jsonl").read_text().splitlines())
        stream = ((tools, r) for tools, batch in archive.batches(lang) for r in batch)
        for (tools, r), record in zip(stream, logs, strict=True):
            if record["id"] != r["id"]:
                raise ValueError("Unexpected record order")
            for arm in ("control", "missing"):
                gold = {"status": "no_call"} if arm == "missing" else r["expected"]
                yield dict(r, group=arm, expected=gold, tools=tools[arm]), record[arm]["prediction"]
    else:
        batch = list(cases(panel, lang))
        log = read(OUT.parent / f"exp38/{panel}.json")[lang]
        if log["inputs"] != fingerprint(batch):
            raise ValueError("Unexpected input hash")
        for r, entry in zip(batch, log["records"], strict=True):
            yield r, entry["outputs"]["v39"]


def evaluate(panel, lang, excluded):
    counts = {name: Counter(exact=0, false=0) for name in ("before", "after", "posthoc", "all")}
    vetoes = []
    data = list(rows(panel, lang))
    for row, pred in data:
        flags = inspect(row["text"], row["tools"], pred)
        kept = flags - set(excluded)
        main = kept - EXPLORATORY
        for name, veto in (("before", set()), ("after", main), ("posthoc", kept), ("all", flags)):
            stats = counts[name]
            m = score(row, {"status": "no_call"} if veto else pred)
            stats["positive" if m["positive"] else "negative"] += 1
            stats["exact"] += m["hit"]
            stats["false"] += m["false"]
            if name == "posthoc" and veto:
                vetoes.append(dict(id=row["id"], group=row["group"], flags=sorted(veto)))
    return dict(data=fingerprint(data), summary=counts, vetoes=vetoes)


def main():
    archive.check_inputs()
    report = {}
    for lang in archive.LANGS:
        info = report[lang] = dict(calibration=calibrate(lang))
        print(lang, info["calibration"]["excluded"])
        for panel in ("regression", "replication", "validation", "natural", "transfer"):
            item = info[panel] = evaluate(panel, lang, info["calibration"]["excluded"])
            print(panel, [(k, v["exact"], v["false"]) for k, v in item["summary"].items()])
    OUT.mkdir(exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
