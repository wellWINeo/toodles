"""Description-only refinements for quantified nouns, references and compound units."""
import re

from benchmarks.slots14 import _units
from benchmarks.slots16 import _SKIP_WORD, _root, resolve as frozen
from toodles.data import words
from toodles.fields12 import boolean_value
from toodles.ground import FIX, ROOM
from toodles.values3 import candidates

_SPEED = re.compile(r"\b(?:km[/ ]?h|kph|(?:km|kilomet(?:er|re)s?) (?:per|an) hour|километр\w* в час|км[/ ]ч)\b")
_BPM = re.compile(r"\b(?:beats? (?:per|a) minute|bpm|удар\w* в минуту)\b")
# Distinguish inflections from longer words merely starting with the same unit.
_METER = re.compile(r"метр(?:а|у|е|ом|ы|ов|ам|ами|ах)?")
_PERMISSION = re.compile(r"\b(?:allowed|allow or block|разрешен|доступн|разрешить или запретить)")
_NOTICE = re.compile(r"\b(?:alert|warn|notif|предупрежд|уведом|оповещ)")
_SKIP = _SKIP_WORD | set("drop other others even also less fewer additional too many them amount quantity "
                         "ежемесячно расскажи узнай их может можешь меньше столько еще после перед уже если этом таком".split())


def _number(tokens, label, nums, prior):
    if len(nums) != 1:
        return prior
    text = " ".join(w for w in tokens if not w.startswith("метр") or _METER.fullmatch(w))
    number = next(iter(nums.values()))
    for rate in (_SPEED, _BPM):
        if rate.search(text) and not rate.search(label):
            return None
        if rate.search(label):
            rest = rate.sub("", text)
            if _units(rest) or re.search(r"\b(?:mph|bpm|kph|miles?|миль|мили)\b", rest):
                return None
            return number
    if prior is None and not _units(label) and not _units(text) and text != " ".join(tokens):
        return number
    return prior


def _switch(tokens, label, prior):
    if {"не", "not", "never"} & set(tokens):
        return prior
    explicit = boolean_value(tokens)
    if explicit is not None:
        return explicit
    if _PERMISSION.search(label):
        if set(tokens) & {"forbid", "deny", "заблокируй", "stop"}:
            return False
        if set(tokens) & {"let", "permit", "пусть"}:
            return True
    if _NOTICE.search(label):
        if set(tokens) & {"unsubscribe", "stop", "отпиши", "перестань"}:
            return False
        if set(tokens) & {"warn", "notify", "предупреждай", "сообщай", "подпиши"}:
            return True
    return prior


def _reference(tokens, lang, props, context, prior, nums):
    """Use a unique syntactic cue for a place, a counted item or a person."""
    schema = {_root(w, lang) for w in words(context)}
    units = _units(" ".join(p["description"].lower() for p in props.values() if p["type"] == "integer"))
    space = units & {"km", "m", "cm", "mm", "inch"}
    permission = _PERMISSION.search(context)
    options = []
    for i, op, w in candidates(tokens, lang):
        if op != "copy" or w in _SKIP or len(w) < 2 or _root(w, lang) in schema:
            continue
        left = tokens[i - 1] if i else ""
        prev = tokens[i - 2] if i >= 2 else ""
        right = tokens[i + 1] if i + 1 < len(tokens) else ""
        score = 0
        if space:
            if left in {"от", "у", "около", "вокруг", "near", "around", "from"} or (left == "с" and prev == "рядом"):
                score = 10
            if left == "the" and prev in {"of", "from", "around", "near", "to"}:
                score = 10
        elif nums and not units:
            if (left in {"more", "fewer", "many", "столько", "еще"} and right != "of") or (left == "of" and prev == "quantity"):
                score = 9
            elif i - 1 in nums and (not right or right in _SKIP) and right != "of":
                score = 8
            elif lang == "ru" and i - 2 in nums and left.endswith("у") and right in {"в", "из"}:
                score = 8
        elif not nums:
            if permission and (left in {"let", "stop", "пусть"} or right == "s"):
                score = 10
            elif not i and right in {"give", "what", "how", "which", "дай", "что", "как", "расскажи"}:
                score = 9
            elif left in {"select", "choose", "выбери"} and right in {"and", "и"}:
                score = 9
            elif left in {"for", "для", "у"} and right in {"today", "tomorrow", "по", ""}:
                score = 8
            elif left in {"в", "in", "into"} and right in {"", "now"} and (
                _NOTICE.search(context) or prev.endswith(("ing", "ют", "ку"))):
                score = 7
            elif i == 1 and left in {"у", "я"} and right in _SKIP:
                score = 7
            elif left.endswith(("ет", "ют")) and right in {"сегодня", "завтра"}:
                score = 7
            elif not right and left == prior and left.endswith(("лась", "лся", "ing")):
                score = 7
            elif right in {"was", "were", "посмотри", "проверь", "найди"}:
                score = 7
            elif left == "the" and _root(right, lang) in schema and right not in _SKIP:
                if prior in tokens and tokens.index(prior) < i:
                    score = 6
        if score:
            options.append((score, w))
    options.sort(reverse=True)
    if not options or len(options) > 1 and options[0][0] == options[1][0]:
        return prior
    return options[0][1]


def resolve(tokens, lang, tool, raw):
    base = frozen(tokens, lang, tool, raw)
    if base["status"] not in ("call", "incomplete"):
        return base
    corrections = FIX.intersection(tokens)
    if corrections and not (corrections == {"no"} and re.search(r"\bno (?:more|less|farther) than ", " ".join(tokens))):
        return base
    props = tool["parameters"]["properties"]
    context = " ".join([tool["description"], *(p["description"] for p in props.values())]).lower()
    nums = {i: v for i, op, v in candidates(tokens, lang) if op == "number"}
    args = base["arguments"].copy()
    for key, prop in props.items():
        kind = prop["type"]
        if sum(p["type"] == kind for p in props.values()) != 1:
            continue
        label = prop["description"].lower()
        prior = args.get(key)
        if kind == "integer":
            value = _number(tokens, label, nums, prior)
        elif kind == "boolean" and (_PERMISSION.search(context) or _NOTICE.search(label)):
            value = _switch(tokens, context, prior)
        elif kind == "string" and not ROOM.search(label):
            value = _reference(tokens, lang, props, context, prior, nums)
        else:
            continue
        if value is None:
            args.pop(key, None)
        else:
            args[key] = value
    return dict(base, status="call" if set(args) == set(props) else "incomplete", arguments=args)
