"""Detect scope mismatches even when the query copies most of a description."""
from functools import lru_cache
import re
import numpy as np


def pattern(options):
    return re.compile(r"\b(?:"+options+r")\b")


CANCEL=pattern(r"changed my mind|on second thought|actually (?:keep|leave|stop|forget|don|i can)|"
               r"wait (?:skip|forget|just|leave)|нет (?:я|давай|сохрани)|погоди|стоп (?:оставь|не)")
# A qualifier in a command requires support somewhere in the provided schema.
MODS=tuple(pattern(s) for s in (
    r"weeks?|weekly|недел\w*|еженедел\w*",
    r"year\w*|month\w*|месяц\w*|год\w*|ежемесяч\w*",
    r"hourly|ежечас\w*",
    r"via|on the way|по пути|с остановкой",
    r"from (?:the|my) \w+ to|из \w+ в",
    r"in (?:\w+ ){1,2}(?:seconds?|minutes?|hours?)|через \w+ (?:секунд|минут|час)\w*",
    r"ounces?|унци\w*|фунт\w*",
    r"calibrat\w*|\w*калибров\w*|откалибр\w*",
    r"grid\w*|сетк\w*",
    r"mirror\w*|зеркаль\w*",
    r"wide angle|lens|широк\w* угол|объектив\w*",
    r"microwaves?|микроволнов\w*",
    r"bike|bicycle|cycling|biking|велосипед\w*|вело\w*",
    r"parking|парков\w*",
    r"video\w*|видео\w*",
    r"highlights|summary|сводк\w*|обзор\w*",
    r"split|divide|раздел\w*",
    r"instead of|alternative|вместо",
    r"schedule\w*|запланир\w*|расписани\w*",
    r"overnight|nightly|tonight|на ночь|ночью",
    r"download\w*|скач\w*",
    r"maximum|minimum|at least|не менее|не больше|максимум|минимум",
    r"double|triple|twice|дважды|дво[йе]\w*|тройн\w*",
    r"history|истори\w*",
))
AXES=tuple(tuple(pattern(s) for s in group) for group in (
    (r"front|selfie\w*|передн\w*|фронтал\w*|селфи",r"rear|back|задн\w*|обратной стороне"),
    (r"author\w*|written|писател\w*|автор\w*|написа\w*",r"narrat\w*|read by|чтец\w*|озвуч\w*|читает"),
    (r"daily|(?:per|a) day|дневн\w*|сут\w*|в день",r"right now|immediately|сейчас|немедленно"),
    (r"driving|car|drive|автомобил\w*|на машине",r"walk\w*|on foot|пеш\w*"),
    (r"first|opening|kickoff|start\w*|перв\w*|начал\w*|старт\w*",r"final\w*|last|итог\w*|конечн\w*|последн\w*"),
    (r"seconds?|minutes?|hours?|секунд\w*|минут\w*|час\w*",r"grams?|kg|грамм\w*|килограмм\w*",
     r"steps?|шаг\w*",r"percent\w*|процент\w*",r"degrees?|celsius|градус\w*|цельси\w*"),
))
SAVE=pattern(r"save|remember|store|memorize|сохрани\w*|запомни\w*")
CHANGE=pattern(r"add|subtract|increase|reduce|decrease|raise|lower|прибав\w*|добав\w*|выч\w*|увелич\w*|уменьш\w*")
ABS=pattern(r"set|установ\w*|задать|выстав\w*|изменить")
ASK=pattern(r"how (?:heavy|fast|far|hot|cold|high)|каков\w*|сколько")
INFO=pattern(r"read|report|tell|show|find|search|check|озвуч\w*|показ\w*|прочита\w*|найти|сообщ\w*")


@lru_cache(maxsize=16384)
def signature(text):
    return (frozenset(i for i,p in enumerate(MODS) if p.search(text)),
            tuple(frozenset(i for i,p in enumerate(group) if p.search(text)) for group in AXES))


@lru_cache(maxsize=32768)
def unmatched(text,desc):
    mods,facets=signature(text)
    allowed,other=signature(desc)
    conflict=any(a and b and not a&b for a,b in zip(facets,other))
    save=SAVE.search(text) and not SAVE.search(desc)
    rel=CHANGE.search(text) and ABS.search(desc) and not CHANGE.search(desc)
    ask=ASK.search(text) and not INFO.search(desc)
    return 2.*conflict+1.75*min(2,len(mods-allowed))+1.6*bool(save)+1.2*bool(rel)+2.*bool(ask)


def costs(q,tools):
    def describe(t):
        fields=t["parameters"]["properties"].values()
        return (t["description"]+" "+" ".join(sorted(f["description"] for f in fields))).lower()
    return np.array([unmatched(q,describe(t)) for t in tools],float)

