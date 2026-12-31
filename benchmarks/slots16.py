"""Optional phrase-level repairs after the frozen description-only slot resolver."""
import re

from benchmarks.slots15 import _SKIP, _root, resolve as frozen
from toodles.data import words
from toodles.fields12 import boolean_value
from toodles.ground import FIX, ROOM
from toodles.values3 import candidates

_SKIP_WORD = _SKIP | set("""
does did done during until through must may might would should morning evening most least
month months monthly daily year years annual yearly extra full next around between under over
current selected given opening closing correct wrong automatic automatically manual only instead pair couple several
укажи запиши внеси еще также кроме когда как так либо сколько скольки каждый который месяц года
наоборот теперь опять вчера сегодня завтра совсем сам вручную автоматически
""".split())
_TERM = re.compile(r"\b(?:word|term|label|слов|термин|метк)")
_TOGGLE = re.compile(r"\b(?:enable or disable|on or off|включ\w* или (?:от|вы)ключ\w*)\b")
_AUTO = re.compile(r"\b(?:auto\w*|автомат\w*)\b")


def _polarity(tokens, label, prior):
    if {"не", "not", "never"} & set(tokens):
        return prior
    explicit = boolean_value(tokens)
    if explicit is not None:
        return explicit
    if set(tokens) & {"stop", "cease", "перестань", "прекрати"}:
        return False
    if _AUTO.search(label):
        if set(tokens) & {"manual", "manually", "вручную"}:
            return False
        if set(tokens) & {"automatically", "автоматически", "сам", "сама"}:
            return True
    if "пусть" in tokens:
        roots = {_root(w, "ru") for w in words(label) if len(w) >= 5}
        if any(w.endswith(("ит", "ет", "ют")) and w[:-2] in roots for w in tokens):
            return True
    return prior


def _copy(tokens, lang, context, label, prior):
    """High-confidence phrase heads, with abstention when two readings tie."""
    schema = {_root(w, lang) for w in words(context)}
    field = {_root(w, lang) for w in words(label) if w not in _SKIP_WORD}
    if lang == "ru":
        field.update(w[:-1] for w in words(label) if len(w) >= 5 and w.endswith("о"))
    term = _TERM.search(label)
    choices = candidates(tokens, lang)
    numbers = {i for i, op, _ in choices if op == "number"}
    options = []
    for i, op, w in choices:
        if op != "copy" or w in _SKIP_WORD or len(w) < 2 or _root(w, lang) in schema:
            continue
        left = tokens[i - 1] if i else ""
        right = tokens[i + 1] if i + 1 < len(tokens) else ""
        prev = tokens[i - 2] if i >= 2 else ""
        score = 0
        if term and not i and right in {"give", "what", "which", "how", "дай", "как", "а", "какие"}:
            score = 12
        elif term and not right and left in {"of", "as", "to", "for", "кроме", "наоборот"}:
            score = 11
        elif not right and _root(left, lang) in field:
            score = 10
        elif lang == "en" and i and _root(right, lang) in field:
            score = 10
        elif lang == "en":
            if left in {"does", "did"} or (left == "the" and prev in {"does", "did"}):
                score = 9
            elif left in {"at", "by"} and not right:
                score = 8
            elif numbers and left in {"on", "for", "under"}:
                score = 8
            elif left in {"the", "my"} and right and right not in _SKIP_WORD:
                score = 6
        else:
            if numbers and left in {"за", "на"} and (i - 2 in numbers or (left == "за" and not prev)):
                score = 8
            elif i and right.endswith(("ет", "ется", "ют")) and left not in _SKIP_WORD and not w.endswith("ть"):
                score = 6
            elif not right and left == prior and i >= 2 and prev.endswith(("ть", "ет", "ют")):
                score = 6
            elif not right and i >= 2 and left not in _SKIP_WORD:
                score = 6 if prev in {"через", "под", "с"} else 5
        if score:
            options.append((score, w))
    options.sort(reverse=True)
    if not options or len(options) > 1 and options[0][0] == options[1][0]:
        return prior
    score, w = options[0]
    if prior in tokens and prior not in _SKIP_WORD and _root(prior, lang) not in schema:
        j = tokens.index(prior)
        # Do not displace a value explicitly introduced by its own label.
        if score <= 10 and j and _root(tokens[j - 1], lang) in field:
            return prior
        if score < 6:
            return prior
        if score == 6 and lang == "en":
            i = tokens.index(w)
            if j < i or (j == i + 1 and not numbers):
                return prior
    return w


def resolve(tokens, lang, tool, raw):
    base = frozen(tokens, lang, tool, raw)
    if base["status"] not in ("call", "incomplete") or FIX.intersection(tokens):
        return base
    props = tool["parameters"]["properties"]
    context = " ".join([tool["description"], *(p["description"] for p in props.values())]).lower()
    context = re.sub(r"(?<=\w)-(?=\w)", "", context)
    args = base["arguments"].copy()
    for key, prop in props.items():
        kind = prop["type"]
        if sum(p["type"] == kind for p in props.values()) != 1:
            continue
        label = prop["description"].lower().replace("-", "")
        if kind == "boolean" and _TOGGLE.search(context):
            value = _polarity(tokens, label, args.get(key))
        elif kind == "string" and not ROOM.search(label):
            value = _copy(tokens, lang, context, label, args.get(key))
        else:
            continue
        if value is not None:
            args[key] = value
    return dict(base, status="call" if set(args) == set(props) else "incomplete", arguments=args)
