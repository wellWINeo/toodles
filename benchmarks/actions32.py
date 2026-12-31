"""Predicate, focus and direction evidence independent of the menu and tool IDs."""
from functools import lru_cache
import re
from benchmarks.alignment20 import affinity,term,descriptor,STOP
from toodles.data import words


def patterns(rows):
    return [re.compile(r"\b(?:"+r+r")\b") for r in rows.splitlines() if r]


# Operation and answer type. Allow multiple readings for "show", "get", "open", etc.
OPS=patterns(r"""
show|display|see|look|view|list|bring up|pull up|find|give|fetch|get|retrieve|read|print|покаж\w*|показать|увидеть|вывед\w*|вывест\w*|най\w*|отыщ\w*|ищ\w*|посмотр\w*|отобраз\w*|прочит\w*|дай|список
what|who|whose|how|where|why|which|when|tell|find|find out|check|ask|report|give|get|return|is|are|does|do i|know|lookup|calculate|что|как\w*|кто|где|когда|сколько|зачем|почему|ли|скажи|расска\w*|узна\w*|уточн\w*|прове\w*|сообщ\w*|най\w*|вычис\w*|посчит\w*|назов\w*|назва\w*
set|change|update|make|put|assign|configure|select|pick|choose|switch|edit|adjust|move|turn|use|become|bring|сдела\w*|установ\w*|настро\w*|зад\w*|выстав\w*|постав\w*|выб\w*|измен\w*|помен\w*|переключ\w*|назнач\w*|пусть
enable|turn on|switch on|activate|show|allow|permit|add|give|grant|visible|включ\w*|разреш\w*|активир\w*|покаж\w*|показать|видн\w*|отображ\w*|добав\w*|предостав\w*
disable|turn off|switch off|deactivate|stop|hide|remove|block|deny|revoke|prevent|off|hidden|выключ\w*|отключ\w*|запрет\w*|запрещ\w*|скр\w*|спря\w*|уб\w*|переста\w*|деактивир\w*
start|begin|run|launch|open|play|resume|continue|нач\w*|запус\w*|откр\w*|возобнов\w*|продолж\w*|воспроиз\w*
close|end|stop|finish|cancel|pause|suspend|закр\w*|заверш\w*|останов\w*|закон\w*|отмен\w*|прекра\w*|приостанов\w*
write|create|add|save|record|draw|build|generate|send|make|upload|copy|напи\w*|созда\w*|добав\w*|запи\w*|сохран\w*|постро\w*|нарис\w*|отправ\w*|скопир\w*
delete|erase|clear|remove|drop|cancel|forget|удал\w*|стер\w*|сотр\w*|очист\w*|убр\w*|убер\w*|отмен\w*
increase|raise|decrease|lower|add|reduce|by \d+|more|less|higher|smaller|bigger|увелич\w*|уменьш\w*|прибав\w*|убав\w*|повы\w*|пони\w*|больше|меньше|выше|ниже
identify|recognize|classify|detect|determine|tell (?:me )?(?:what|which)|find out|определ\w*|распозна\w*|выясн\w*
""")
FOCUS=patterns(r"""
how many|count|number of|quantity|сколько|число|количеств\w*
time|how long|when|date|duration|day|hour\w*|minute\w*|second\w*|когда|дата|даты|врем\w*|длит\w*|час\w*|минут\w*|секунд\w*|день|дней
where|how far|distance|place|location|где|куда|откуда|расстояни\w*|далеко|мест\w*
how to|why|meaning|explain|definition|reason|how do i|почему|зачем|объясн\w*|значит|определение|как мне
whether|if|is there|are there|does|can i|have i|did|есть|ли
all|whole|entire|completely|fully|every|все|весь|всю|целиком|полностью|кажд\w*
some|little|partially|half|part|bit|partly|few|short|част\w*|слегка|немного|чуть|наполовину|половин\w*|несколько
from|based on|using|by|according|по|из|на основе|с помощью
to|into|until|до|в|к
only|just|except|instead|только|кроме|вместо
""")
IGNORE=set("""the it me I i please you my this that an these those now current currently selected given specified
named particular amount number your can could would will want like need do just for is are of to how what
я мне мой мою моем пожалуйста давай ты сейчас на в из от для этот эту этой это надо хочу нужно можно
текущую текущего текущей текущий выбранной выбранного указанного указанной указанном заданного""".split()) | STOP


@lru_cache(maxsize=32768)
def parsed(text,lang):
    ws=tuple(words(text))
    text=" ".join(ws)
    core=tuple(term(w,lang) for w in ws if w not in IGNORE and not w.isdigit() and len(w)>1)[:24]
    return (core,tuple(bool(p.search(text)) for p in OPS),tuple(bool(p.search(text)) for p in FOCUS))


def agreement(a,b):
    same=sum(x and y for x,y in zip(a,b))
    return (same,sum(a)-same,sum(b)-same,not same and any(a) and any(b),
            *(x and not y for x,y in zip(a,b)),*(x and y for x,y in zip(a,b)))


def scan(a,b,lang,free):
    align=[max((affinity(w,v,lang) for v in b),default=0.) for w in a]
    v=sorted(align)[free:]
    first=align[0] if a else 0.
    strong=[i for i,z in enumerate(align) if z>=.72]
    return (len(a),first,sum(x>=.72 for x in align),len(v),min(v,default=0.),
            sum(v)/max(1,len(v)),sum(x<.55 for x in v),sum(x<.72 for x in v),
            sum(x<.55 for x in align[:2]),sum(x<.55 for x in align[2:]),
            strong[0] if strong else len(a),len(a)-1-strong[-1] if strong else len(a),
            first<.45 and bool(strong),max(align[1:],default=0.)-first)


@lru_cache(maxsize=98304)
def pair(text,desc,fields,strings,nums,switches,lang):
    a,q,u=parsed(text,lang)
    b,d,v=parsed(desc,lang)
    c,_,_=parsed(fields,lang)
    first=affinity(a[0],b[0],lang) if a and b else 0.
    ask=q[1] and not q[0]
    show=d[0] and not d[1]
    modify=q[2] or q[7] or q[8] or q[9]
    toggle=q[3] or q[4]
    ask_value=any(u[:5]) or ask
    leading=first>=.7
    return (strings,nums,switches,first,ask,show,ask and show,ask_value and show,
            ask_value and (d[2] or d[5] or d[6]),ask_value and bool(switches),
            modify and show,modify and d[1] and not d[2],toggle,bool(switches) and not toggle,
            q[10] and show,any(u[:5]) and not any(v[:5]),u[6] and v[5],u[5] and v[6],
            leading and not (d[0] or d[1] or d[2]),*agreement(q,d),*agreement(u,v),
            *scan(a,b,lang,strings),*scan(b,a,lang,0),*scan(a,b+c,lang,strings),*scan(c,a,lang,0))


def features(text,tool,lang):
    return pair(text,*descriptor(tool),lang)
