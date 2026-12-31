"""Re-rank existing argument values without changing selection or completeness."""
import re

from benchmarks.guard14 import lexical
from benchmarks.polarity14 import _concept, _ACTIONS
from benchmarks.slots14 import _units
from benchmarks.slots22 import _SKIP, resolve as previous
from toodles.data import words
from toodles.ground import FIX, ROOM
from toodles.values3 import candidates


# Function words and modifiers which otherwise survive as apparent entity names.
_WEAK = _SKIP | set("""
ve re ll hey hi yep exactly especially usually sometime recently latest newest recent whole entire mode
older oldest younger youngest high low lower upper sure auto really anywhere anything
нужна нужен нужны интересует интересно дальше затем самое недавний недавно прошлый прошлой
последний последнего последняя новое крайний другого первое первую другое должны должно
откуда куда какая какое каких сразу чаще идет прямо ежедневно раньше ближе дольше влево вправо справа слева
""".split())
_PERSON = re.compile(r"\b(?:person|people|member|child|contact|recipient|employee|colleague|user|"
                     r"собеседник|сотрудник|ребенк|человек|контакт|пользовател)")
_ITEM = re.compile(r"\b(?:item|article|product|goods|object|товар|предмет|издели|продукт)")
_TARGET = re.compile(r"\b(?:destination|venue|place|location|city|мест[оа]|город|назначени)")
_LANG = re.compile(r"\b(?:язык|language)")
_UNIT_NOUN = re.compile(r"(?:minutes?|months?|days?|years?|seconds?|weeks?|hours?|times?|people|"
                         r"children|kids|adults?|visitors?|guests?|persons?|users?|members?|"
                         r"люд\w*|человек\w*|детей|ребят|взросл\w*|гост\w*|сутки|дня|дней|дни|дням|час\w*)")
_VERB = re.compile(r"(?:ать|ять|ить|еть|уть|аться|яться|ится|ется|ются|йте|ай|уй|ешь|ет|ют|ит)$")
_ANCHOR = set("in of on to from for by near as with without over under into в на от для по при из у к с".split())
_PRONOUN = set("the a an my our your this that".split())
_ASK = set("which how what where when who tell show find сколько как где когда что скажи покажи узнай".split())
_PERMIT = re.compile(r"\b(?:allow|permit|may\b|can\b|разреш|доступ|можно)")
_DENY = re.compile(r"\b(?:block(?:ing|er)?|prohibition|denial|restriction|блокировк\w*|запрет\w*)\b")
_OFF = set("disable disabled hide hidden off stop prevent disallow deny remove forbid suppress "
           "deactivate false скрой запрети прекрати отключи выключи убери спрячь перестань".split())
_ON = set("enable allow grant let show send display restore activate include "
          "разреши включи активируй добавь верни показывай отправляй записывай".split())
_EXCLUDED = set("without без".split())


def _match(token, vocab, lang):
    return any(lexical(token, other, lang) >= .77 for other in vocab)


def _entity(tokens, lang, context, label, prior, raw):
    """Prefer a unique novel noun over a function word or schema paraphrase."""
    choices = candidates(tokens, lang)
    numbers = {i for i, op, _ in choices if op == "number"}
    schema = set(words(context)) - _WEAK
    field = set(words(label)) - _WEAK
    person, place = _PERSON.search(label), _TARGET.search(label)
    options = {}
    in_schema = _match(prior, schema, lang)
    weak = bool(prior in _WEAK or in_schema or _UNIT_NOUN.fullmatch(prior) or _units(prior))
    if prior in tokens:
        j = tokens.index(prior)
        if j and tokens[j-1] in {"named","called","as","именем","названием"}:
            return prior
        explicit = ((j and _match(tokens[j-1], field, lang)) or
                    (lang == "en" and j+1 < len(tokens) and _match(tokens[j+1], field, lang)))
        if not in_schema and explicit:
            return prior
        verb = _VERB.search(prior) or (lang == "en" and prior.endswith(("ed","ing")))
        if not weak and prior == raw and not (place or person or verb):
            return prior
        if (j == 0 and _concept(prior) in _ACTIONS) or (j+1 < len(tokens) and prior.endswith(("ется","ются","ться"))):
            weak = True
    for i, op, w in choices:
        if op != "copy" or len(w) < 2 or i in numbers:
            continue
        left = tokens[i-1] if i else ""
        prev = tokens[i-2] if i >= 2 else ""
        right = tokens[i+1] if i+1 < len(tokens) else ""
        # Explicit names and compounds have priority over a generic action reading.
        before = _match(left, field, lang)
        after = _match(right, field, lang)
        action = _concept(w) in _ACTIONS
        if w in _WEAK or action:
            if not (before and not right or left in {"from","in","for","set"} and right in {"to","so"}
                    or not right and left in {"in","for"} and action):
                continue
        if _match(w, schema, lang) or _units(w) or _UNIT_NOUN.fullmatch(w):
            continue
        score = 0
        if before or after and lang == "en":
            score = 4
        if left in _ANCHOR and (not right or right in _ANCHOR or i+1 in numbers):
            score = max(score, 3 if right else 4)
        if left in _PRONOUN and prev in _ANCHOR and (not right or right in _ANCHOR):
            score = 4
        if left in _ANCHOR and not prev and (right in _WEAK or _concept(right) in _ACTIONS):
            score = 4
        if not i and right in _ANCHOR:
            score = 4
        if not i and (right in _ASK or right == "это"):
            score = 7
        if i-1 in numbers and right != "of" and len(numbers)==1 and _ITEM.search(label) and tokens[i-1].isdigit():
            score = 8
        if lang == "en":
            if right in {"is","has","was","does","s"} or left in {"does","did","contain","include","containing","without"}:
                score = 4
            if left in _PRONOUN and prev in {"does","did","is","was"}:
                score = 4
            if left in {"set","configure","put","assign","make"} and right in {"as","to","so","in","on","by"}:
                score = 7
            if person and left in {"choose","assign","give","pick","show","allow","let","send","make","put","want","set","to","from"}:
                if not w.endswith(("ing","ed")) and (left not in {"to","from"} or not right or right in {"for","as"}):
                    score = 7
            if place and (left in {"to","for"} or prev in {"to","for"} and left in _PRONOUN):
                if not right or right in _ANCHOR or right.endswith("s"):
                    score = 7
            if left in {"say","translate","define"} and right in {"in","into"}:
                score = 7
            if left in {"a","an"} and _match(right,schema,lang):
                score = 5
        else:
            if person and (left in {"для","от","у","с","пусть"} or i==1 and
                           (left.endswith(("ай","яй","уй","и","ь")) or left in {"дай","поставь","разреши"})):
                score = 7
            if place and left in {"в","из","для","у"} and (not right or right in _ANCHOR):
                score = 7
            if _LANG.search(label) and re.search(r"(?:ск|цк)(?:ая|ой|ом|ий|ого|ую)$",w):
                score = 7
            if left in {"у","для","на","по","при","в"} and (not prev or _VERB.search(right)):
                score = max(score,5)
            if right and _VERB.search(right) and left in _WEAK:
                score = max(score,3)
            if _VERB.search(w) or w.endswith(("ала","ило")):
                score -= 3
        if not i and lang=="ru" and w.endswith(("и","ь","ай","уй")):
            score -= 2
        if lang == "ru" and left in {"у","для","с"} and (not right or _match(right,schema,lang)):
            score = max(score,4)
        if w == raw:
            score += 1
        options[w] = max(score, options.get(w, -10))
    if not options:
        return prior
    if weak and len(options) == 1 and max(options.values()) >= 0:
        return next(iter(options))
    # For an existing plausible name require both strong role evidence and
    # separation from the runner-up. A tied reading always keeps the prior.
    ranked = sorted(options.items(), key=lambda p: p[1], reverse=True)
    w, score = ranked[0]
    gap = score - ranked[1][1] if len(ranked)>1 else score
    if weak:
        return w if (score >= 3 and gap >= 1) or (score >= 0 and gap >= 3) else prior
    if score >= 6 and gap >= 3:
        return w
    return prior


def _switch(tokens, lang, label, prior):
    if set(tokens) & {"не","not","never"}:
        return prior
    text=" ".join(tokens)
    # A prohibition reverses the requested value of an affirmative permission.
    if _PERMIT.search(label) and not _DENY.search(label) and _DENY.search(text):
        if set(tokens) & {"disable","off","remove","отключи","выключи","убери"}:
            return True
        if set(tokens) & {"enable","on","activate","включи","активируй"}:
            return False
    # A condition such as "when I stop" describes the trigger, not the switch.
    head = re.split(r"\b(?:when|whenever|if|когда|если)\b", text, 1)[0].split()
    tokens_before_trigger = set(head)
    if not head or tokens_before_trigger & _OFF:
        return prior
    if tokens_before_trigger & _EXCLUDED:
        return prior if tokens_before_trigger & {"allow","разреши"} else False
    if tokens_before_trigger & _ON and not tokens_before_trigger & {"only","только"}:
        return True
    content = [w for w in words(label) if len(w)>=4 and w not in {"whether","enabled","включен"}]
    if any(_match(w,content,lang) for w in head if len(w)>=4):
        overlap = head[0] in content and len(set(content) & tokens_before_trigger) >= 3
        if overlap or tokens_before_trigger & {"have","add","with","set","record","добавь","поставь"}:
            return True
    return prior


def resolve(tokens, lang, tool, raw):
    base = previous(tokens, lang, tool, raw)
    if base["status"] != "call" or FIX.intersection(tokens):
        return base
    props = tool["parameters"]["properties"]
    context = " ".join([tool["description"], *(p["description"] for p in props.values())]).lower()
    args = base["arguments"].copy()
    for key, prop in props.items():
        kind = prop["type"]
        if sum(p["type"]==kind for p in props.values()) != 1:
            continue
        label = prop["description"].lower().replace("ё","е")
        if kind == "string" and not ROOM.search(label):
            args[key] = _entity(tokens,lang,context,label,args[key],raw["arguments"].get(key))
        elif kind == "boolean":
            args[key] = _switch(tokens,lang,label,args[key])
    return dict(base,arguments=args)
