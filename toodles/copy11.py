"""Conservative one-word copy repair using only the schema and the utterance."""
from .data import words
from .ground import FIX, ROOM
from .values3 import candidates

_SKIP = set("""
a an the to of on from by for in with off as at into out over up down my this that it its your
and is be have has do me you please i want need will should can could would first last end start
all every each both other another any some more these those
seconds second minute minutes hour hours percent degrees now again about no not
в на и с к по у за для от из до под со во не но а же я мне нам тебя мой эту этой этот это
что чтобы пусть есть будет должен надо нужно хочу пожалуйста сейчас потом только конце начале
все каждый другой еще этих самых эту
минут минуту минуты секунд секунды секунду часов процента процентов градусов
""".split())
_MARKERS = set("named called titled именем названием словом".split())


def _matches(word, keys):
    if len(word) < 3 or word in _SKIP:
        return False
    for key in keys:
        if word == key:
            return True
        shortest = min(len(word), len(key))
        if shortest < 3 or abs(len(word) - len(key)) > 3:
            continue
        # Permit a changed case ending in Cyrillic, or a suffix in English.
        stem = shortest if word.isascii() else max(3, shortest - 1)
        if word[:stem] == key[:stem]:
            return True
    return False


def repair(tokens, lang, tool, result):
    """After grounding, replace at most one string when a unique local cue wins."""
    if result["status"] not in ("call", "incomplete") or FIX.intersection(tokens):
        return result
    props = tool["parameters"]["properties"]
    strings = [(k, p["description"]) for k, p in props.items() if p["type"] == "string"]
    if len(strings) != 1 or ROOM.search(strings[0][1].lower()):
        return result
    key, label = strings[0]
    field = set(words(label)) - _SKIP
    description = words(tool["description"])
    anchors = set(field)
    if lang == "en":
        anchors.update(w for a, w in zip(description, description[1:]) if a in {"a", "an"})
    else:
        # Compound nouns often have a shorter standalone form in speech.
        anchors.update(w[i:] for w in field for i in range(3, len(w) - 3))
    schema = anchors | set(description)
    for p in props.values():
        schema.update(words(p["description"]))
    prior = result["arguments"].get(key)
    options = []
    for i, op, word in candidates(tokens, lang):
        if op != "copy" or not i or len(word) < 2 or word in _SKIP or _matches(word, schema):
            continue
        left = tokens[i - 1]
        right = tokens[i + 1] if i + 1 < len(tokens) else ""
        score = 0
        if left in _MARKERS:
            score = 8
        elif _matches(left, anchors):
            score = 4 + int(_matches(left, field))
        if lang == "en" and _matches(right, anchors):
            score = max(score, 4 + int(_matches(right, field)) + int(left in {"the", "a", "an", "my"}))
        if score:
            options.append((score, word))
    options.sort(reverse=True)
    if not options or (len(options) > 1 and options[0][0] == options[1][0]):
        return result
    value = options[0][1]
    if value == prior:
        return result
    args = {**result["arguments"], key: value}
    return dict(result, status="call" if set(args) == set(props) else "incomplete", arguments=args)
