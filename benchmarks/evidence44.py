"""E44. Use uniquely grounded argument evidence before accepting a low score.

English research branch. Only the tool descriptions and types supply roles.
No list of function names, field names, allowed locations or devices.
"""
from functools import partial
import re

from benchmarks.live_adapter import Engine as Live
from benchmarks.pair38 import _BAD_NUMBER, _clean, _duration, _span, _switch
from benchmarks.phrasing39 import extra
from benchmarks.slots14 import _units
from toodles.data import words

# Device phrases can precede or follow a pair of opposed actions.
_DIRECTIONS = r"(?:on (?:or )?off|off (?:or )?on)"
_VERB = r"(?:turn|switch|power)"
_SWITCHES = (
    re.compile(rf"{_VERB} {_DIRECTIONS} (?:the )?(.+)"),
    re.compile(rf"{_VERB} (?:the )?(.+) {_DIRECTIONS}"),
    re.compile(r"(?:enable (?:or )?disable|activate (?:or )?deactivate) (?:the )?(.+)"),
)
_ZONE = re.compile(r"\b(?:room|location|zone|area|space)\b")
_LOCATION = re.compile(r"\b(?:city|town|place|location)\b")
_NEGATIVE = re.compile(
    r"\b(?:don t|not|never|instead|forget|wrong|stop|cancel|also|actually|except|abort|no|"
    r"don|wait|undo|later|nevermind|tomorrow|unless|without|both|either|another|but|then|maybe|"
    r"before|after|if|every|all|weekly|could be|think|only|next|just|back|than)\b")
_TRIGGER = re.compile(r"\b(?:alerts?|remind\w*|notify|notifications?|subscribe|schedule|alarms?)\b")
_STRIP = re.compile(r"\b(?:the|a|an|in|of|for|to|is|it|s|does|me|what|how|where|when|please|"
                    r"look|up|show|tell|find|get|check|give|return|fetch|retrieve|report|provide|"
                    r"today|now|current|local|main|like|city|place|town|location)\b")


def device(text, noun):
    match = re.fullmatch(r"(enable|disable|activate|deactivate) (.+)", text)
    if match:
        direction = "on" if match[1] in ("enable", "activate") else "off"
        text = f"turn {direction} {match[2]}"
    if " and " in text or " or " in text:
        return
    return _switch(text, "en", noun, True)


def lookup(text, desc):
    # The entire request head must be accounted for. Compound words such as
    # "sun set" and "sunset" align by concatenation.
    m = re.fullmatch(r"(.+?) (?:in|for|of|at) (.+)", text)
    if not m:
        m = re.fullmatch(r"in (.+?) ((?:what|where|when|how|tell|check|find|show) .+)", text)
        if not m:
            return
        loc, query = m.groups()
    else:
        query, loc = m.groups()
    loc = loc.removesuffix(" today")
    place = _span(loc, "en")
    if not place or _TRIGGER.search(text):
        return
    def content(phrase):
        return _STRIP.sub("", phrase).replace(" ", "")
    head, label = content(query), content(desc)
    if len(head) < 3 or " and " in text or " or " in text:
        return
    if head == label or head + "time" == label or head == label + "time":
        return place


def duration(text, desc, scale):
    m = re.fullmatch(r"(?:start|run|use|set|begin|operate) (?:a |the )?(.+?) for (.+)", text)
    if not m:
        return
    head = re.sub(r"^(?:start|run|use|set|begin|operate|create) (?:a |the )?", "", desc)
    noun = re.split(r" (?:for|during|in|with) ", head)[0]
    if m[1] != noun:
        return
    seconds = _duration("set timer for " + m[2], "en", True)
    if seconds and seconds % scale == 0:
        return seconds // scale


def parser(tool):
    props = tool["parameters"]["properties"]
    desc = " ".join(words(tool["description"]))
    roles = {value["type"]: key for key, value in props.items()}
    string, flag, number = (roles.get(k) for k in ("string", "boolean", "integer"))
    if string and flag and len(props) == 2 and _ZONE.search(props[string]["description"].lower()):
        if re.search(r"\b(?:off only|inactive|disabled|muted|inverted|false for on)\b", props[flag]["description"].lower()):
            return
        head = re.sub(r" (?:for|in|by|at) (?:a |the |given |specified )*(?:room|location|zone|area|space)$", "", desc)
        for pattern in _SWITCHES:
            match = pattern.fullmatch(head)
            if match and len(match[1].split()) <= 3:
                return (flag, string), partial(device, noun=match[1])
    if len(props) == 1 and string and _LOCATION.search(props[string]["description"].lower()):
        if not re.search(r"\b(?:set|delete|modify|remove|book|send|change|save|create|add|update)\b", desc):
            return (string,), partial(lookup, desc=desc)
    if len(props) == 1 and number:
        unit = _units(props[number]["description"].lower())
        if unit in ({"seconds"}, {"minutes"}, {"hours"}) and re.match(r"(?:set|run|start|begin|use|operate|create) ", desc):
            factor = {"seconds": 1, "minutes": 60, "hours": 3600}[next(iter(unit))]
            return (number,), partial(duration, desc=desc, scale=factor)


def grounded(text, parsers):
    phrase = _clean(" ".join(words(text)))
    if _NEGATIVE.search(phrase) or _BAD_NUMBER.search(text):
        return
    # Allow present-tense questions with "when", e.g. today's local event.
    if extra(phrase.removeprefix("when ")):
        return
    found = []
    for name, (keys, parse) in parsers.items():
        value = parse(phrase)
        if value is not None:
            values = value if len(keys) == 2 else (value,)
            found.append(dict(status="call", tool=name, arguments=dict(zip(keys, values, strict=True))))
    if len(found) == 1:
        return found[0]


class Engine:
    """Compare argument repair, agreement with top-1 and agreement with top-3."""
    def __init__(self, mode="joint", *, frozen=None):
        if mode not in ("slots", "leader", "joint"):
            raise ValueError(mode)
        self.mode = mode
        self.live = Live(frozen=frozen)

    def open(self, lang, tools):
        session = self.live.open(lang, tools)
        if lang != "en":
            return session
        parsers = {t["name"]: p for t in tools if (p := parser(t))}
        infer = session.predict

        def predict(text, soft=None, *, trace=None, voice_rooms=None):
            details = trace if trace is not None else {}
            result = infer(text, soft, trace=details, voice_rooms=voice_rooms)
            if soft is not None or not isinstance(text, str) or not parsers:
                return result
            name = result.get("tool")
            if name in parsers and _TRIGGER.search(text) and parsers[name][1].func is lookup:
                result = {"status": "no_call"}
                details.update(resolved=result, reason="unsupported_modifier")
                return result
            if details.get("reason") not in {"selected", "no_call", "argument_guard"}:
                return result
            evidence = grounded(text, parsers)
            if not evidence:
                return result
            candidates = details["candidates"]
            limit = 3 if self.mode == "joint" else 1
            if evidence["tool"] not in [r["name"] for r in candidates[:limit]]:
                return result
            if (name and name != evidence["tool"]) or (not name and self.mode == "slots"):
                return result
            if result != evidence:
                details.update(prior=result, resolved=evidence, reason="grounded_arguments")
            return evidence

        session.predict = predict
        return session
