"""Experimental single-slot repairs for Compact 12.1, conditioned on descriptions only."""
import re

from toodles.compact11 import STOP, stem
from toodles.copy11 import _MARKERS, _SKIP
from toodles.data import words
from toodles.fields12 import DISABLE, ENABLE, RPM, VALUE, boolean_value, resolve as baseline
from toodles.ground import FIX, ROOM
from toodles.values3 import candidates


# Only infer polarity for fields asking about activation or visibility.
_SWITCH = re.compile(r"\b(?:display|visible|visibility|shown|allow|active|разреш|показ|видим|отображ|актив)")
_ON = ENABLE | set("display show visible unmute resume start add restore добавь отобрази верни возобнови".split())
_OFF = DISABLE | set("hidden invisible mute stop suppress deny заблокируй перестань прекрати выключи спрячь".split())
_WISH = re.compile(r"\b(?:want|like) to (?:see|get|receive)\b|\b(?:хочу (?:видеть|получать)|пусть .*?(?:показыва|появля))")
_SKIP_COPY = STOP | _SKIP | _MARKERS | _ON | _OFF | set("""
time date today tomorrow yesterday day days week weeks back away forward earlier later afterwards
there without between then next previous remaining again
another together still already also so just any else new old same different really directly right
set change choose select make put move bring give send take leave see let turn switch use keep get
save apply load search find add remove open close start starts end named goes called using
сразу обратно раньше позже сюда здесь туда потом перед между после без через рядом около еще
сегодня завтра вчера где когда который которая время дату день неделю больше пока снова сейчас
всех та те его ее этом эта моей такой новый другую другой разных
выбери задай поставь начни начать начнется начинается должен будет оставь сделай покажи ищи
перенеси отправь положи переключи сохрани примени открой закрой установи назови добавь убери
""".split())
_PREP = set("from to into as for with in by от из в под с со на для к".split())
_DET = set("my the a an".split())


def _root(word, lang):
    root = stem(word, lang)
    if lang == "ru":
        return re.sub(r"(?<=...)(?:ами|ями|ах|ях|ов|ам|ям)$", "", root)
    return root


def _copy(tokens, lang, tool, label, prior):
    """Rank unseen words by local syntax. Do not break ties with token order."""
    props = tool["parameters"]["properties"]
    context = [tool["description"], *(p["description"] for p in props.values())]
    schema = {_root(w, lang) for line in context for w in words(line)}
    field = {_root(w, lang) for w in words(label) if w not in _SKIP_COPY}
    choices = candidates(tokens, lang)
    numbers = {i for i, op, _ in choices if op == "number"}
    options = []
    for i, op, word in choices:
        if op != "copy" or not i or len(word) < 2 or word in _SKIP_COPY or _root(word, lang) in schema:
            continue
        left = tokens[i - 1]
        right = tokens[i + 1] if i + 1 < len(tokens) else ""
        score = 0
        after_prep = i >= 2 and tokens[i - 2] in _PREP
        if left in _MARKERS:
            score = 8
        elif _root(left, lang) in field or (lang == "en" and _root(right, lang) in field):
            score = 6
        elif (lang == "ru" and after_prep and left not in _SKIP_COPY
              and re.search(r"(?:е|у|ой|ом|ами|и|ы|а)$", left) and (not right or right in _SKIP_COPY)):
            # A declined common noun can precede the name.
            score = 5
        elif left in _PREP or (left in _DET and after_prep):
            score = 4
        elif i + 1 in numbers or (i + 2 in numbers and right in _PREP):
            score = 4
        elif lang == "en" and _root(right, lang) in schema and right not in _SKIP_COPY:
            score = 5
        elif lang == "en" and left in _DET:
            score = 3
        elif i == len(tokens) - 1 or i == 1 or _root(left, lang) in schema:
            score = 2
        if score:
            options.append((score, word))
    options.sort(reverse=True)
    if not options or len(options) > 1 and options[0][0] == options[1][0]:
        return prior
    score, word = options[0]
    plausible = prior and prior not in _SKIP_COPY and _root(prior, lang) not in schema
    if plausible and score < (5 if lang == "ru" else 6):
        return prior
    if score < 3 and (len(options) > 1 or (not prior and not numbers)):
        return prior
    return word


def _polarity(tokens, prior):
    tail = tokens[max((i + 1 for i, token in enumerate(tokens) if token in FIX), default=0):]
    if set(tail) & {"not", "не", "never"}:
        return None
    explicit = boolean_value(tail)
    if explicit is not None:
        return explicit
    signs = {w in _ON for w in tail if w in _ON or w in _OFF}
    if signs:
        return next(iter(signs)) if len(signs) == 1 else None
    if _WISH.search(" ".join(tail)):
        return True
    # In a prepositional phrase "on" alone cannot establish polarity.
    if "on" in tail[:-1] and "off" not in tail and not {"want", "let", "have"} & set(tail):
        return None
    return prior


# Distinguish units sharing a dimension when conversion is unsupported.
_UNITS = {
    "seconds": r"seconds?|секунд\w*",
    "minutes": r"minutes?|минут\w*",
    "hours": r"hours?|час(?:а|ов|ах)?",
    "percent": r"percent(?:age)?s?|процент\w*",
    "degree": r"degrees?|celsius|градус\w*|цельси\w*",
    "fahrenheit": r"fahrenheit|фаренгейт\w*",
    "point": r"points?|пункт\w*|очк\w*",
    "mm": r"mm|millimet(?:er|re)s?|мм|миллиметр\w*",
    "cm": r"cm|centimet(?:er|re)s?|см|сантиметр\w*",
    "m": r"met(?:er|re)s?|метр\w*",
    "km": r"km|kilomet(?:er|re)s?|км|километр\w*",
    "inch": r"inches|inch|дюйм\w*",
}
_UNIT = re.compile(r"\b(?:" + "|".join(f"(?P<{k}>{v})" for k, v in _UNITS.items()) + r")\b")
_RATIO = re.compile(r"\b(?:scale|scaling|zoom|magnification|growth|increase|масштаб|увеличени|рост)")


def _units(text):
    units = {m.lastgroup for m in _UNIT.finditer(RPM.sub("", text))}
    if RPM.search(text):
        units.add("rpm")
    return units


_SECONDS = {"seconds": 1, "minutes": 60, "hours": 3600}


def _integer(tokens, lang, label, prior):
    nums = [v for _, op, v in candidates(tokens, lang) if op == "number"]
    expected, actual = _units(label), _units(" ".join(tokens))
    if not nums:
        return None
    if len(expected) == 1 and expected <= _SECONDS.keys() and actual <= _SECONDS.keys():
        if not actual:
            return None
        if len(nums) == 1 and len(actual) == 1:
            seconds = nums[0] * _SECONDS[next(iter(actual))]
            n, remainder = divmod(seconds, _SECONDS[next(iter(expected))])
            return None if remainder else n
        return prior
    if actual - expected:
        return None
    if len(nums) != 1:
        return prior
    if expected == {"percent"} and nums[0] > 100 and _RATIO.search(label):
        return nums[0]
    return prior


def resolve(tokens, lang, tool, raw):
    result = baseline(tokens, lang, tool, raw)
    if result["status"] not in ("call", "incomplete"):
        return result
    args = result["arguments"].copy()
    props = tool["parameters"]["properties"]
    for key, prop in props.items():
        kind = prop["type"]
        if sum(p["type"] == kind for p in props.values()) != 1:
            continue
        label = prop["description"].lower()
        prior = args.get(key)
        if kind == "string" and not ROOM.search(label) and not FIX.intersection(tokens):
            value = _copy(tokens, lang, tool, label, prior)
        elif kind == "boolean" and (VALUE.search(label) or _SWITCH.search(label)):
            value = _polarity(tokens, prior)
        elif kind == "integer":
            value = _integer(tokens, lang, label, prior)
        else:
            continue
        if value is None:
            args.pop(key, None)
        else:
            args[key] = value
    return dict(result, status="call" if set(args) == set(props) else "incomplete", arguments=args)
