"""Experimental, conservative timer normalization for complete text only.

Never feed shortened text alongside CTC rows aligned to the original tokens.
"""
from .values3 import _number

_UNITS = {
    "ru": {"час": 3600, "часа": 3600, "часов": 3600, "минуту": 60, "минута": 60,
           "минуты": 60, "минут": 60, "секунду": 1, "секунда": 1, "секунды": 1, "секунд": 1},
    "en": {"hour": 3600, "hours": 3600, "minute": 60, "minutes": 60, "second": 1, "seconds": 1},
}
# Require a positive timer request. Unknown modifiers (including alarm clock
# times, corrections, update operations and extra numeric slots) abstain.
_PREFIX = {
    "ru": set("салют сбер афина джой алиса сейчас поставь поставить включи включить установи установить "
              "запусти запустить засеки засечь заведи мне пожалуйста давай таймер".split()),
    "en": set("hey alexa please can could you would now just start begin set make me a the timer countdown".split()),
}


def _seconds(parts, lang):
    """Match the entire span. Accept distinct units in descending order only."""
    pos, total, last, count = 0, 0, 3601, 0
    units = _UNITS[lang]
    while pos < len(parts):
        if pos and parts[pos] == ("и" if lang == "ru" else "and"):
            pos += 1
        if pos == len(parts):
            return None
        if lang == "ru" and parts[pos] in ("час", "минуту", "секунду"):
            n = 1
        elif lang == "en" and parts[pos] in ("a", "an"):
            n = 1
            pos += 1
            if pos == len(parts) or parts[pos] not in ("hour", "minute", "second"):
                return None
        else:
            n, pos = _number(parts, pos, lang)
        if not n or pos == len(parts):
            return None
        scale = units.get(parts[pos])
        if scale is None or scale >= last:
            return None
        last = scale
        total += n * scale
        count += 1
        pos += 1
    # Unit-only minutes and seconds are already handled by v0.2.
    return total if count > 1 or last == 3600 else None


def normalize_duration(tokens: list[str], lang: str) -> list[str]:
    """Replace one explicit timer duration in data.words tokens, or return a copy."""
    if lang not in _UNITS:
        raise ValueError(lang)
    original = list(tokens)
    text = [w.lower().replace("ё", "е") for w in tokens]
    heads = ("таймер",) if lang == "ru" else ("timer", "countdown")
    positions = [i for i, t in enumerate(text) if t in heads]
    if len(positions) != 1:
        return original
    start = positions[0] + 1
    if not set(text[:start]) <= _PREFIX[lang]:
        return original
    exact = "ровно" if lang == "ru" else "exactly"
    if start < len(text) and text[start] == exact:
        start += 1
    if start < len(text) and text[start] in (("на", "через") if lang == "ru" else ("for",)):
        start += 1
    if start < len(text) and text[start] == exact:
        start += 1
    end = len(text) - int(text[-1] == ("пожалуйста" if lang == "ru" else "please"))
    duration = text[start:end]
    if not duration or any(t.isdecimal() and len(t) > 10 for t in duration):
        return original
    seconds = _seconds(duration, lang)
    if seconds is None:
        return original
    suffix = "seconds"
    if lang == "ru":
        suffix = "секунд"
        if seconds % 100 not in range(11, 15):
            if seconds % 10 == 1:
                suffix = "секунду"
            elif seconds % 10 in (2, 3, 4):
                suffix = "секунды"
    return original[:start] + [str(seconds), suffix] + original[end:]
