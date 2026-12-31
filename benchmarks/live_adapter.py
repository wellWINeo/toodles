"""Inference adapters for streaming demos. Keep the published archive immutable."""
import re

from benchmarks.pair38 import Engine as Experiment, FOLLOWUP, _device, _duration, _span, _PLACE, _BAD_NUMBER
from benchmarks.phrasing39 import extra
from toodles.data import LENGTH, words

# Restrict repairs to complete commands and matching roles in the supplied catalog.
_ELLIPSIS = re.compile(r"(?:the )?([a-z]+) (on|off) in (.+)")
_SPOKEN = re.compile(r"((?:turn|switch) (?:on|off) (?:the )?)([a-z]+) (?:and|in) (?:the )?([a-z ]+)")
_LIGHT_UP = re.compile(r"light up with (lights?) (?:in|n) (?:the )?([a-z ]+)")
_TIMER_NOUN = re.compile(r"\b(?:timer|countdown|таймер\w*)\b")
_TIMER_EDIT = re.compile(
    r"\b(?:paus\w*|resum\w*|stop\w*|extend\w*|shorten\w*|cancel\w*|reset\w*|restart\w*|"
    r"postpon\w*|delay\w*|snooz\w*|remov\w*|delet\w*|subtract\w*|add .+ to|remaining|"
    r"приостанов\w*|пауз\w*|продл\w*|возобнов\w*|отмен\w*|останов\w*|удал\w*|"
    r"отлож\w*|сброс\w*|добав\w* .+ к|перезапуст\w*|оставш\w*)\b"
)
_CLOCK = re.compile(r"\b(?:local time|местн\w* врем\w*)\b")
_WEATHER = re.compile(r"\b(?:weather|погод\w*)\b")
_OTHER_TIME = re.compile(
    r"\b(?:travel|drive|journey|flight|opening|opens?|closes?|depart\w*|arriv\w*|until|"
    r"ехать|идти|лететь|добираться|дорог\w*|пути|открыва\w*|закрыва\w*|прибы\w*|отправля\w*)\b"
)
_FRONT = re.compile(
    r"(?:in|в|во) (.+?) ((?:what(?: s| is)? (?:the )?(?:local )?time(?: is it)?|"
    r"(?:what(?: s| is)?|how(?: s| is)?) (?:the )?weather(?: like)?|который час|"
    r"сколько (?:сейчас )?времени|какая (?:сейчас )?погода)(?: now| сейчас| please| пожалуйста)?)"
)
_PARTIAL = re.compile(r"\b(?:хотя|подожди|отмена|передумал[аи]?|wait|actually|cancel|nevermind|never mind)$")
_EMPTY = {"weather", "time", "city", "place", "local", "погода", "погоду", "погоды", "городе", "время", "времени", "час"}


def _timer(text, lang):
    if lang == "en":
        text = re.sub(r"^put (.+) on (?:a |the )?timer$", r"set timer for \1", text)
        text = re.sub(r"\b(timer|countdown) for a (minute|second)$", r"\1 for one \2", text)
    else:
        text = re.sub(r"\bтаймер на (минуту|секунду)$", r"таймер на одну \1", text)
    return text


def _device_match(noun, devices):
    return sum(noun in {d, d+"s"} for d in devices) == 1


def _prepare(text, lang, devices, timer, locations, voice_rooms):
    """Voice-only repairs require ASR provenance. Text entered via the editor never uses them."""
    if lang == "en" and voice_rooms is not None:
        match = _SPOKEN.fullmatch(text)
        light = _LIGHT_UP.fullmatch(text)
        if match and match[3] in voice_rooms:
            noun = "light" if match[2] == "lied" else match[2]
            if _device_match(noun, devices):
                text = f"{match[1]}{noun} in {match[3]}"
        elif light and light[2] in voice_rooms and _device_match(light[1], devices):
            text = f"turn on {light[1]} in {light[2]}"
        elif timer and text.startswith("said timer "):
            proposed = "set " + text[5:]
            if _duration(proposed, lang, True):
                text = proposed
    if timer:
        proposed = _timer(text, lang)
        if proposed != text and _duration(proposed, lang, True):
            return proposed
    if devices:
        if lang == "ru":
            text = re.sub(r"^(включи|выключи|зажги|погаси|отключи) пожалуйста ", r"\1 ", text)
        else:
            match = _ELLIPSIS.fullmatch(text)
            if match and _device_match(match[1], devices):
                text = "turn " + text
    if locations:
        match = _FRONT.fullmatch(text)
        if match and _span(match[1], lang) and not extra(text):
            return f"{match[2]} {'in' if lang == 'en' else 'в'} {match[1]}"
    return text


class Engine:
    """Open one session per language and catalog. Pass a full revision to predict."""
    def __init__(self, *, frozen=None):
        self.core = Experiment(FOLLOWUP, frozen=frozen)

    def open(self, lang, tools):
        session = self.core.open(lang, tools)
        devices = {t["name"]: d[0] for t in tools if (d := _device(t, lang))}
        # Reuse the unique, seconds-only field check from the router.
        timer = getattr(session.selector, "timer", None)
        timer_edits = set()
        locations = {}
        for tool in tools:
            desc = tool["description"].casefold()
            if _TIMER_NOUN.search(desc) and _TIMER_EDIT.search(desc):
                timer_edits.add(tool["name"])
            props = tool["parameters"]["properties"]
            clock = bool(_CLOCK.search(desc))
            if len(props) == 1 and (clock or _WEATHER.search(desc)):
                key, prop = next(iter(props.items()))
                if prop["type"] == "string" and _PLACE.fullmatch(prop["description"].casefold()):
                    locations[tool["name"]] = key, clock
        infer = session.predict

        def predict(text, soft=None, *, trace=None, voice_rooms=None):
            tokens = words(text) if isinstance(text, str) else list(text)
            if len(tokens) > LENGTH:
                raise ValueError("Transcript too long")
            source = " ".join(tokens)
            query = source
            if soft is None and not (isinstance(text, str) and _BAD_NUMBER.search(text)):
                query = _prepare(source, lang, devices.values(), timer, locations, voice_rooms)
            # Never splice or reorder position-aligned CTC vectors.
            changed = query != source and len(query.split()) <= LENGTH
            result = infer(query if changed else text, soft, trace=trace)
            if trace is not None and changed:
                trace["transcript"] = source
                trace["normalized"] = query
            name = result.get("tool")
            # A duration field alone cannot distinguish creation from editing.
            if name in timer_edits and _duration(query, lang, True):
                result = {"status": "no_call"}
            if name in locations:
                key, clock = locations[name]
                if clock and _OTHER_TIME.search(source):
                    result = {"status": "no_call"}
                elif result["arguments"].get(key) in _EMPTY or source.split()[-1:] in (["in"], ["в"], ["во"]):
                    result = dict(status="incomplete", tool=name, arguments={})
            if name in devices and _PARTIAL.search(source):
                result = {"status": "no_call"}
            if trace is not None:
                if trace["reason"] == "selected" and result["status"] == "no_call":
                    trace["reason"] = "argument_guard"
                trace["resolved"] = result
            return result

        session.predict = predict
        return session
