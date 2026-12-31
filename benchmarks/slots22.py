"""Conservative phrase cues after the compressed decoder and Compact 20 pointer."""
import re

from benchmarks.guard14 import lexical
from benchmarks.polarity14 import _concept, _ACTIONS
from benchmarks.slots20 import _IGNORE, _NAME, _LOC, resolve as previous
from toodles.data import words
from toodles.ground import FIX, ROOM
from toodles.values3 import candidates

_SKIP = _IGNORE | set("""
happen happens left over next particular available question permission permissions right rights
welcome again suggested most normal instead really among in per much number amount across roughly
того каких какой какого какую мною мной вообще раз здесь где выбрал именно среди пора будут
количество количестве много отдельное следующий следующего штуки штук раз несколько немного снова ли нас них
""".split())
_PERMISSION = re.compile(r"\b(?:allow|access|permission|grant|deny|permitted|прав[оа]|разреш|доступ|запрет)")
_ROLE = re.compile(r"\b(?:regular (?:members?|users?)|ordinary (?:members?|users?)|обычн\w* (?:участник|пользовател))")
_RESTRICTED = re.compile(r"\b(?:only (?:let |allow )?(?:the )?(?:admins?|administrators?|owners?|managers?|moderators?)|"
                         r"(?:admins?|administrators?|owners?|managers?|moderators?) only|только (?:админ|владел|модератор))")
_REVOKE = re.compile(r"\b(?:revoke|forbid|deny|withdraw|prevent|disallow|take away|отзови|отмени|отними|лиши|запрети)\b")
_GRANT = re.compile(r"\b(?:grant|permit|give|allow|let|дай|разреши|предоставь|позволь)\b")
_QTY = re.compile(r"\b(?:number|quantity|count|copies|amount|сколько|количеств|число|экземпляр|копи[йя])")
_COPIES = re.compile(r"^(?:copy|copies|prints?|printouts?|sets?|pieces?|pairs?|items?|members?|users?|owners?|"
                     r"pages?|versions?|records?|outputs?|samples?|shares?)$")
_AUX = set("is are has was were does do did would will can should could may might".split())
_PREP = set("on in at from as of using to by without with for during inside into under about if over after".split())
_RU_VERB = re.compile(r"(?:[еиюя]т|ат|ут|ются|ится|ется|ешь|али|ила|ил|ай|уй|ите|ать|ить|еть|ять|[ие]м)$")
_QUESTION = re.compile(r"^(?:как\w*|где|во|когда|сколько|что|назови|покажи|каков\w*|чей|чья|зачем|кто)$")
_SOURCE = re.compile(r"\b(?:source|origin|departure|starting|sender|from|исходн|отправл|откуда|начал|отправител)")
_TARGET = re.compile(r"\b(?:target|destination|arrival|recipient|ending|to\b|целев|назначен|прибыт|куда|конечн|получател)")


def _permission(tokens, context, label, prior):
    if not _PERMISSION.search(context) or set(tokens) & {"не","not","never"}:
        return prior
    text=" ".join(tokens)
    if _ROLE.search(label) and _RESTRICTED.search(text):
        return False
    if _REVOKE.search(text):
        return False
    if _GRANT.search(text) and not set(tokens)&{"stop","off","block","disable","remove","отключи","убери","запрети"}:
        return True
    return prior


def _directed(tokens, lang, props, keys):
    """Two single-word fields need unambiguous source and destination roles."""
    labels={k:props[k]["description"].lower() for k in keys}
    source=[k for k in keys if _SOURCE.search(labels[k])]
    target=[k for k in keys if _TARGET.search(labels[k])]
    if len(source)!=1 or len(target)!=1 or source==target:
        return {}
    copies={i:w for i,op,w in candidates(tokens,lang) if op=="copy" and w not in _SKIP}
    starts=[i for i in range(len(tokens)-3) if tokens[i] in {"from","из","от","с"}
            and tokens[i+2] in {"to","into","в","к","до","на"}]
    if len(starts)!=1:
        return {}
    i=starts[0]
    if i+1 not in copies or i+3 not in copies or copies[i+1]==copies[i+3]:
        return {}
    if i+4<len(tokens) and tokens[i+4] not in {"now","please","today","tomorrow","сегодня","завтра","сейчас","пожалуйста"}:
        return {}
    return {source[0]:copies[i+1],target[0]:copies[i+3]}


def _phrase(tokens, lang, props, context, label, prior):
    schema=[w for w in words(context) if w not in _SKIP]
    cues=[]
    named=bool(_NAME.search(label))
    quantity=any(p["type"]=="integer" and _QTY.search(p["description"].lower()) for p in props.values())
    permission=bool(_PERMISSION.search(context))
    numbers={i for i,op,w in candidates(tokens,lang) if op=="number"}
    weak=not prior or prior in _SKIP or _concept(prior) in _ACTIONS or prior in schema
    if prior and prior in tokens and not weak:
        j=tokens.index(prior)
        if j and max((lexical(tokens[j-1],a,lang) for a in words(label)),default=0.)>.77 and tokens[j-1] not in _SKIP:
            return prior
    def token(j):
        return tokens[j] if 0<=j<len(tokens) else ""
    for i,op,w in candidates(tokens,lang):
        if op!="copy" or w in _SKIP or len(w)<2 or w in schema:
            continue
        if max((lexical(w,d,lang) for d in schema),default=0.)>.77:
            continue
        prev,left,right,following=token(i-2),token(i-1),token(i+1),token(i+2)
        score=0
        if lang=="en":
            if permission and left in {"let","grant","give","allow","permit","prevent","block"} and (
                right in {"permission","permissions","access","rights","use","from","to","see"} or following in {"permission","access"}):
                score=12
            elif permission and right in {"members","users"} and left in {"all","regular","the"}:
                score=10
            elif left=="of" and _COPIES.match(prev):
                score=11
            elif left in {"a","an"} and right not in {"for","to"} and (prev in _AUX or prev in {"hear","where","what","find","of","about"}):
                score=9
            elif left in {"is","does","do","did"} and not w.endswith(("ed","ing")) and (right in _PREP or right in {"today","now","live","usually","available"}):
                score=9
            elif left=="the" and prev in _AUX and right in _PREP:
                score=9
            elif left in {"if","when","where","whether"} and (right in _AUX or named and right.endswith("s")):
                score=9
            elif not i and _concept(w) not in _ACTIONS and right in {"what","how","when","let","give","tell","show","find","which"}:
                score=9
            elif _LOC.search(label) and (left=="over" and not right or not i and right in schema):
                score=9
            elif named and left in {"borrow","reserve","request","order"} and right in _PREP:
                score=8
            elif named and left=="the" and prev in {"request","reserve","order"} and right in _PREP:
                score=8
            elif named and quantity:
                if i==1 and right in {"in","without","using","to"} and _concept(left) in _ACTIONS:
                    score=8
                elif left=="from" and not right and i>=2:
                    score=8
                elif left.endswith("ing") and right in {"take","use","for","with"}:
                    score=8
        else:
            if permission and left.startswith(("программ","приложени","пользовател","аккаунт")):
                score=11
            elif permission and left in {"открой","дай","предоставь","разреши"} and right.startswith(("доступ","прав","разрешен")):
                score=11
            elif _concept(w) in _ACTIONS or w.endswith(("ать","ить","ять","еть","ться","ьтесь","ьте","ли","лася","ай","уй")):
                continue
            elif not i and (_QUESTION.match(right) or right=="есть") and not w.endswith(("и","ь")):
                score=10
            elif left=="ли" and (right in {"в","для","на"} or not right):
                score=9
            elif named and right=="в" and not permission and (
                    not prior or i and (left.endswith(("ют","ет","ит")) or left in {"сейчас","мне"}) and (weak or following in schema)):
                score=8
            elif named and right=="в" and i and prior==following and following.endswith(("ой","ей","ых","их")):
                score=9
            elif named and quantity and weak and (
                    i+1 in numbers and following in {"штуки","штук","раза"} or right in {"без","хочу"} or
                    not i and _RU_VERB.search(right) or i==1 and right=="в" and _concept(left) in _ACTIONS):
                score=8
            elif named and quantity and right=="хочу":
                score=9
            elif named and not right and _RU_VERB.search(left) and weak:
                score=7
            elif not named and not right and (_RU_VERB.search(left) or prior in _SKIP or prior==left):
                score=7
        if score:
            cues.append((score,w))
    cues.sort(reverse=True)
    if not cues or len(cues)>1 and cues[0][0]==cues[1][0]:
        return prior
    return cues[0][1]


def resolve(tokens,lang,tool,raw):
    base=previous(tokens,lang,tool,raw)
    if base["status"] not in ("call","incomplete") or FIX.intersection(tokens):
        return base
    props=tool["parameters"]["properties"]
    context=" ".join([tool["description"],*(p["description"] for p in props.values())]).lower()
    args=base["arguments"].copy()
    strings=[k for k,p in props.items() if p["type"]=="string"]
    switches=[k for k,p in props.items() if p["type"]=="boolean"]
    if len(strings)==1:
        key=strings[0]
        label=props[key]["description"].lower()
        if not ROOM.search(label):
            value=_phrase(tokens,lang,props,context,label,args.get(key))
            if value is not None:
                args[key]=value
    elif len(strings)==2 and not any(ROOM.search(props[k]["description"].lower()) for k in strings):
        args.update(_directed(tokens,lang,props,strings))
    if len(switches)==1:
        key=switches[0]
        value=_permission(tokens,context,props[key]["description"].lower(),args.get(key))
        if value is not None:
            args[key]=value
    return dict(base,status="call" if set(args)==set(props) else "incomplete",arguments=args)
