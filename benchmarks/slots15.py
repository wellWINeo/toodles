"""Optional description-only refinements over frozen single-slot decoding."""
import re

from benchmarks.slots14 import _SKIP_COPY, _root, resolve as frozen
from toodles.data import words
from toodles.fields12 import boolean_value
from toodles.ground import FIX, ROOM
from toodles.values3 import candidates

_SKIP = _SKIP_COPY | set("""
what how when why good well where after before while whenever whose something anything available always
needs wants gets takes goes starts ends let tell know hear sign subscribe unsubscribe notify
look remember begin stop again still already also once per
пораньше попозже которые который котором которых какой какие каком каким нашей она они каждый каждого каждой
нибудь как теперь отсюда всегда обычно часто еще тогда сразу сейчас дай выдай поищи найди
оставь скажи подскажи передай пришли сообщай подпиши отпиши напомни измени поменяй настрой
""".split())
_PERSON = re.compile(r"\b(?:surname|name|author|person|фамили|имя|кличк|назван)")
_PREDICATE = re.compile(r"(?:ed|ing|ет|ют|ит|ат|ут|ал|ала|лась|лось|ется|ешь|ать|ять|ить|овать)$")


def _score(tokens, i, lang, named, numbers, schema):
    """Syntactic positions likely to be occupied by a one-word argument."""
    left = tokens[i - 1] if i else ""
    prev = tokens[i - 2] if i > 1 else ""
    right = tokens[i + 1] if i + 1 < len(tokens) else ""
    word = tokens[i]
    if lang == "en":
        # Agent, possessor, subject of a relative clause or a leading subject.
        if right == "s" or (not i and right in {"is", "needs", "wants", "gets", "has"}):
            return 9
        if (left in {"by", "from", "as"} and prev not in {"the", "a", "an"} and (not right or right in _SKIP)) or (left in {"my", "the"} and prev in {"by", "from"}):
            return 8
        if named and left in {"each", "every", "whenever", "when", "whose"}:
            return 8
        if named and (right == "as" or _PREDICATE.search(right)) and left in {"has", "with", "have"}:
            return 8
        if left in {"the", "a", "an"} and prev in {"to", "into"}:
            return 9
        if left in {"to", "for", "with"} and (not right or right in _SKIP):
            return 6
        if left == "the" and (not right or right in _SKIP):
            return 4
    else:
        if named and (not i and (right in {"нужно", "нужен", "теперь"} or _PREDICATE.search(right))
                      or left in {"когда", "пусть", "у", "для"}):
            return 8
        if _PREDICATE.search(left) and (not right or right in _SKIP) and not _PREDICATE.search(word) and not word.endswith(("ия", "ие", "ии")):
            return 8
        if not named and left in {"в", "на", "до", "к", "из", "для"} and not word.endswith(("е", "ом", "ем")):
            return 7
        if named and not right and i >= 2 and left not in _SKIP and not _PREDICATE.search(word) and not left.endswith(("ий", "ый", "ой")):
            return 6
        if i and i + 2 in numbers and right in {"на", "по", "за"}:
            return 6
    if i and i + 1 in numbers:
        return 6
    if i and not right and _root(left, lang) in schema:
        return 5
    return 0


def _name(tokens, lang, tool, label, prior):
    props = tool["parameters"]["properties"]
    context = [tool["description"], *(p["description"] for p in props.values())]
    schema = {_root(w, lang) for line in context for w in words(line)}
    named = bool(_PERSON.search(label))
    choices = candidates(tokens, lang)
    numbers = {i for i, op, _ in choices if op == "number"}
    options = []
    for i, op, word in choices:
        if op != "copy" or word in _SKIP or len(word) < 2 or _root(word, lang) in schema:
            continue
        score = _score(tokens, i, lang, named, numbers, schema)
        if score:
            options.append((score, word))
    options.sort(reverse=True)
    if not options or len(options) > 1 and options[0][0] == options[1][0]:
        return prior
    score, word = options[0]
    if prior in tokens and len(prior) == 2:
        return prior
    if prior in tokens and prior not in _SKIP and _root(prior, lang) not in schema:
        j = tokens.index(prior)
        anchors = {_root(w, lang) for w in words(label) if w not in _SKIP}
        if (j and _root(tokens[j - 1], lang) in anchors) or (lang == "en" and j + 1 < len(tokens) and _root(tokens[j + 1], lang) in anchors):
            return prior
        if lang == "ru":
            # Prefer a final bare name unless it looks like the predicate or an oblique modifier.
            modifier = not named and prior.endswith(("е", "ом", "ем"))
            predicate = named and score >= 8 and _PREDICATE.search(prior)
            if j + 2 in numbers or (j == len(tokens) - 1 and not (modifier or predicate)):
                return prior
        if lang == "ru" and numbers and score < 8 and j and tokens[j - 1] not in {"на", "в", "за"}:
            return prior
        if score < 6:
            return prior
    return word


_NOTIFY = re.compile(r"\b(?:send|alert|notif|subscribe|сообщ|присыл|отправ|уведом|оповещ|подпис)")
_OPT_IN = re.compile(r"\b(?:send|subscribe|notify|tell|sign (?:me )?up|let me know|присылай|сообщай|подпиши\w*|оповещай)\b")
_OPT_OUT = re.compile(r"\b(?:unsubscribe|stop|block|cancel|отпиши\w*|перестань|прекрати|убери|отмени)\b")


def _notify(tokens, prior):
    explicit = boolean_value(tokens)
    if explicit is not None:
        return explicit
    text = " ".join(tokens)
    if _OPT_OUT.search(text):
        return False
    if _OPT_IN.search(text) or re.search(r"\b(?:want|like) to (?:get|receive)\b", text):
        return True
    return prior


def _correction(tokens, lang):
    """Remove a disavowed scalar, keeping units and conversions with the wanted one."""
    numbers = [i for i, op, _ in candidates(tokens, lang) if op == "number"]
    if len(numbers) != 2:
        return tokens
    for i in numbers:
        if tuple(tokens[max(i - 1, 0):i]) == ("вместо",) or tuple(tokens[max(i - 2, 0):i]) == ("instead", "of"):
            end = min((j for j, op, _ in candidates(tokens, lang) if j > i), default=len(tokens))
            return tokens[:i] + tokens[end:]
    return tokens


def resolve(tokens, lang, tool, raw):
    props = tool["parameters"]["properties"]
    kinds = [p["type"] for p in props.values()]
    if kinds.count("integer") == 1:
        tokens = _correction(tokens, lang)
    base = frozen(tokens, lang, tool, raw)
    if base["status"] not in ("call", "incomplete") or FIX.intersection(tokens):
        return base
    args = base["arguments"].copy()
    for key, prop in props.items():
        kind = prop["type"]
        label = prop["description"].lower()
        if kinds.count(kind) != 1:
            continue
        if kind == "string" and not ROOM.search(label):
            value = _name(tokens, lang, tool, label, args.get(key))
        elif kind == "boolean" and _NOTIFY.search(label) and not {"не", "not", "never"}.intersection(tokens):
            value = _notify(tokens, args.get(key))
        else:
            continue
        if value is not None:
            args[key] = value
    return dict(base, status="call" if set(args) == set(props) else "incomplete", arguments=args)
