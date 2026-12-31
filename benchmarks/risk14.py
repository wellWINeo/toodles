"""Conservative evidence against a call, based on the described operation and scope."""
from functools import lru_cache
import re
from benchmarks.polarity14 import _parse, _ACTIONS, _CLOSE, _OBJECTS, _OPPOSITE

# A request about a different type of object can be a near-perfect string match.
# E.g., numerical height, width and depth share the same dimensions and units.
GROUPS = (
    "picture video audio text screen music", "line column", "file folder", "width height angle size",
    "phone computer tablet laptop tv watch", "date time", "temperature volume speed brightness",
    "sender subject", "alarm timer", "playlist album", "tab window", "email chat message",
)
FACETS = ("early late", "first last", "left right top bottom", "next previous", "front back",
          "horizontal vertical", "day night", "read unread", "inbound outbound")
EXCLUSIVE = [set(x.split()) for x in GROUPS]
AXES = [set(x.split()) for x in FACETS]
INFO = set("show find check preview".split())
META = set("set select use mark".split())
ANALOGUES = (
    "add up create", "remove down", "delete remove empty", "load restore redo", "restore open undo",
    "mute disable hide stop close", "hide remove", "archive save", "move send", "schedule create",
    "serve add", "go open show", "set enable start", "resume enable start", "show enable open",
    "translate convert", "set zoom limit", "play enable start", "record add save", "find preview check",
    "copy create", "create insert", "receive answer accept", "move go", "print send",
)
LIKE = {x:set([x])|set(_CLOSE.get(x,())) for x in _ACTIONS}
for synonyms in ANALOGUES:
    for x in synonyms.split():
        LIKE.setdefault(x,set()).update(synonyms.split())
# Test each qualifier against the supplied definition. Never reject a check simply
# because it was phrased as a question if this is itself an information tool.
QUERY = re.compile(r"^(?:how (?:many|much|long|far|do|can|does)|who|whether|when|where|why|which|what|is|was|were|has|have i|did|are|does|do i|tell me|check|сколько|где|что|как|како\w*|каки\w*|каку\w*|кто|зачем|когда|почему|проверь|узнай|скажи)\b|\b(?:ли|whether|if (?:the|my))\b")
TIME = re.compile(r"\b(?:tomorrow|today|tonight|automatically|always|every time|each time|daily|next week|in an hour|at midnight|after|during|weekdays?|weekends?|завтра|сегодня|потом|через|когда|всегда|после|автоматически|кажды\w*|если|вечером|утра|вечера|по будням)\b")
BULK = re.compile(r"\b(?:all|both|everything|each|every|everyone|everybody|все|всё|всех|обе|оба|кажд\w*|всем)\b")
EXTRA = re.compile(r"\b(?:instead of|except|without|only|as well|besides|together|same time|and then|another|other|entirely|без|кроме|вместо|одновременно|друг\w*|также|отдельно|тоже|а потом|затем|только)\b")
REL = re.compile(r"\b(?:by|extra|additional|more|less|increase|reduce|raise|lower|decrease|увелич\w*|уменьш\w*|прибав\w*|сниз\w*|подним\w*)\b")
ABORT = re.compile(r"\b(?:wait don t|don t do|actually no|no wait|scratch it|cancel it|нет (?:пусть|остав\w*|остан\w*|не)|ой остав\w*|не делай|передумал\w*)\b")
LATER = re.compile(r"\b(?:once|until|when|in (?:an?|one|\d+) (?:second|minute|hour|day)s?|пока|как только|спустя)\b")
COLLECTION = re.compile(r"\b(?:entire|whole|entirely|throughout|полностью|целиком|весь|всю)\b")
# Modifiers often describe an additional operation or an output channel.
# Compare each family separately with both the tool and its fields.
QUALIFIERS = tuple(re.compile(r"\b(?:"+s+r")\b") for s in (
    r"preview|предпросмотр\w*|предварительн\w*",
    r"clipboard|буфер\w*",
    r"aloud|out loud|вслух",
    r"permanent\w*|forever|навсегда|безвозвратно",
    r"default\w*|по умолчанию",
    r"quietly|silently|тихо|беззвучно",
    r"panel|sidebar|toolbar|панел\w*",
    r"recording\w*|запис[ьи]",
    r"recurring|periodic\w*|повторяющ\w*",
    r"remind\w*|notif\w*|напомин\w*|уведом\w*",
    r"list of|список",
    r"permission\w*|access|allow|доступ\w*|разреш\w*",
    r"restart|reboot|перезапус\w*|заново",
    r"lock|unlock|заблокир\w*|разблокир\w*",
    r"sharpness|резкост\w*",
    r"contrast|контраст\w*",
    r"link to|ссылк\w*",
    r"extend|shorten|продл\w*|сократ\w*",
))


@lru_cache(maxsize=16384)
def evidence(text,desc,full,numeric,strings,boolean):
    q,d,f=_parse(text),_parse(desc),_parse(full)
    qa,da=set(q.actions),set(d.actions)
    head=q.actions[0] if q.actions else ""
    target=d.actions[0] if d.actions else ""
    common=qa&da
    qo,do=set(q.objects),set(d.objects)
    fo=set(f.objects)
    def conflict(qset,dset,families):
        return any(qset&family and dset&family and not qset&dset&family for family in families)
    bad_object=conflict(qo,do,EXCLUSIVE)
    bad_axis=conflict(q.attributes,d.attributes,AXES)
    bad_op=any(_OPPOSITE.get(k) in da for k in qa-da) and not boolean
    wrong_verb=bool(head and target and head!=target and head not in META and
                    head not in da and not (LIKE.get(head,set()) & da) and not boolean)
    missing_attr=bool(d.attributes-q.attributes)
    query=bool(QUERY.search(text) and not (da&INFO or QUERY.search(desc)) and not _parse(desc).flags[2])
    time=bool((TIME.search(text) or LATER.search(text)) and not (TIME.search(full) or LATER.search(full)))
    bulk=bool((BULK.search(text) or COLLECTION.search(text)) and not (BULK.search(desc) or COLLECTION.search(desc)))
    extra=bool(EXTRA.search(text) and not EXTRA.search(desc))
    relative=bool(numeric and REL.search(text) and not REL.search(desc) and target in META)
    more_num=max(0,q.numbers-numeric)
    added=len((qo-fo)&_OBJECTS)
    primary=bool(q.objects and d.objects and q.objects[0] not in fo and q.objects[0] in _OBJECTS)
    no_object=bool(do&_OBJECTS and qo&_OBJECTS and not qo&fo)
    no_slot=bool(strings and not (qo-fo) and not qa-da)
    stop=bool(ABORT.search(text))
    unsupported=sum(bool(p.search(text) and not p.search(full)) for p in QUALIFIERS)
    alternate=bool(head and target and head!=target and head not in META and
                   head not in LIKE.get(target,set()) and target in qa and not boolean)
    # Distinguish an operation on a container from one on its contents.
    entity=bool(q.objects and d.objects and q.objects[0]!=d.objects[0] and
                q.objects[0] in do and d.objects[0] not in qo and q.objects[0] in _OBJECTS)
    unit=bool(q.units and f.units and q.units-f.units and not (q.units|f.units)<={"minute","second","hour"})
    risk=(3*stop + 2.5*query + 1.8*time + 1.6*bad_op + 1.8*bad_axis + 1.5*bad_object +
          1.2*unit + 1.1*min(1,more_num) + .9*bulk + .95*extra + 1.1*relative + .95*wrong_verb +
          .55*primary + .55*no_object + .55*no_slot + .3*min(2,added) +
          1.65*min(1,unsupported)+.8*alternate+.6*entity)
    return [risk,bad_object,bad_axis,bad_op,wrong_verb,missing_attr,query,time,bulk,extra,relative,more_num,
            added,primary,no_object,no_slot,stop,unit,head==target and bool(head),len(common),
            bool(common and qo&do),len(qo-fo)-strings,len(qo&do),len(do-qo),len(qa-da),
            unsupported,alternate,entity]


def flags(text,tool):
    props=tool["parameters"]["properties"].values()
    kinds=[p["type"] for p in props]
    desc=tool["description"].casefold()
    full=desc+" "+" ".join(sorted(p["description"].casefold() for p in props))
    return evidence(text,desc,full,kinds.count("integer"),kinds.count("string"),"boolean" in kinds)
