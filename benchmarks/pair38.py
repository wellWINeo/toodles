"""Experimental, opt-in adapters over the unmodified Compact 32 release."""
from copy import deepcopy
import re

from benchmarks.pair32 import Engine as Frozen
from benchmarks import phrasing39
from benchmarks.slots14 import _units
from benchmarks.timer_preview import adapt_timer
from toodles.data import words
from toodles.duration6 import _seconds, _UNITS
from toodles.ground import ROOM, FIX
from toodles.infer3 import validate_tools
from toodles.values3 import _number, candidates

# S = span, U = units, R = guarded second look, D = descriptions alone.
VARIANTS = ("base", "S", "U", "R", "SU", "SR", "UR", "SUR", "D", "SUD", "SURG")
DEFAULT = "SURG"
FOLLOWUP = "v39"
_PAIR = re.compile(r"\b(turn|switch|power) (on|off) or (off|on)\b", re.I)
_PLACE = re.compile(r"^(?:(?:name of (?:the )?)?(?:place|location|city)(?: name)?|(?:название )?(?:мест[оа]|город[а]?))$")
_TIMER = re.compile(r"\b(?:timer|countdown|таймер)\b", re.I)
_ALIASES = {
    "en": {"sec": "seconds", "secs": "seconds", "s": "seconds", "min": "minutes", "mins": "minutes"},
    "ru": {"сек": "секунд", "с": "секунд", "мин": "минут"},
}
_TIMER_FORM = {
    "en": re.compile(r"(?:(?:set|start|begin) )?(?:(?:a|the) )?(?:(?:timer|countdown) (?:for )?(?:exactly )?(.+)|(.+) (?:timer|countdown))"),
    "ru": re.compile(r"(?:(?:(?:поставь|установи|запусти|заведи|включи) (?:мне )?)?таймер|засеки) (?:на )?(?:ровно )?(.+)"),
}
_LEAD = re.compile(r"^(?:(?:hey alexa|alexa|please|can you|could you|would you|пожалуйста|алиса|сбер|можешь|давай) )+")
_TAIL = re.compile(r" (?:please|right now|now|пожалуйста|сейчас)$")
_FORBIDDEN = set("""
the a an and or then also only but with except if unless at after before until for in by when without
no never not don dont cancel stop tomorrow today tonight later all every both other another any
instead once again more less than next yesterday here please now this that do will is are
on off switch turn light lights turn timer minutes seconds hours just yet dim brighten instead
и или а потом еще только но если без кроме когда после через до для на в во к
не ни нет отбой отмена отмени стоп стой завтра сегодня позже вечером все всех обе обоих
свет таймер включи выключи минут секунд часов убавь прибавь сейчас пожалуйста затем
""".split()) | FIX
_BARE = {"room", "rooms", "place", "city", "there", "it", "living", "dining", "комната", "комнате", "месте", "городе", "там", "ней"}
_BAD_NUMBER = re.compile(r"[−–—+/-]\s*\d|\d[.,:/]\d|\d\s*%")


def _clean(text):
    return _TAIL.sub("", _LEAD.sub("", text))


def _duration(text, lang, refined=False):
    """Parse the entire timer request. No bare numbers or partial consumption."""
    text = _clean(text)
    if refined:
        text = phrasing39.timer_order(text, lang)
    match = _TIMER_FORM[lang].fullmatch(text)
    if not match:
        return None
    raw = next(x for x in match.groups() if x)
    parts = re.sub(r"(?<=\d)(?=[a-zа-я])", " ", raw).split()
    if any(len(w) > 10 for w in parts):
        return None
    parts = [_ALIASES[lang].get(w, w) for w in parts]
    # The release parser already handles descending compound durations and hours.
    seconds = _seconds(parts, lang)
    if seconds is not None:
        return seconds
    if len(parts) < 2:
        return None
    amount, end = _number(parts, 0, lang)
    if not amount or end != len(parts) - 1:
        return None
    scale = _UNITS[lang].get(parts[-1])
    return amount * scale if scale else None


def _span(raw, lang, room=False):
    """A bounded contiguous mention. Preserve the four historical room IDs."""
    tokens = raw.removeprefix("the ").split()
    if (not 1 <= len(tokens) <= 4 or _FORBIDDEN.intersection(tokens)
            or not all(t.isalpha() for t in tokens) or " ".join(tokens) in _BARE):
        return None
    if room and len(tokens) == 1:
        for _, op, value in candidates(tokens, lang):
            if op == "room":
                return value
    return " ".join(tokens)


def _switch(text, lang, obj, refined=False):
    """Extract one device, direction and explicit location, or decline the retry."""
    text = _clean(text)
    if refined:
        text = phrasing39.switch_order(text, lang, obj)
    if lang == "en":
        if obj == "light":
            text = re.sub(r"^light up (the )?lights? (?:in|n) ", "turn on light in ", text)
        # The device noun comes from the schema. Match a whole noun, not a prefix.
        m = re.fullmatch(r"(?:turn|switch|power) (.*)", text)
        if not m:
            return None
        body = m[1].split()
        signs = [w for w in body if w in ("on", "off")]
        if len(signs) != 1:
            return None
        idx = body.index(signs[0])
        if idx and idx != len(body)-1 and body[idx+1] != "in":
            return None
        body.pop(idx)
        device = re.escape(obj) + ("" if obj.endswith("s") else "s?")
        match = re.fullmatch(rf"(?:the )?(?:{device} in (.+)|(.+) {device})", " ".join(body))
        state = signs[0] == "on"
    else:
        device = re.escape(obj)
        match = re.fullmatch(rf"(включи|выключи|отключи|зажги|погаси) {device} (?:в|на) (.+)", text)
        if not match:
            return None
        state = match[1] in ("включи", "зажги")
    if not match:
        return None
    raw = match[2] if lang == "ru" else match[1] or match[2]
    value = _span(raw, lang, room=True)
    return (state, value) if value else None


def _device(tool, lang):
    props = tool["parameters"]["properties"]
    if sorted(p["type"] for p in props.values()) != ["boolean", "string"]:
        return None
    key = next(k for k, p in props.items() if p["type"] == "string")
    if not ROOM.search(props[key]["description"].lower()):
        return None
    desc = " ".join(words(tool["description"]))
    pattern = (r"(?:turn|switch|power) (?:on or off|off or on) (?:the )?([a-z]+)" if lang == "en"
               else r"(?:включить или выключить|выключить или включить) ([а-я]+)")
    m = re.fullmatch(pattern, desc)
    if m:
        return m[1], key, next(k for k in props if k != key)


def _expanded(tools):
    result = deepcopy(tools)
    for tool in result:
        if any(p["type"] == "boolean" for p in tool["parameters"]["properties"].values()):
            tool["description"] = _PAIR.sub(
                lambda m: f"{m[1]} {m[2]} or {m[1]} {m[3]}" if m[2].lower() != m[3].lower() else m[0],
                tool["description"])
    return result


class _Routing:
    def __init__(self, base, alternate, devices, timer, lang, refined, clocks):
        self.base, self.alternate = base, alternate
        self.devices, self.timer, self.lang = devices, timer, lang
        self.refined, self.clocks = refined, clocks

    def _masked(self, name, text):
        if name in self.clocks and phrasing39.clock_location(_clean(text), self.lang, _span):
            return "what time is it in place"
        if name in self.devices:
            obj, _, _ = self.devices[name]
            parsed = _switch(text, self.lang, obj, self.refined)
            if parsed:
                state, _ = parsed
                return (f"turn {'on' if state else 'off'} {obj} in room" if self.lang == "en"
                        else f"{'включи' if state else 'выключи'} {obj} в комнате")
        return None

    def select(self, text, method=None, *, trace=None):
        info = trace if trace is not None else {}
        seconds = _duration(text, self.lang, self.refined) if self.timer else None
        if seconds:
            query = (f"set timer for {seconds} seconds" if self.lang == "en"
                     else f"поставь таймер на {seconds} секунд")
            j = self.base.select(query, method, trace=info)
            if j and info["candidates"][0]["name"] == self.timer:
                info["duration_seconds"] = seconds
                return j
            # A normalized query must not activate a different tool.
        j = self.base.select(text, method, trace=info)
        if j or self.alternate is None or info["reason"] != "no_call":
            return j
        name = info["candidates"][0]["name"]
        query = self._masked(name, text)
        if not query:
            return 0
        # The raw top candidate must also win, uniquely and above the same
        # cutoff, with both directions explicit and the room value masked.
        second = {}
        k = self.alternate.select(query, method, trace=second)
        if k and second["candidates"][0]["name"] == name:
            info["first_view"] = {key: info[key] for key in ("query", "reason", "candidates", "threshold")}
            info.update(second)
            return k
        return 0


class Engine:
    """The same Engine.open / session.predict API as Compact 32."""
    def __init__(self, variant=DEFAULT, *, frozen=None):
        if variant not in (*VARIANTS, FOLLOWUP):
            raise ValueError(variant)
        self.variant = variant
        self.frozen = frozen if frozen is not None else Frozen()

    def open(self, lang, tools):
        validate_tools(tools)
        refined = self.variant == FOLLOWUP
        variant = DEFAULT if refined else self.variant
        expanded = _expanded(tools) if lang == "en" else tools
        session = adapt_timer(self.frozen.open(lang, tools), lang, tools)
        if variant == "base":
            return session
        devices = {t["name"]: d for t in tools if (d := _device(t, lang))}
        places = {}
        for t in tools:
            props = t["parameters"]["properties"]
            if len(props) == 1:
                key, prop = next(iter(props.items()))
                if prop["type"] == "string" and _PLACE.fullmatch(prop["description"].lower()):
                    places[t["name"]] = key
        clocks = {t["name"] for t in tools if refined and t["name"] in places
                  and re.search(r"\blocal time\b", t["description"], re.I)}
        timers = [t for t in tools if _TIMER.search(t["description"])]
        timer = None
        if len(timers) == 1:
            fields = timers[0]["parameters"]["properties"]
            if len(fields) == 1:
                field = next(iter(fields.values()))
                label = field["description"].lower()
                if refined:
                    label = re.sub(r"\bsecs?\b", "seconds", label)
                    label = re.sub(r"\bсек\b", "секунд", label)
                if field["type"] == "integer" and _units(label) == {"seconds"}:
                    timer = timers[0]["name"]
        alternate = None
        if "D" in variant or ("R" in variant and (devices or clocks)):
            alternate = adapt_timer(self.frozen.open(lang, expanded), lang, expanded).selector
        if "D" in variant:
            session.selector, alternate = alternate, None
        if alternate is not None or ("U" in variant and timer):
            session.selector = _Routing(session.selector, alternate, devices,
                                        timer if "U" in variant else None, lang, refined, clocks)
        original = session.resolve

        def resolve(tokens, locale, tool, raw):
            result = original(tokens, locale, tool, raw)
            if result["status"] not in ("call", "incomplete"):
                return result
            args = result["arguments"].copy()
            props = tool["parameters"]["properties"]
            name, text = tool["name"], " ".join(tokens)
            if "U" in variant and name == timer:
                seconds = _duration(text, lang, refined)
                if seconds:
                    args[next(iter(props))] = seconds
                elif "G" in variant and result["status"] == "call":
                    return {"status": "no_call"}
            if "S" in variant and name in devices:
                obj, key, flag = devices[name]
                parsed = _switch(text, lang, obj, refined)
                if parsed and args.get(flag) is parsed[0]:
                    args[key] = parsed[1]
                elif "G" in variant and result["status"] == "call":
                    return {"status": "no_call"}
            if "S" in variant and name in places:
                key = places[name]
                if refined and phrasing39.extra(text):
                    return {"status": "no_call"}
                tail = re.split(r"\b(?:in|for|в|во) ", _clean(text))
                if len(tail) == 2 and not FIX.intersection(tokens):
                    place = _span(tail[-1], lang)
                    if place and (args.get(key) in place.split() or
                                  name in clocks and phrasing39.clock_location(_clean(text), lang, _span)):
                        args[key] = place
            return dict(result, status="call" if args.keys() == props.keys() else "incomplete", arguments=args)

        session.resolve = resolve
        predict = session.predict

        def guarded_predict(text, soft=None, *, trace=None):
            result = predict(text, soft, trace=trace)
            # Check punctuation before accepting a duration from word tokens.
            if (timer and isinstance(text, str) and result.get("tool") == timer
                    and _BAD_NUMBER.search(text)):
                result = {"status": "no_call"}
            if trace is not None and result["status"] == "no_call" and trace["reason"] == "selected":
                trace["reason"] = "argument_guard"
            return result

        if "G" in variant:
            session.predict = guarded_predict
        return session
