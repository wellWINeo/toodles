"""Experimental corrections after reviewing the second test. No fitting or tool IDs."""
import re

from .compact12 import Engine as Frozen
from .compact11 import CompactRecognizer
from .ground import FIX
from .values3 import candidates

RPM = re.compile(r"\b(rpm|rev(?:olution)?s? (?:a|per) minute|оборот\w* в минуту)\b")
OTHER_UNIT = re.compile(r"\b(?:секунд|минут|час|second|minute|hour|процент|percent|градус|degree|celsius|цельсия)")
ENABLE = set("enable activate show unhide allow включи включить активируй покажи разреши".split())
DISABLE = set("disable deactivate hide remove block выключи отключи выключить отключить убери скрой запрети".split())
VALUE = re.compile(r"\b(?:enabled?|on or off|whether to show|включ|показывать ли)")


def boolean_value(tokens):
    # Resolve explicit polarity before bare 'on', which is also a preposition.
    # Restrict to the latest correction and decline conflicting strong cues.
    tail = tokens[max((i+1 for i,t in enumerate(tokens) if t in FIX),default=0):]
    explicit = {t in ENABLE for t in tail if t in ENABLE or t in DISABLE}
    for i,w in enumerate(tail):
        if w in ("turn","switch","power"):
            part = next((p for p in tail[i+1:] if p in ("off","on")),None)
            if part:
                explicit.add(part=="on")
    return explicit.pop() if len(explicit)==1 else None


def resolve(tokens,lang,tool,raw):
    result = CompactRecognizer.resolve(tokens,lang,tool,raw)
    props = tool["parameters"]["properties"]
    if result["status"] not in ("call","incomplete"):
        return result
    args = result["arguments"].copy()
    booleans = [k for k,p in props.items() if p["type"]=="boolean"]
    if len(booleans)==1 and VALUE.search(props[booleans[0]]["description"].lower()):
        value = boolean_value(tokens)
        if value is not None:
            args[booleans[0]] = value
    ints = [k for k,p in props.items() if p["type"]=="integer"]
    if len(ints)==1 and RPM.search(props[ints[0]]["description"].lower()):
        nums = [v for _,op,v in candidates(tokens,lang) if op=="number"]
        text = RPM.sub("", " ".join(tokens))
        args.pop(ints[0],None)
        explicit = RPM.search(" ".join(tokens)) or re.search(r"\bоборот\w*\b",text)
        if explicit and len(nums)==1 and not OTHER_UNIT.search(text):
            args[ints[0]] = nums[0]
    return dict(result,arguments=args,status="call" if set(args)==set(props) else "incomplete")


class Engine(Frozen):
    def open(self,lang,tools):
        session=super().open(lang,tools)
        session.resolve=resolve
        return session
