"""E46. Align a variable span to a catalog by removing the typed value.

The bilingual candidate runs after the original proposal, using the top three
names from Compact 32. The conflict veto is a separate ablation in run46.
"""
import re

from benchmarks.evidence44 import Engine as Prior, _NEGATIVE, _TRIGGER
from benchmarks.pair38 import _BAD_NUMBER, _clean, _duration, _span
from benchmarks.phrasing39 import extra
from benchmarks.slots14 import _units
from toodles.compact11 import stem
from toodles.data import words
from toodles.ground import FIX
from toodles.values3 import _number

# Exclude function words and operators from object alignment. Never use keys.
_STOP = set("""
i me my our please the this a an to of do does for from with main current now local
one today in at by it is s as what how when where next name specific specified given
enable disable activate deactivate on off switch power open close or the turn and state
get read fetch return give show tell check find look up locate report provide
set change make start run begin use create operate put duration long exactly
percentage absolute level city town place location room area zone space
в во на для по из за с к о и или а пожалуйста мне мой моей моем один одной одном
название указанном заданной указанной заданном текущий текущую текущее сейчас где
какой какая когда который сколько покажи скажи дай найти узнать узнать проверь
включить выключить включи выключи отключить отключи открыть закрыть открой закрой
установить установить выставить поставить задай поставь установи выстави запусти запустить
получить показать узнать сообщить установить изменить задать
""".split())
_ZONE = re.compile(r"\b(?:room|location|area|zone|space|комнат\w*|помещени\w*|зон\w*)\b")
_PLACE = re.compile(r"\b(?:place|location|city|town|город\w*|мест[оа]|местоположени\w*)\b")
_BAD = re.compile(r"\b(?:cancel|abort|instead|repeat|again|if|what if|every|except|never|"
                  r"remind\w*|alerts?|subscribe|yesterday|tomorrow|this evening|ago|later|without|"
                  r"вчера|завтра|не|нет|только|кроме|позже|отбой|отмен\w*|напомн\w*|если|"
                  r"передумал\w*|хотя|снова|без|или|потом|ежедневно)\b")
_STATE = {
    "power": ({"on", "enable", "activate", "включи", "зажги"}, {"off", "disable", "deactivate", "выключи", "отключи", "погаси"}),
    "open": ({"open", "открой"}, {"close", "shut", "закрой"}),
}
_ROOM = re.compile(r"\b(?:in|at|в|во|на) (.+)$")
_READ = re.compile(r"^(?:get|look|tell|find|locate|check|return|retrieve|give|fetch|read|report|show|"
                   r"узнать|показать|найти|получить|проверить|сообщить|сказать)\b")
_SET = re.compile(r"^(?:set|start|begin|run|use|make|change|create|put|operate|постав\w*|установ\w*|"
                  r"запуст\w*|зада\w*|задай|выстав\w*|измени\w*|включ\w*|засек\w*)\b")
_TIME = {"hours":3600, "minutes":60, "seconds":1}


def object_words(tokens, lang):
    return {stem(w, lang) for w in tokens if w not in _STOP and not _units(w)
            and not re.fullmatch(r"комнат\w*|помещени\w*|город\w*|мест[оеа]|значени\w*|длительност\w*", w)}


def aligned(tokens, desc, lang):
    head = object_words(tokens, lang)
    label = object_words(desc.split(), lang)
    return bool(head) and head <= label


def split_place(text):
    front = re.fullmatch(r"(?:in|at|в|во|на) (.+?) ((?:switch|turn|open|close|enable|disable|"
                         r"what|where|when|check|find|set|включи|выключи|открой|закрой|установи|какая|какой|где) .+)", text)
    if front:
        return front[2], front[1]
    m = _ROOM.search(text)
    if m:
        return text[:m.start()].strip(), m[1]
    return text, ""


def switch(text, desc, label, lang):
    kind = ("open" if re.search(r"\b(?:open|откры\w*)\b", desc) and re.search(r"\b(?:close|закры\w*)\b", desc)
            else "power" if re.search(r"\b(?:on|enable|activate|включ\w*)\b", desc)
            and re.search(r"\b(?:off|disable|deactivate|выключ\w*|отключ\w*)\b", desc) else None)
    if not kind or re.search(r"true (?:for|if) (?:off|closed|disabled)|истина если закрыт", label):
        return
    head, raw = split_place(text)
    yes, no = _STATE[kind]
    tokens = head.split()
    cues = [t for t in tokens if t in yes | no]
    if len(cues) != 1 or tokens[0] not in yes | no | {"turn", "switch", "power"}:
        return
    if not raw:
        # Distinguish "the west hall fan" from "the fan". A complete device
        # suffix must stay after the variable span.
        phrase = [w for w in tokens if w not in yes | no | {"turn","switch","power","the","my"}]
        while phrase and aligned(phrase[-1:], desc, lang):
            phrase.pop()
        raw = " ".join(phrase)
        if not raw or not re.search(r"\b" + re.escape(raw) + r"\b", head):
            return
        tokens = head.replace(raw, "", 1).split()
    if not aligned(tokens, desc, lang):
        return
    value = _span(raw, lang, room=True)
    if value:
        return cues[0] in yes, value


def location(text, desc, lang):
    if not _READ.search(desc) or _TRIGGER.search(text) or _SET.search(text):
        return
    head, raw = split_place(text)
    if not raw:
        piece = re.fullmatch(r"(.+?) (?:for|of|для) (.+)", text)
        if piece:
            head, raw = piece.groups()
    if raw and aligned(head.split(), desc, lang):
        # "time" alone cannot justify e.g. a tide or sunset time.
        subject = object_words(head.split(), lang)
        if subject <= {"time", "врем", "час"}:
            if not re.search(r"\b(?:local time|current time|местн\w* врем\w*|текущее время)\b", desc):
                return
        if ("next" in text) != ("next" in desc):
            return
        return _span(raw.removesuffix(" today"), lang)


def numeric(text, desc, unit, lang, with_room=False):
    if not _SET.search(desc) or not (_SET.search(text) or with_room):
        return
    if re.search(r"\b(?:by|increase|decrease|raise|lower|add|more|less|прибав\w*|уменьш\w*|увелич\w*)\b", text):
        return
    parts = text.removesuffix(" long").split()
    for i, word in enumerate(parts):
        if not word.isdigit() and _number(parts, i, lang)[0] is None and word not in ("a", "an"):
            continue
        for end in range(len(parts), i+1, -1):
            chunk = parts[i:end]
            if unit in _TIME:
                prefix = "set timer for " if lang == "en" else "поставь таймер на "
                value = _duration(prefix + " ".join(chunk), lang, True)
                if value and value % _TIME[unit] == 0:
                    value //= _TIME[unit]
                else:
                    continue
            else:
                value, pos = _number(chunk, 0, lang)
                if value is None or pos != len(chunk)-1 or _units(chunk[-1]) != {unit}:
                    continue
                if unit == "percent" and not 0 <= value <= 100:
                    continue
            residue = parts[:i] + parts[end:]
            if with_room:
                head, room = split_place(" ".join(residue).removesuffix(" to").removesuffix(" на"))
                if not room and _SET.search(head):
                    body = [w for w in head.split()[1:] if w not in {"the", "my", "to", "на"}]
                    while body and aligned(body[-1:], desc, lang):
                        body.pop()
                    room = " ".join(body)
                    if room and room in head:
                        head = head.replace(room, "", 1)
                room = _span(room, lang, room=True)
                if room and _SET.search(head) and aligned(head.split(), desc, lang):
                    return value, room
            elif aligned(residue, desc, lang):
                return value


def derive(text, tool, lang):
    fields = tool["parameters"]["properties"]
    keys = {p["type"]: k for k, p in fields.items()}
    desc = " ".join(words(tool["description"]))
    if not keys or len(keys) != len(fields):
        return
    s, b, n = (keys.get(t) for t in ("string", "boolean", "integer"))
    label = fields[s]["description"].lower() if s else ""
    if s and b and not n and _ZONE.search(label):
        pair = switch(text, desc, fields[b]["description"].lower(), lang)
        if pair:
            return {b: pair[0], s: pair[1]}
    if s and len(keys) == 1 and _PLACE.search(label):
        place = location(text, desc, lang)
        if place:
            return {s: place}
    if n and not b and (not s or _ZONE.search(label)):
        units = _units(fields[n]["description"].lower())
        if len(units) == 1 and units <= set(_TIME) | {"percent", "degree"}:
            amount = numeric(text, desc, next(iter(units)), lang, with_room=bool(s))
            if amount is not None:
                return {n: amount[0], s: amount[1]} if s else {n: amount}


class Engine:
    def __init__(self):
        self.core = Prior("joint")

    def open(self, lang, tools):
        session = self.core.open(lang, tools)
        infer = session.predict

        def predict(text, *, trace=None):
            details = trace if trace is not None else {}
            result = infer(text, trace=details)
            if result["status"] == "call" or details.get("reason") not in {"selected", "no_call", "argument_guard"}:
                return result
            phrase = _clean(" ".join(words(text)))
            if (_BAD_NUMBER.search(text) or _BAD.search(phrase) or _NEGATIVE.search(phrase.replace("next ", ""))
                    or FIX.intersection(phrase.split()) or extra(phrase.removeprefix("when ").replace("next ", ""))):
                return result
            options = []
            for t in tools:
                args = derive(phrase, t, lang)
                if args is not None:
                    options.append((t["name"], args))
            if len(options) == 1:
                name, args = options[0]
                if name in [c["name"] for c in details["candidates"]] and result.get("tool", name) == name:
                    call = dict(status="call", tool=name, arguments=args)
                    details.update(prior=result, resolved=call, reason="schema_alignment")
                    return call
            return result
        session.predict = predict
        return session
