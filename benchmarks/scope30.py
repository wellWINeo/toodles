r"""Cues for a late withdrawal and the direction/scope of a requested change."""
import re
from functools import lru_cache


# Keep short corrections with replacement arguments ("no, make it ten").
WITHDRAW=re.compile(
    r"\b(?:no (?:hold off|leave|stay|keep|i still|i ve changed|i have changed|wait|stop|cancel|let it|forget|not now|i don t|i changed|i will|i ll|skip|let s not)|"
    r"(?:wait|stop|actually) (?:it s|that s|too early|too late|not yet|not now|leave|stay|i ll|i don t|we don t|i d rather|maybe|i have|i still|let s not)|"
    r"(?:hold off|leave (?:it|them|that) alone|not (?:yet|now)|don t do that|don t do it|on second thought|i take it back|keep it as it is)$|"
    r"нет (?:рано|еще рано|не сейчас|лучше не|оставляем|это лишнее|пусть|я сам|я сама|все таки не|забудь)|"
    r"(?:ладно|ой|хотя|стоп) (?:еще рано|пока не|не сейчас|передумал|не стоит|оставь|погоди|позже|отмени))\b")


def expression(value):
    return re.compile(r"\b(?:"+value+r")\b")


PAST=expression(r"ago|yesterday|last (?:week|year|month|night)|previous|in the past|yesterday s|назад|вчера|вчерашн\w*|прошл\w*")
FUTURE=expression(r"forecast\w*|upcoming|next|tomorrow|будущ\w*|предстоящ\w*|завтра|прогноз\w*|ближайш\w*")
ABS=expression(r"(?:set|adjust|change|move|make|bring)\b.{0,60}\bto \d+|до \d+")
DELTA=expression(r"add|subtract|increase|reduce|raise|decrease|lower|lengthen|shorten|extend|by \d+|relative|изменить на|прибав\w*|убав\w*|удлини\w*|укорот\w*|увелич\w*|уменьш\w*|сниз\w*|повы\w*|добав\w*")
TO=expression(r"(?:lengthen|shorten|extend|raise|lower|increase|decrease|reduce)\b.{0,60}\bto \d+|до \d+")
SET=expression(r"set|specify|choose|select|assign|configure|установить|задать|выставить|назначить|настроить")
CHECK=expression(r"(?:check|tell|find|see|show|verify|ask) (?:me )?(?:if|whether)|"
                 r"are (?:the|my)|is (?:the|my)|have i|what was|когда|проверь|что такое|кто|покажи|какие|ли")
ACTION=expression(r"enable|disable|open|close|start|turn|set|save|lock|unlock|change|move|create|"
                  r"включить|выключить|установить|сохранить|открыть|закрыть|запереть|запустить|создать|изменить|переместить")
READ=expression(r"what|which|read|return|calculate|identify|display|find|lookup|show|list|check|get|tell|"
                r"узнать|показать|назвать|прочитать|найти|сообщить|вывести|посчитать|получить|проверить")
CONVERT=expression(r"convert\w*|переве\w*|конверт\w*|пересчит\w*|преобраз\w*")
UNITS=(
    r"mile\w*|мил(?:я|ь|и|ей|ях|ю|ями)", r"kilomet\w*|км|километр\w*", r"met(?:er|re)s?|метр\w*",
    r"hour\w*|час\w*", r"minute\w*|минут\w*", r"seconds?|секунд\w*", r"feet|foot|фут\w*",
    r"pounds?|фунт\w*",r"kilograms?|кг|килограмм\w*",r"grams?|грамм\w*",r"lit(?:er|re)s?|литр\w*",
    r"fahrenheit|фаренгейт\w*", r"celsius|цельси\w*", r"inches|inch|дюйм\w*",
)
UNITS=tuple(map(expression,UNITS))


@lru_cache(maxsize=16384)
def direction(text):
    found=[(m.start(),j) for j,rx in enumerate(UNITS) if (m:=rx.search(text))]
    return [j for _,j in sorted(found)]


@lru_cache(maxsize=65536)
def penalty(text,desc):
    if PAST.search(text) and FUTURE.search(desc) and not PAST.search(desc):
        return 2.
    if CHECK.search(text) and ACTION.search(desc) and not READ.search(desc) and not ACTION.search(text):
        return 1.5
    if CONVERT.search(desc):
        a,b=direction(text),direction(desc)
        if len(a)==2 and len(b)==2 and a!=b:
            return 3.
    if DELTA.search(desc) and not SET.search(desc) and (ABS.search(text) or TO.search(text)):
        return 2.
    if DELTA.search(text) and not (TO.search(text) or ABS.search(text)) and SET.search(desc) and not DELTA.search(desc):
        return 1.25
    return 0.

