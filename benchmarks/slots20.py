"""Description-conditioned, one-word pointer and scalar disambiguation."""
from functools import lru_cache
import re
import numpy as np

from benchmarks.guard14 import evaluate, lexical
from benchmarks.slots14 import _units
from benchmarks.slots18 import _SKIP, resolve as frozen
from toodles.compact11 import DEFAULT
from toodles.copy11 import _MARKERS
from toodles.data import words
from toodles.fields12 import boolean_value
from toodles.ground import FIX, ROOM
from toodles.values3 import candidates

ROOT = DEFAULT.parent / "slots20"

# Context categories, independent of the menu and the spelling of identifiers.
_IGNORE = _SKIP | set("""
much many those themselves someone anyone everyone they him her with if too together currently already
wanted these such being waiting going own doing could please them does really about just got new would
раз где каждую этой что моего кто почему можно тебя будет будут него меня везде вместе самого этим
сейчас новое своим сама чего затем наш туда нужны пора нами сделать получить все когда данное уже
""".split())
_DET = set("my the a an your their our".split())
_PREP = set("from around into in to about for under near at as by of with before о у вокруг от к из с со для под в над на за до".split())
_NAME = re.compile(r"\b(?:name|title|label|person|nickname|surname|имя|фамил|кличк|назван|заголов)")
_LOC = re.compile(r"\b(?:city|place|region|country|destination|town|город|населен|стран|област|регион|мест[оа])")
_WORD = re.compile(r"\b(?:keyword|phrase|term|word|слов|термин|запрос)")
_MEASURE = re.compile(r"(?:kilo|milli)?grams?|(?:кило|милли)?грамм\w*|kgs?|кг|литр\w*|lit(?:er|re)s?|oz|ounces?")
_ACTION = re.compile(r"(?:ing|ed|ет|ют|ит|ат|ут|ал|ала|лась|лось|ется|ешь|ать|ять|ить|овать|ись|йте|ай|уй)$")
_ADJ = re.compile(r"(?:ого|ому|ими|ыми|ая|ее|ий|ый|ое|ую|ые|ом|ой|able|ical|ive|ly)$")
# These are words for the kind of entity being named, not necessarily the actual values.
_ENTITY = re.compile(r"(?:orders?|shipments?|parcel|package|conversation|group|chat|thread|folder|album|headset|"
                     r"посылк|заказ|отправлен|бесед|диалог|переписк|чат|кафе|ресторан|клип|дорожк|"
                     r"альбом|аудио|запис|каталог|папк|файл|гарнитур|тег|ярлык|метк|звук|трек)")
_NUMBER = re.compile(r"(?:quantity|amount|volume|гост|люд|мест|человек|персон|seats?|visitors?|guests?|people|persons?)")


def matrix(tokens, lang, label, context):
    """Token, two neighbours each way, marker classes, and schema similarity."""
    field = [w for w in words(label) if w not in _IGNORE]
    schema = [w for w in words(context) if w not in _IGNORE]
    choices = candidates(tokens,lang)
    copies = [(i,w) for i,op,w in choices if op == "copy"]
    nums = {i for i,op,w in choices if op == "number"}
    def features(i,w):
        def sim(a):
            return max((lexical(w,x,lang) for x in a),default=0.)
        return [len(w),w in _IGNORE,w in _DET,w in _PREP,i in nums,w in _MARKERS,
                bool(_ACTION.search(w)),bool(_ADJ.search(w)),bool(_MEASURE.fullmatch(w)),
                bool(_ENTITY.match(w)),bool(_NUMBER.match(w)),
                sim(schema),sim(field),bool(_units(w))]
    ctx = [features(i,w) for i,w in enumerate(tokens)]
    zero = [0]*len(ctx[0]) if ctx else []
    def lookup(i):
        return ctx[i] if 0<=i<len(tokens) else zero
    x=[]
    for i,w in copies:
        left = tokens[i-1] if i else ""
        right = tokens[i+1] if i+1<len(tokens) else ""
        x.append([i,len(tokens)-i-1,(i+1)/len(tokens),len(tokens),len(nums),
                  bool(_NAME.search(label)),bool(_LOC.search(label)),bool(_WORD.search(label)),
                  right=="s",left in {"in","at","into","в"},left in {"of","из","для","for"},
                  left in {"от","с","у","к","by","from"},right in {"of","для","to","на","из"},
                  *lookup(i),*lookup(i-1),*lookup(i+1),*lookup(i-2),*lookup(i+2)])
    return [w for i,w in copies],np.asarray(x,dtype=np.float32)


@lru_cache(maxsize=2)
def _load(lang):
    with np.load(ROOT/f"{lang}.npz",allow_pickle=False) as f:
        return dict(f)


def _pointer(tokens,lang,label,context,prior):
    delta=4.0 if lang=="en" else 3.5
    if prior and len(tokens)>1 and tokens[0]==prior and tokens[1] in {"give","what","how","is","needs","wants"}:
        return prior
    if prior in tokens:
        j=tokens.index(prior)
        if j and tokens[j-1]=="у":
            return prior
        if lang=="ru" and j and j+1<len(tokens) and _ACTION.search(tokens[j+1]) and _NAME.search(label):
            return prior
    vals,x=matrix(tokens,lang,label,context)
    if len(vals)<2 or prior not in vals:
        return prior
    scores=evaluate(_load(lang),x)
    j=int(np.argmax(scores))
    if vals[j] in _IGNORE or vals[j] in words(label):
        return prior
    previous=max(s for s,w in zip(scores,vals) if w==prior)
    if scores[j]>0 and scores[j]-previous>delta and np.sum(scores==scores[j])==1:
        return vals[j]
    return prior


_LANGUAGE = re.compile(r"\b(?:language|язык)")
_MONEY = re.compile(r"\b(?:currency|валют)")
_EXCHANGE = re.compile(r"(?:buy|sell|purchase|exchange|pay|сто|куп|прода|сда|обмен|покуп)")
_PEOPLE = re.compile(r"\b(?:visitors?|guests?|persons?|people|гост|люд|человек|персон)")
_AUTO = re.compile(r"\b(?:automatic|автоматич)")
_ALERT = re.compile(r"\b(?:remind|notif|alert|напомин|уведом|оповещ)")
_ACCESS = re.compile(r"\b(?:access|permission|allow|доступ|разреш)")
_SWITCH = re.compile(r"\b(?:enable or disable|on or off|включ\w* или (?:от|вы)ключ\w*)\b")


def _cue(tokens,lang,label,context,prior):
    # Unit phrases, apposition, possession, and explicit names.
    anchors = []
    schema = {w for w in words(context) if w not in _IGNORE}
    for i,op,w in candidates(tokens,lang):
        if op!="copy" or w in _IGNORE or len(w)<2 or w in schema:
            continue
        left = tokens[i-1] if i else ""
        prev = tokens[i-2] if i>1 else ""
        right = tokens[i+1] if i+1<len(tokens) else ""
        if left in _MARKERS:
            return w
        if _LANGUAGE.search(label):
            if (left=="на" and w.endswith(("ский","ском","цкий","цком"))) or left=="into":
                anchors.append(w)
            elif right in {"translation","interpretation","language"}:
                anchors.append(w)
        elif _MONEY.search(label):
            if max((lexical(w,d,lang) for d in schema),default=0.)>.75:
                continue
            if _EXCHANGE.match(left) or left in {"за","for"} or right=="cost":
                anchors.append(w)
        elif _LOC.search(label) and left in {"in","в"} and not _ADJ.search(w):
            anchors.append(w)
        elif _NAME.search(label):
            if (lang=="ru" and (noun:=_ENTITY.match(left)) and len(left)-noun.end()<=2 and
                not left.endswith(("ов","ой","ых","их")) and not _ACTION.search(w) and not _NUMBER.match(w)):
                anchors.append(w)
            elif lang=="en" and _ENTITY.match(right) and left in _DET:
                anchors.append(w)
            elif _PEOPLE.search(context) and left=="at":
                anchors.append(w)
            elif _MEASURE.fullmatch(left) or left=="of" and _MEASURE.fullmatch(prev):
                if not _ACTION.search(w):
                    anchors.append(w)
            elif _ALERT.search(context) and left=="the" and not right:
                anchors.append(w)
    return anchors[0] if len(set(anchors))==1 else _pointer(tokens,lang,label,context,prior)


def _switch(tokens,context,prior):
    if {"не","not","never"} & set(tokens):
        return prior
    if not any(r.search(context) for r in (_SWITCH,_ALERT,_ACCESS)):
        return prior
    value=boolean_value(tokens)
    if value is not None:
        return value
    if set(tokens) & {"stop","unsubscribe","exclude","перестань","перестанет","запрети","прекрати","отмени"}:
        return False
    if _ALERT.search(context) and (set(tokens) & {"remind","notify","напоминай","сообщай","присылай"} or
        re.search(r"\b(?:want|like|хочу)\b.*\b(?:remind|alert|notif|напомин|уведом)", " ".join(tokens))):
        return True
    if _ACCESS.search(context) and (set(tokens) & {"accessible","permit","let"} or
        any(w.startswith("доступн") for w in tokens)):
        return True
    if _AUTO.search(context) and (set(tokens) & {"include","automatically","пусть","автоматически"} or
        re.search(r"\b(?:set up|настрой)\b.*\b(?:automatic|автоматич)", " ".join(tokens))):
        return True
    if _SWITCH.search(context) and "пусть" in tokens and any(w.endswith(("ит","ет","ют")) for w in tokens):
        return True
    return prior


def resolve(tokens,lang,tool,raw):
    base=frozen(tokens,lang,tool,raw)
    if base["status"] not in ("call","incomplete") or FIX.intersection(tokens):
        return base
    props=tool["parameters"]["properties"]
    context=" ".join([tool["description"],*(p["description"] for p in props.values())]).lower()
    args=base["arguments"].copy()
    for key,prop in props.items():
        kind=prop["type"]
        if sum(p["type"]==kind for p in props.values())!=1:
            continue
        label=prop["description"].lower()
        prior=args.get(key)
        if kind=="string" and not ROOM.search(label):
            value=_cue(tokens,lang,label,context,prior)
        elif kind=="boolean":
            value=_switch(tokens,context,prior)
        elif kind=="integer" and prior is None and not _units(label):
            # In "the second power", second is an ordinal adjective.
            text=re.sub(r"\bthe second (?=[a-z])",""," ".join(tokens))
            nums=[v for i,op,v in candidates(tokens,lang) if op=="number"]
            value=nums[0] if len(nums)==1 and text!=" ".join(tokens) and not _units(text) else None
        else:
            continue
        if value is not None:
            args[key]=value
    return dict(base,status="call" if set(args)==set(props) else "incomplete",arguments=args)
