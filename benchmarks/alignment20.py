"""Independent lexical alignment and optional evidence from a competing description."""
from functools import lru_cache
import lzma,re
import numpy as np
from toodles.compact11 import DEFAULT,stem
from toodles.data import words
from benchmarks.polarity14 import _concept,_ACTIONS,_NUM,_CLOSE,_OPPOSITE,_MEASURES,_FACETS
from benchmarks.coverage18 import IGNORE
from benchmarks.guard14 import lexical

ROOT=DEFAULT.parent/"relation20"
LIGHT=set("""
today currently please right anyone app selected selection actual user given one other last active let just change
want need request say right would current name little setting set specific put use make set specified simply
some particular chosen value indicated input output wants allows display show possible this that
сейчас вот хочу хотелось нужно данный выбранный указанный текущий конкретный установить поставь задай настройте
определенный своего моей нужно пожалуйста можно параметр указать использовать сделай установи мне теперь
""".split())
GENERIC=set("set show check find turn go mark select enable disable start serve".split())
STOP=(IGNORE-LIGHT-{"on","off","like","first","last","up","down","out","in","all","before","after",
                       "above","under","over","от","после","до","раньше","позже","по","на"}) | {
          "could","would","please","thanks","now","one","given","name","amount","chosen","selected","specified",
          "пожалуйста","указанный","выбранный","данный","конкретный","свой","это","через","на","по","от","in"}
# Closed-class distinctions for absolute vs relative changes, direction and modality.
WANTED=re.compile(r"\b(?:how|where|when|who|whose|what|which|tell|find|see|check|show|look up|query|read|report|view|inspect|retrieve|get|whether|give me|is there|are there|сколько|где|когда|како\w*|как|ли|что|как\w*|кто|проверь|проверить|покаж\w*|показать|скажи|расскажи|сообщ\w*|узна\w*|найти|найди|выведи)\b")
CHANGED=re.compile(r"\b(?:set|make|change|move|increase|reduce|configure|select|start|stop|add|delete|update|remove|send|change|create|save|order|pay|delete|disable|enable|record|lower|raise|turn|включ\w*|выключ\w*|настро\w*|измен\w*|добав\w*|установ\w*|постав\w*|сохран\w*|удал\w*|созда\w*|запис\w*|запиш\w*|запуст\w*|останов\w*|увелич\w*|уменьш\w*)\b")
SWITCH=re.compile(r"\b(?:on|off|allow|enable\w*|disable\w*|prevent|stop|начать|переста\w*|прекрат\w*|разреш\w*|запрет\w*|включ\w*|выключ\w*|отключ\w*)\b")
LATE_CANCEL=re.compile(r"\b(?:ой нет|хотя нет|хотя стоп|нет (?:не|стой|спасибо|давай|уже|неважно|всё|все|пусть|ладно|отмен\w*)|погоди|стоп (?:не|отмена|передумал\w*)|подожди|отбой|передумал\w*|не (?:надо|нужно|стоит)|неважно|ничего не|отмена$|on second thought|no thanks|forget (?:that|this|it)|never ?mind|hold on|actually no|cancel that|wait (?:a moment|no|stop|don t|keep|i)|changed my mind|scratch that|don t bother|leave it)\b")


@lru_cache(maxsize=2)
def graph(lang):
    b=lzma.decompress((ROOT/f"{lang}.xz").read_bytes())
    n=int.from_bytes(b[:4],"little")
    vocab=b[4:4+n].decode().splitlines()
    out={}
    for i,j,w in np.frombuffer(b,dtype="<u2",offset=4+n).reshape(3,-1).T:
        a,c=stem(vocab[i],lang),stem(vocab[j],lang)
        if a!=c:
            out[a,c]=out[c,a]=max(out.get((a,c),0),int(w)/100.)
    return out


@lru_cache(maxsize=65536)
def term(w,lang):
    c=_concept(w)
    # A finite predicate and a descriptive noun are treated separately.
    verb=c in _ACTIONS or (lang=="ru" and w.endswith(("ить","ать","ять","йти","еть","ться","ите","ите","йте")))
    kind=1 if verb and c not in GENERIC else 2 if c in _FACETS|_MEASURES else 3 if verb or w in LIGHT else 0
    return (w,c,stem(w,lang),kind)


@lru_cache(maxsize=65536)
def tokens(q,lang):
    return tuple(term(w,lang) for w in words(q)
                 if len(w)>1 and w not in STOP and not _NUM.fullmatch(w) and not re.fullmatch(
                     "указанн.*|выбранн.*|определенн.*|текущ.*|конкретн.*|названн.*|нужн.*",w))[:32]


@lru_cache(maxsize=262144)
def affinity(a,b,lang):
    if a[0]==b[0] or a[1]==b[1] or a[2]==b[2]:
        return 1.
    if _OPPOSITE.get(a[1])==b[1]:
        return 0.
    soft=graph(lang).get((a[2],b[2]),0.)
    related=.77 if b[1] in _CLOSE.get(a[1],()) else 0.
    return max(lexical(a[0],b[0],lang),min(.96,soft*1.14),related)


def matches(a,b,lang):
    return tuple(max((affinity(w,v,lang) for v in b),default=0.) for w in a)


def tally(s,indices):
    values=[s[i] for i in indices]
    return (len(values),sum(v>=.72 for v in values),sum(v<.55 for v in values),
            sum(values)/max(1,len(values)),max(values,default=0.),min(values,default=0.))


def scan(a,b,lang,free):
    values=matches(a,b,lang)
    idx=range(len(a))
    core=[i for i in idx if a[i][3]!=3]
    unfilled=sorted((values[i],i) for i in core if a[i][3]==0)[:free]
    used={i for _,i in unfilled}
    res=[]
    for ids in (idx,[i for i in core if i not in used],[i for i in idx if a[i][3]==1],
                [i for i in idx if a[i][3]==2],[i for i in idx if a[i][3]==0 and i not in used]):
        res.extend(tally(values,ids))
    res.extend([values[0] if values else 0,values[-1] if values else 0,
                sum(1 for v in values if 0.6<=v<1),sum(v for v in values if v>=.65)])
    return res,values


@lru_cache(maxsize=65536)
def local(q,desc,fields,strings,nums,booleans,lang):
    a=tokens(q,lang)
    b=tokens(desc,lang)
    c=tokens(fields,lang)
    left,leftmap=scan(a,b+c,lang,strings)
    right,rightmap=scan(b,a,lang,0)
    full=desc+" "+fields
    verbs=[w for w in a if w[3]==1]
    specificity=[w for w in b if w[3]==1]
    ask=bool(WANTED.search(q))
    tell=bool(WANTED.search(desc))
    modify=bool(CHANGED.search(q))
    change=bool(CHANGED.search(desc))
    number=len([w for w in words(q) if _NUM.fullmatch(w)])
    feats=[ask,tell,modify,change,ask and change and not tell,modify and tell and not change,
           ask and tell,modify and change,bool(SWITCH.search(q)),bool(SWITCH.search(full)),booleans,
           int(bool(SWITCH.search(q)))-booleans,number-nums,number==nums,
           max(matches(verbs,specificity,lang),default=0.),bool(verbs and specificity),
           left[8]+right[8],left[14]+right[14],left[25]*right[25],left[13]*right[13],
           bool(left[13] and left[25]),min(left[7],right[7]),max(left[8],right[8]),
           sum(v>=.7 for v in matches(c,a,lang)),len(c),sum(v>=.7 for v in matches(a,b,lang))]
    return left+right+feats,leftmap,rightmap,matches(c,a,lang)


def descriptor(t):
    fields=list(t["parameters"]["properties"].values())
    return (t["description"].casefold()," ".join(sorted(f["description"].casefold() for f in fields)),
            *[sum(f["type"]==k for f in fields) for k in ("string","integer","boolean")])


@lru_cache(maxsize=65536)
def difference(d,e,lang):
    """Distinguishing words in the two schemas; never compare their identifiers."""
    a,b=tokens(d[0],lang),tokens(e[0],lang)
    c,f=tokens(d[1],lang),tokens(e[1],lang)
    x=matches(a,b,lang)
    y=matches(c,f,lang)
    distinct=tuple(i for i,v in enumerate(x) if v<.72)
    shared=tuple(i for i,v in enumerate(x) if v>=.72)
    specific=tuple(i for i,v in enumerate(y) if v<.72)
    return distinct,shared,specific


def evidence(a,b,lang):
    d,l=a
    e,m=b
    i,j,k=difference(d,e,lang)
    r,s,t=difference(e,d,lang)
    # Look for words that resolve a real ambiguity. No catalog IDs or ordering.
    shared=max((l[2][v] for v in j),default=0.)
    first=max((l[2][v] for v in i),default=0.)
    other=max((m[2][v] for v in r),default=0.)
    own_arg=max((l[3][v] for v in k),default=0.)
    rival_arg=max((m[3][v] for v in t),default=0.)
    gain=max((x-y for x,y in zip(l[1],m[1])),default=0.)
    loss=max((y-x for x,y in zip(l[1],m[1])),default=0.)
    margin=sum(x-y for x,y in zip(l[1],m[1]))
    overlap=sum(min(x,y) for x,y in zip(l[1],m[1]))
    mass=sum(l[2][v]>=.72 for v in j)
    same=d[2:]==e[2:]
    return (shared,first,other,first-other,own_arg,rival_arg,own_arg-rival_arg,gain,loss,gain-loss,
            margin,overlap,mass,same,shared*first,shared*other,overlap*(first-other),mass*(gain-loss),
            same*mass*first,same*mass*other,shared*gain,shared*loss)


def align(text,tools,lang,*,training=False):
    ds=[descriptor(t) for t in tools]
    rows=[(d,local(text,*d,lang)) for d in ds]
    x=np.array([v[0] for _,v in rows],np.float32)
    n=len(rows)
    aux=np.zeros((n,22),np.float32)
    other=np.zeros_like(aux)
    if n>=2:
        for i,a in enumerate(rows):
            pool=[evidence(a,b,lang) for j,b in enumerate(rows) if j!=i]
            pool.sort(key=lambda t:(t[12]+t[11]+t[0],t),reverse=True)
            aux[i]=pool[0]
            if training and len(pool)>1:
                other[i]=pool[1]
    return x,aux,other

