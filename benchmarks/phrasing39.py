"""Follow-up to 38. Separate location spans from word order and time modifiers."""
import re

# These clauses require information absent from the demo's single-place schemas.
_EXTRA = re.compile(
    r"\b(?:was|were|last|ago|tomorrow|yesterday|every|each|daily|tonight|next|before|"
    r"until|after|when|later|alert|remind|schedule|subscribe|forecast for|weekend|"
    r"был[оаи]?|будет|прошл\w*|следующ\w*|кажд\w*|вчера|завтра|вечером|утром|"
    r"через|после|когда|позже|ежедневно|пришли|присылай|напомни|уведом\w*)\b"
)
_UNCERTAIN = re.compile(
    r"\b(?:maybe|perhaps|unless|except|while|soon|automatically|always|usually|"
    r"иногда|всегда|возможно|наверное|пока|кроме|автоматически|скоро)\b"
)
_WAKE = re.compile(r"^(?:(?:hey|olly|siri|эй|олли|сири) )+")
_POSSESSIVE = re.compile(r"^(?:my|our|моей|моем|мою|нашей|нашем) ")
_RU_ACTION = re.compile(r"включи(?:ть)?|выключи(?:ть)?|отключи(?:ть)?|зажги|погаси")
_CLOCK = re.compile(r"(?:(?:what(?: s| is)? (?:the )?(?:local )?time(?: is it)?|"
                    r"(?:present|current|local) time|tell me (?:the )?(?:local )?time) in )(.+)")


def extra(text):
    return bool(_EXTRA.search(text) or _UNCERTAIN.search(text))


def timer_order(text, lang):
    if lang != "ru":
        return text
    text = re.sub(r"\bпожалуйста ", "", text)
    return re.sub(r"^на (.+) ((?:поставь|установи|запусти|заведи) таймер)$", r"\2 на \1", text)


def switch_order(text, lang, obj):
    """Only reorder a single explicit action, device and location."""
    if extra(text):
        return ""
    text = _WAKE.sub("", text)
    if lang == "en":
        device = re.escape(obj) + ("" if obj.endswith("s") else "s?")
        prefix = re.fullmatch(rf"in (.+) ((?:switch|turn|power) (?:on |off )?(?:the )?{device}(?: on| off)?)", text)
        if prefix:
            text = f"{prefix[2]} in {prefix[1]}"
        if re.fullmatch(rf"(?:the )?{device} (?:on|off) in .+", text):
            text = "turn " + text
        return re.sub(r"\b(?:my|our) (?=[a-z])", "", text)
    parts = text.split()
    actions = [w for w in parts if _RU_ACTION.fullmatch(w)]
    if len(actions) != 1 or parts.count(obj) != 1:
        return text
    action, = actions
    # The location must be contiguous. Never join tokens across an action.
    remaining = [i for i, t in enumerate(parts) if t not in (obj, action)]
    if len(remaining) < 2 or remaining[-1] - remaining[0] + 1 != len(remaining):
        return text
    if parts[remaining[0]] not in {"в", "во", "на"}:
        return text
    location = _POSSESSIVE.sub("", " ".join(parts[i] for i in remaining[1:]))
    return f"{action.removesuffix('ть')} {obj} в {location}"


def clock_location(text, lang, span):
    if lang == "en" and not extra(text):
        m = _CLOCK.fullmatch(_WAKE.sub("", text))
        if m:
            return span(m[1], lang)
    return None
