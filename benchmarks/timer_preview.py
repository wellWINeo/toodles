"""Normalize English timer queries in the two Compact 32 demos."""
import re

from toodles.values3 import _number


_MINUTE_TIMER = re.compile(
    r"(?P<head>(?:(?:can|could|would) you )?(?:please )?(?:set|start|begin) "
    r"(?:(?:a|the) )?(?:timer|countdown) (?:for )?(?:exactly )?)"
    r"(?P<amount>[a-z0-9 ]+) minutes?(?P<tail> please)?"
)


def timer_query(text):
    """Canonicalize one complete duration for routing, keeping decoder tokens intact."""
    m = _MINUTE_TIMER.fullmatch(text)
    if not m:
        return text
    amount = m["amount"].split()
    if not amount or any(len(w) > 10 for w in amount):
        return text
    minutes, end = _number(amount, 0, "en")
    if not minutes or end != len(amount):
        return text
    return f"{m['head']}{minutes * 60} seconds{m['tail'] or ''}"


class TimerRouting:
    def __init__(self, selector):
        self.selector = selector

    def select(self, text, method=None, *, trace=None):
        return self.selector.select(timer_query(text), method, trace=trace)


def adapt_timer(session, lang, tools):
    if lang == "en":
        # Only translate to seconds when the timer schema calls for them.
        from benchmarks.slots14 import _units
        timers = [t for t in tools if re.search(r"\b(timer|countdown)\b", t["description"], re.I)]
        if len(timers) == 1:
            fields = list(timers[0]["parameters"]["properties"].values())
            if (len(fields) == 1 and fields[0]["type"] == "integer"
                    and _units(fields[0]["description"].lower()) == {"seconds"}):
                session.selector = TimerRouting(session.selector)
    return session
