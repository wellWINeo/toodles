"""Short bilingual semantic contrasts. Each line is a family, not a feature ID."""
from functools import lru_cache
import re
import numpy as np
from benchmarks.polarity14 import _parse


# The scorer sees only counts of supported and conflicting qualifiers.
# Slash separates mutually exclusive attributes. The alternative terms are
# stem patterns so the same comparisons work on RU and EN descriptions.
FAMILIES = r"""
open\w*|unlock\w*|откр\w*|разблок\w*/clos\w*|shut|lock\w*|закр\w*|запри\w*|заблок\w*
open\w*|early|earliest|начал\w*|открыт\w*|со сколь\w*/clos\w*|late|latest|конца|закрыт\w*|до сколь\w*|до котор\w* часа
up|raise\w*|lift\w*|подним\w*|поднять|вверх/down|lower\w*|опуст\w*|вниз
higher|increase\w*|больше|повы\w*|увелич\w*/lower\w*|decrease\w*|reduce\w*|меньше|сниз\w*|уменьш\w*
paus\w*|suspend\w*|take a break|пауз\w*|приостанов\w*/resum\w*|continu\w*|unpause|возобнов\w*|продолж\w*
work\w*|labor|работ\w*|рабоч\w*/break\w*|resting|перерыв\w*|отдых\w*
start\w*|begin\w*|first|начал\w*|вначале|перв\w*/end\w*|finish\w*|last|конец|конц\w*|последн\w*
fade in|fading in|fade up|нарастан\w*|появлен\w*/fade out|fading out|fade down|затух\w*|исчезнов\w*
synonym\w*|similar|same meaning|синоним\w*|похож\w*|близк\w*/antonym\w*|opposite\w*|антоним\w*|противоположн\w*|обратн\w* смысл\w*
cube\w*|кубик\w*/crush\w*|дробл\w*|колот\w*|крошк\w*
head\w*|upper|backrest|under (?:my|the) back|изголов\w*|голов\w*|спин\w*|верхн\w*/foot\w*|feet|leg\w*|lower section|ног\w*|изнож\w*|нижн\w*
pillow\w*|подуш\w*/towel\w*|полотен\w*/sheet\w*|простын\w*/blanket\w*|одеял\w*/robe\w*|халат\w*
bath\w*|tub\w*|ванн\w*/sink\w*|раковин\w*/shower\w*|душ\w*
sender\w*|from \w+|отправител\w*|письм\w* от \w+/subject\w*|заголов\w*|тем[аеыуой]+
album\w*|альбом\w*/playlist\w*|плейлист\w*/queue\w*|очеред\w*
automa\w*|auto|авто\w*|сам[аои]?/manual\w*|вручную
daily|per day|a day|сут\w*|в день|дневн\w*/weekly|per week|недел\w*/month\w*|месяц\w*/year\w*|год\w*
day\w*|дневн\w*|днем/night\w*|ноч\w*
morn\w*|утр\w*/evening\w*|вечер\w*/afternoon\w*|после обеда
buy\w*|purchas\w*|купи\w*|покуп\w*/sell\w*|sold|прода\w*
income|earn\w*|received?|revenue|доход\w*|заработ\w*|получ\w*/expense\w*|paid|pay\w*|spent|spend\w*|расход\w*|потрат\w*|заплат\w*
offline|офлайн|автоном\w*/online|онлайн
local|локальн\w*/remote|облачн\w*|удаленн\w*
download\w*|скач\w*/upload\w*|выгруз\w*
import\w*|импорт\w*/export\w*|экспорт\w*
copy\w*|duplicat\w*|копи\w*|скопир\w*|дубли\w*/move\w*|перемен\w*|перемест\w*|передвин\w*|перенес\w*
add\w*|append\w*|insert\w*|attach\w*|award\w*|grant\w*|plus|добав\w*|встав\w*|прикреп\w*|прибав\w*|начисл\w*/remov\w*|delet\w*|subtract\w*|detach\w*|take off|deduct\w*|exclude\w*|minus|убер\w*|убрат\w*|удал\w*|выч\w*|сними\w*|откреп\w*|исключ\w*
connect\w*|reconnect\w*|join\w*|подключ\w*|подсоедин\w*/disconnect\w*|unpair\w*|отключ\w*|отсоедин\w*
mute\w*|silence|заглуш\w*|беззвуч\w*/unmute\w*|со звуком
pin\w*|закреп\w*/unpin\w*|откреп\w*
undo|revert\w*|отмен\w*|откат\w*/redo|reapply|повтор\w*|заново
save\w*|store|remember|сохран\w*|запомн\w*/load\w*|recall|appl[yi]\w*|загруз\w*|примен\w*
hide|hidden|conceal\w*|спряч\w*|скры\w*|скро\w*/visible|show|unhide|покаж\w*|отобраз\w*|видим\w*
print\w*|печат\w*|напечат\w*|распечат\w*/jump\w*|go to|navigate\w*|перей\w*|переход\w*|перелист\w*
eject\w*|open\w*|извле\w*|выдвин\w*/insert\w*|close\w*|встав\w*|задвин\w*
"""

REQUIRED = r"""
print\w*|напечат\w*|распечат\w*|печат\w*
duplicat\w*|cop(?:y|ies|ied)|clone\w*|копи\w*|скопир\w*|дубли\w*|продубли\w*
remind\w*|напомин\w*|напомн\w*
connect\w*|disconnect\w*|подключ\w*|отключ\w*
subject\w*|заголов\w*|тем[аеыуой]+
narrat\w*|read by|читает|озвуч\w*|чтец\w*
halfway|partially|half open|наполовину|частично
whenever|every time|automatically|каждый раз|автоматически
sundays?|saturdays?|mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|выходн\w*|понедельник\w*|воскресен\w*|суббот\w*
usage|consumption|статистик\w*|расход\w* трафика
preview|предпросмотр\w*
permanent\w*|forever|навсегда|безвозвратно
except|excluding|кроме|исключая
lock\w*|unlock\w*|запри\w*|заблок\w*|разблок\w*
reboot\w*|restart\w*|перезапус\w*|перезагр\w*
schedule\w*|запланир\w*|расписани\w*
rate|speed|скорост\w*
unread|непрочитан\w*
seconds?|секунд\w*
"""

def compile_pattern(line):
    return re.compile(r"\b(?:"+line+r")\b")


AXES=tuple(tuple(map(compile_pattern,line.split("/"))) for line in FAMILIES.splitlines() if line)
QUAL=tuple(compile_pattern(line) for line in REQUIRED.splitlines() if line)
ABORT=compile_pattern(r"нет (?:уже|мы|сам\w*|спасибо|ладно|все|всё)|no (?:leave|keep|we|i|thanks)|on second thought|cancel (?:that|everything)|changed my mind|передумал\w*|отбой")
INVERT=compile_pattern(r"against|opposite|on the contrary|вместо|наоборот")
STRONG={"undo","redo","print","pin","unpin","copy","pause","resume","remove","hide","mute","find","save","load","move","connect","disconnect"}


@lru_cache(maxsize=16384)
def signature(text):
    return (tuple(frozenset(i for i,p in enumerate(axis) if p.search(text)) for axis in AXES),
            frozenset(i for i,p in enumerate(QUAL) if p.search(text)),_parse(text))


@lru_cache(maxsize=32768)
def features(text,desc):
    a,qa,q=signature(text)
    b,da,d=signature(desc)
    conflict=sum(bool(s and t and not s&t) for s,t in zip(a,b))
    agree=sum(bool(s&t) for s,t in zip(a,b))
    strong=sum(bool(s&t and len(t)==1) for s,t in zip(a,b))
    absent=sum(bool(t and not s) for s,t in zip(a,b))
    head=d.actions[0] if d.actions else ""
    other=q.actions[0] if q.actions else ""
    unsupported=len(qa-da)
    required=len(da-qa)
    flip=bool(INVERT.search(text))
    stop=bool(ABORT.search(text))
    ungrounded=head in STRONG and head not in q.actions
    substitute=other in STRONG and other not in d.actions
    bad=(1.9*min(1,conflict)+1.4*min(1,unsupported)+.95*min(1,required)+
         .68*ungrounded+.53*substitute+3.0*stop)
    return (bad,conflict,agree,strong,absent,unsupported,required,flip,stop,ungrounded,substitute,
            len(qa&da),head==other and bool(head),len(q.objects),len(d.objects))


def semantic(text,tools):
    def describe(t):
        fields=t["parameters"]["properties"].values()
        return (t["description"]+" "+" ".join(sorted(f["description"] for f in fields))).casefold()
    return np.array([features(text,describe(t)) for t in tools],np.float32)

