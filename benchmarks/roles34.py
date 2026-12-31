"""Measure how closely the head noun of a command or value matches its schema."""
from functools import lru_cache
import re
from benchmarks.alignment20 import affinity,term,descriptor,STOP
from benchmarks.actions32 import pair
from toodles.data import words


FILL=set("""a an my me it of for in the your our from by off on is this that to which what do let i just please want
could you can would now selected open current particular specified chosen named given per each every number
amount quantity total name position at index during via into using with as how many there any are and
число количество название имя номер номера по из на за в к от для у моем на с и текущем текущий
одном текущей текущего этой одну выбранный выбранной выбранного указанной указанного выбранных
определенной определенного заданной заданного каждый каждую каждом каждой всем все мне нужно надо можно
пожалуйста ты бы хочу сейчас этой вот пусть чтобы этот сколько когда как это давай""".split())
REQUEST=re.compile(r"^(?:set|move|make|please|show|tell|find|give|bring|put|use|get|search|check|look|"
                   r"choose|change|select|enable|disable|turn|adjust|pick|устано\w+|постав\w*|выстав\w*|"
                   r"покаж\w*|показа\w*|сдела\w*|скажи|най\w+|узна\w+|вывед\w*|зада\w*|измен\w*|"
                   r"выб\w*|включ\w*|выключ\w*|отключ\w*|назов\w*|настро\w*|укаж\w*)$")
COUNTER=re.compile(r"\b(?:per|every|each|apiece|in (?:one|a|an)|groups? of|в (?:одно\w+|кажд\w+)|по|на кажд\w+)\b")
CONSTRAINED=re.compile(r"\b(?:only|except|unless|instead|while|without|as soon as|when|if|during|before|after|"
                       r"только|кроме|исключая|вместо|если|без|когда|пока|после|перед|через)\b")


@lru_cache(maxsize=32768)
def structure(text,lang):
    tokens=words(text)
    keep=[(i,term(w,lang)) for i,w in enumerate(tokens) if w not in FILL and len(w)>1 and not w.isdigit()]
    main=tuple(t for i,t in keep if not REQUEST.match(t[0]) and t[0] not in STOP)[:24]
    nums=[i for i,w in enumerate(tokens) if w.isdigit()]
    def nearest(i,after):
        seq=keep if after else reversed(keep)
        return next((t for j,t in seq if (j>i if after else j<i) and not REQUEST.match(t[0])),None)
    links=tuple((nearest(i,False),nearest(i,True)) for i in nums[:3])
    return main,links,bool(COUNTER.search(text)),bool(CONSTRAINED.search(text))


def sim(a,b,lang):
    return affinity(a,b,lang) if a and b else 0.


def match(a,b,lang):
    return max((sim(a,t,lang) for t in b),default=0.)


def coverage(a,b,free,lang):
    val=[match(t,b,lang) for t in a]
    after=sorted(val)[free:]
    first=val[:1] or [0.]
    last=val[-1:] or [0.]
    return (len(val),*first,*last,min(after,default=0.),sum(after)/max(1,len(after)),
            sum(v>.8 for v in val),sum(v<.7 for v in val)-free,
            sum(v<.6 for v in after),sum(v>=.8 for v in val)/max(1,len(a)),
            bool(after) and min(after)>.75,bool(after) and min(after)>.50,
            *[(val+[0.]*4)[i] for i in (1,2,3)])


@lru_cache(maxsize=98304)
def relations(text,desc,fields,strings,nums,switches,integer,lang):
    a,anchors,each,scope=structure(text,lang)
    b,_,per,restrict=structure(desc,lang)
    c,_,unit,_=structure(fields,lang)
    f=structure(integer,lang)[0] if integer else ()
    f0=f[0] if f else None
    left,right=anchors[0] if anchors else (None,None)
    L,R=sim(left,f0,lang),sim(right,f0,lang)
    al,ar=match(left,f,lang),match(right,f,lang)
    x=coverage(a,b+c,strings,lang)
    y=coverage(b,a,0,lang)
    z=coverage(c,a,0,lang)
    aa=coverage(a,b,strings,lang)
    # A phrase containing an extra condition often describes a related action.
    return (len(anchors),len(anchors)==nums,each,per,unit,each!=unit,each and not (per or unit),
            scope,restrict,scope and not restrict,L,R,al,ar,max(L,R),R-L,ar-R,al-L,
            ar>.7 and R<.6,al>.7 and L<.6,match(f0,a,lang),match(f0,b,lang),
            match(right,b,lang),match(left,b,lang),len(f),*x,*y,*z,*aa,
            min(x[3],y[3]),min(x[4],y[4]),max(x[6],y[6]),x[9] and y[9],
            x[9] and y[5]>=1,x[9] and y[5]>=2,aa[9] and y[9],
            x[9] and len(a)>strings+1,y[9] and len(b)>1,
            sim(a[0] if a else None,b[0] if b else None,lang),
            sim(a[-1] if a else None,b[-1] if b else None,lang))


def features(text,tool,lang):
    d=descriptor(tool)
    fields=tool["parameters"]["properties"].values()
    numeric=" ".join(sorted(f["description"].casefold() for f in fields if f["type"]=="integer"))
    return (*pair(text,*d,lang),*relations(text,*d,numeric,lang))


def proximity(tools,lang):
    from benchmarks.difference24 import schema_pair
    ds=[descriptor(t) for t in tools]
    return [max((schema_pair(a,b,lang)[4] for j,b in enumerate(ds) if i!=j),default=0.)
            for i,a in enumerate(ds)]
