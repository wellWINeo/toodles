"""Description-only lexical evidence for a dynamic tool verifier (RU/EN).

Concepts collapse common synonyms. Words outside the vocabulary still contribute
via surface stems. No concept ID is returned as a feature or used as a decision.
"""
from functools import lru_cache
import re
from typing import NamedTuple


# A trailing star accepts inflections. Longest explicit stem wins.
_VERBS = """
set select choose configure adjust change assign specify use put make установ* выстав* настрой* настрои* задай задайт* задать выбер* выбрат* измени* изменя* постав* сдела* выбира* смен* поменя* зафиксир*
add append insert include attach give award добав* встав* прибав* начисл* допиш* дополни* закинь внести
remove delete discard drop erase clear subtract deduct eliminat* убер* убир* убрат* удал* выч* исключ* снимай* снят* сотри стерет* сними списат* спиши
create generate build созда* создай заведи
reset revert сброс* сбрасы* обнул*
replace swap замен* замени
up increase raise boost grow increment higher louder увеличить увелич* повы* подним* подн* нараст* подними больше выше громче
down lower decrease reduce cut decrement quieter smaller less умень* пониз* сниз* снижа* опусти* меньше ниже тише
enable activate allow permit unmute включ* активир* разреш*
disable deactivate block forbid ban выключ* отключ* деактив* запрет* заблокир*
start begin launch run initiate нача* начни запус* старт* начина*
stop end finish terminate abort останов* останови* заверш* закончи* прекрат* прерв* перестан* кончи*
pause suspend hold пауз* приостанов* притормоз*
resume continue unpause продолж* возобнов*
mute silence quiet заглуш* приглуш* замолч* беззвуч*
show display reveal unhide visible view покаж* показ* отображ* видим* отобраз* вывед* вывод*
hide conceal invisible спряч* пряч* скро* скры* невидим*
find locate search lookup найди найдите найти ищ* поиск* отыщ* разыщ*
check inspect verify tell report status провер* скаж* расскаж* узнай* уточни* сообщ*
preview предпросмотр* предварительн*
save store keep retain сохра* запомн* остав*
load apply recall retrieve загрузи* загрузит* примени* применят*
open eject unlock expand unfold откр* выдвин* разблок* раскро*
close shut lock затвор* закр* задвин*
restore reopen recover return bring восстанов* верн* возвращ*
undo cancel reverse отмен* откат*
redo repeat повтор*
connect link pair подключ* подсоедин* соедин* сопря*
disconnect unlink unpair отсоедин* разъедин* разорви* разъединить
accept answer reply approve приним* прими принят* ответ*
reject decline deny dismiss отклон* откаж* отбит*
move shift relocate transfer перенес* передвин* перемест* сдвин* переноси* сдвиг* перемещ* перелож* подвин* отодвин*
copy duplicate clone скопир* копир* дублир* копию копия копии дубликат* продублир*
paste вкле*
rename переимен*
mark flag count отмет* помет* помеч* отмеч*
pin закреп* прикреп*
unpin откреп* отцеп*
rotate turn spin поверн* повор* разверн* вращ* крути* покрут*
flip mirror отраз* зеркаль*
share broadcast stream demonstrate подел* транслир* трансляц* демонстр* демонстрац*
send forward отправ* пошл* перешл* пересла* вышли
print напечат* распечат* печат*
download скач*
upload выгрузить
export экспорт*
import импорт*
sync синхрон*
record log register запис* запиш* регистр* зарегистрир* учти* учест* внеси
archive архивир* заархив*
empty drain unload опустош* очист* очищ* выгруз* вылей* слей*
clean wash протри* помой* почист*
serve dispense pour подай выдай выдат* дай налей насып*
go jump navigate перей* перейд* переход* иди переходи* отправься
play listen воспроизв* проигра* игра* послуш*
skip пропуст* пропуска*
schedule plan назнач* заплан* планир*
remind notify напомн* уведомить предупред*
snooze postpone отлож*
edit modify редакт* изменен* правк* отредакт*
resize crop trim constrain обреж* подреж* обрез* укорот*
limit cap огранич* предел* лимит*
zoom масштаб* приблиз* отдал*
like favorite лайк* избранн*
call dial позвони* набери*
sort order сортир* отсортир* упорядоч*
filter фильтр* отфильтр*
bookmark закладк*
translate перевед* перевест*
"""
_ATTRIBUTES = """
left counterclockwise anticlockwise лев* влев* налев* слев*
right clockwise правый правую правое правом правого вправ* направ* справ*
top upper верх* сверху наверх*
bottom нижн* снизу внизу
early earlier sooner раньше пораньше
late later позже попозже позднее
before prior перед до
after following после затем
next следующ* дальше
previous prev предыдущ* прошл*
first beginning перв* начале начала
last latest recent recently последн* конц* конец
read прочитан* прочтен* прочтени*
unread непрочит* непрочтен*
inbound incoming входящ*
outbound outgoing исходящ*
horizontal горизонт*
vertical вертик*
front передн*
back backward backwards rear задн* назад
inside inward внутр*
outside outward наруж*
day daytime дневн* днем
night nighttime ноч*
"""
_UNITS = """
percent percentage pct процент*
degree degrees celsius fahrenheit градус* цельси*
second sec secs секунд* сек
minute min mins минут* мин
hour hr hrs час часам* часа часов*
millimeter millimetre mm миллимет* мм
centimeter centimetre cm сантимет* см
meter metre метр метра метров
kilometer kilometre km километ* км
pixel px пиксел*
point pt pts очк* балл* пункт*
level уров* ступен*
rpm revolution rev оборот*
gram грамм*
kilogram kg килограмм* кг
liter litre литр*
dollar usd доллар*
ruble рубл*
"""
# General nouns are also useful as evidence of a change of object.
_NOUNS = """
picture image photo photograph snapshot изображ* фото фотограф* сним* картин* рисун*
video movie film видео фильм*
sound audio noise звук* аудио
music tune song track composition музык* песн* трек* композиц*
album альбом*
clip клип* аудиоклип*
playlist плейлист* подборк*
screen monitor экран* диспле* монитор*
phone telephone smartphone mobile телефон* смартфон* мобильн*
computer pc desktop компьютер* компьют* пк
laptop notebook ноутбук*
tablet планшет*
watch smartwatch часы часах
tv television телевиз* тв
speaker loudspeaker колонк* динамик*
headphone headset earbud earphone наушник* гарнитур*
camera webcam камер*
device gadget устройств* девайс*
remote пульт*
button key кнопк* клавиш*
printer принтер*
file файл*
folder directory папк* каталог*
document doc документ*
page страниц*
text текст*
word слов*
line row строк* строч* ряд рядов
column столб* колонок
sheet spreadsheet table таблиц* лист листа листе
slide слайд*
presentation презентац*
editor редактор*
browser браузер*
window окн* окон*
tab вклад*
note замет*
message msg сообщени*
chat conversation чат* диалог* бесед* переписк*
email mail letter письм* почт* имейл*
subject topic тем* заголов*
sender author отправител* автор*
contact контакт*
number номер*
tag label метк* тэг* тег* ярлык*
event appointment событ* мероприят*
meeting conference встреч* совещан* конференц* видеовстреч*
calendar календар*
reminder напоминан*
notification alert уведомлен* оповещен*
alarm будильн*
timer таймер*
date дат*
time время времен*
duration length длительн* продолжительн*
speed rate скорост*
volume громк*
brightness ярк*
temperature temp температур*
color colour цвет*
size размер*
width ширин*
height высот*
angle tilt угол угл* наклон*
light lamp lighting освещ* ламп* свет*
door двер*
water вод*
machine машин*
mode режим*
setting settings option options параметр* настройк*
project проект*
name title названи* имя имен*
team команд*
list список списк*
app application приложен*
map карт*
location place местополож* мест*
room комнат*
address адрес*
"""
_GROUPS = """
add remove
up down
enable disable
start stop
pause resume
show hide
open close
save load
undo redo
connect disconnect
accept reject
pin unpin
upload download
export import
left right
top bottom
early late
before after
previous next
first last
read unread
inbound outbound
horizontal vertical
front back
inside outside
day night
"""
# Semantically close operators provide weaker evidence than exact synonyms.
_RELATED = """
set enable start
enable connect show open resume
disable disconnect hide close stop mute
start play resume
remove empty hide
add create save
find show check
load restore redo
move send
go open show
up add
down remove
"""


def _groups(table):
    return [frozenset(line.split()) for line in table.splitlines() if line]


def _vocabulary():
    exact, prefixes = {}, {}
    classes = []
    for table in (_VERBS, _ATTRIBUTES, _UNITS, _NOUNS):
        names = set()
        for row in table.splitlines():
            if not row:
                continue
            key, *forms = row.split()
            names.add(key)
            for form in (key, *forms):
                if form.endswith("*"):
                    prefixes[form[:-1]] = key
                else:
                    exact[form] = key
        classes.append(frozenset(names))
    return exact, prefixes, *classes


_EXACT, _PREFIX, _ACTIONS, _FACETS, _MEASURES, _OBJECTS = _vocabulary()
_OPPOSITE = {a: b for pair in _groups(_GROUPS) for a in pair for b in pair if a != b}
_CLOSE = {a: frozenset().union(*(s for s in _groups(_RELATED) if a in s)) for a in _ACTIONS}
_SKIP = set("""
i me my mine you your we our the a an s d ve ll it its this that these those them their please kindly
want need would could should can may like get let help now currently current named given specified
selected particular existing active another during most there here just already again really to in at for of with as
and or on off is has be being been do does are was have if whether by so will than how far one single
from into other such via using which what that some
я мне меня мы мой мою моя моих ты вы нам свой свою он она его ее это этот эту эта этом этой этих этого
то что как по к под от над при за в во на для у с со из об о и а или давай да нужно надо можно хочу мне
пожалуйста пусть чтобы сейчас еще уже только же бы ли там тут здесь который когда где не нет
""".split())
_FILLER = re.compile(r"текущ|выбранн|указанн|нужн|данн|активн|нынешн|пожалуйст|названн|одн[оуиа]")
_NUM = re.compile(
    r"\d+(?:[.,]\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty|"
    r"hundred|thousand|half|ноль|нул\w*|один|одна|одно|одну|два|две|три|четыре|пять|шесть|семь|восемь|девять|"
    r"десять|\w+надцать|\w+дцать|сорок|\w+десят|девяносто|сто|двести|триста|четыреста|\w+сот|тысяч\w*|полчаса"
)
_NEG = re.compile(r"\b(?:не|нельзя|не надо|не нужно|ни в коем случае|никогда|запрещаю|not|never|don t|dont|can t|no longer|avoid|refrain)\b")
_CANCEL = re.compile(r"\b(?:нет|передумал\w*|отбой|забудь|оставь как|как было|неважно|не надо|ничего не|never mind|nevermind|cancel that|forget it|changed my mind|leave .{0,14}alone|actually no|no wait)\b")
_ASK = re.compile(r"^(?:(?:please|пожалуйста) )?(?:what|when|who|why|which|how|where|is|are|has|have|did|does|do i|tell|како\w*|где|что|сколько|зачем|когда|кто|почему|есть ли|проверь\w*|скажи)\b|\bли\b")
_ALL = re.compile(r"\b(?:all|every|each|both|everything|whole|entire|everyone|multiple|все|всех|всем|всего|всеми|всю|весь|вся|обе|оба|кажд\w*|целиком|полностью|сразу|нескольк\w*)\b")
_LIMIT = re.compile(r"\b(?:only|except|excluding|including|without|default|automatically|always|permanently|exactly|instead|unless|between|through|кроме|исключая|включая|только|без|вместо|по умолчанию|автоматически|всегда|навсегда|ровно|отдельно)\b")
_TIME = re.compile(r"\b(?:after|before|until|tomorrow|yesterday|tonight|daily|later|midnight|week\w*|at \d+|in (?:\w+ ){1,3}(?:minute|second|hour)s?|через|завтра|вчера|позже|ежедневно|утром|вечером|выходн\w*|будн\w*|полночь|после)\b")
_STEP = re.compile(r"\b(?:by|more|less|extra|another|additional|plus|minus|на|еще на|плюс|минус|прибав\w*|сниз\w*) (?:\d|two|three|five|ten|один|дв[ае]|три|пять|десять)")
_RANGE = re.compile(r"\d+\s*(?:-|–|—|through|to|по|до)\s*\d+")
_TOKEN = re.compile(r"[а-яa-z]+|\d+(?:[.,]\d+)?|%|°")
_PHRASES = {
    "pair of": "a", "turn on": "enable", "switch on": "enable", "turn off": "disable",
    "switch off": "disable", "power off": "disable", "power on": "enable",
    "on or off": "enable disable", "get rid of": "remove", "bring back": "restore",
    "roll back": "undo", "shut down": "disable", "look for": "find",
    "не прочитано": "непрочитано", "не прочитанным": "непрочитанным",
    "по часовой": "вправо", "против часовой": "влево",
}
_PHRASE = re.compile(r"\b(?:" + "|".join(_PHRASES) + r")\b")


@lru_cache(maxsize=16384)
def _concept(word):
    if word in _EXACT:
        return _EXACT[word]
    if word.isascii():
        for suffix in ("ies", "es", "s", "ing", "ed", "d"):
            if word.endswith(suffix):
                root = word[:-len(suffix)]
                for base in (root, root + ("y" if suffix == "ies" else "e")):
                    if base in _EXACT:
                        return _EXACT[base]
        return word if word.endswith("ss") else word.removesuffix("s")
    for size in range(min(16, len(word)), 1, -1):
        if word[:size] in _PREFIX:
            return _PREFIX[word[:size]]
    return word[:5]


class _Parse(NamedTuple):
    actions: tuple
    objects: tuple
    attributes: frozenset
    units: frozenset
    numbers: int
    flags: tuple
    first: str


@lru_cache(maxsize=4096)
def _parse(text):
    raw = text.lower().replace("ё", "е")
    sent = " ".join(_TOKEN.findall(raw)).replace("%", "percent").replace("°", "degree")
    sent = _PHRASE.sub(lambda m: _PHRASES[m[0]], sent)
    if "turn " in sent or "switch " in sent:
        if " off" in sent and " or " not in sent:
            sent = re.sub(r"\b(turn|switch) ", "disable ", sent, count=1)
        elif sent.endswith(" on"):
            sent = re.sub(r"\b(turn|switch) ", "enable ", sent, count=1)
    actions, objects, attributes, units = [], [], set(), set()
    first = ""
    count = 0
    prev_num = False
    for word in sent.split():
        if _NUM.fullmatch(word):
            count += int(not prev_num)
            prev_num = True
            continue
        prev_num = False
        if word in _SKIP or _FILLER.match(word):
            continue
        key = _concept(word)
        if key in _FACETS:
            attributes.add(key)
        elif key in _MEASURES:
            units.add(key)
        elif key in _ACTIONS:
            first = first or key
            actions.append(key)
        elif len(key) > 1:
            first = first or key
            objects.append(key)
    flags = tuple(bool(pattern.search(sent)) for pattern in (_NEG, _CANCEL, _ASK, _ALL, _LIMIT, _TIME, _STEP))
    return _Parse(tuple(actions), tuple(objects), frozenset(attributes), frozenset(units), count,
                  (*flags, bool(_RANGE.search(raw)), "?" in raw), first)


@lru_cache(maxsize=2048)
def _schema(description, fields):
    body = _parse(description)
    props = [_parse(d) for _, d in fields]
    objects = frozenset(body.objects)
    return (body, objects, frozenset().union(*(p.objects for p in props)),
            body.units.union(*(p.units for p in props)),
            sum(t in ("integer", "number") for t, _ in fields),
            sum(t == "string" for t, _ in fields))


NAMES = tuple("""
action_hit head_hit action_conflict opposite related_action other_action multi_action
query_action description_action verbatim_head unknown_head
object_hits object_recall object_precision head_object_hit object_conflict missing_object
extra_objects extra_known_objects novel_object_share field_object_hit object_only action_only
facet_hit facet_conflict extra_facet missing_facet
unit_match unit_conflict unexpected_unit
has_number excess_numbers missing_numbers no_number_slot
negative withdrawn question bulk extra_bulk restricted extra_restriction delayed extra_time
relative range question_mark compatible
""".split())


def features(text: str, tool: dict, lang: str) -> list[float]:
    """Symmetric bilingual features. Schema identifiers and order are ignored."""
    q = _parse(text)
    props = tool.get("parameters", {}).get("properties", {})
    fields = tuple(sorted((p.get("type", ""), p.get("description", "")) for p in props.values()))
    d, targets, params, units, numeric, strings = _schema(tool.get("description", ""), fields)
    qa, da = set(q.actions), set(d.actions)
    head = q.actions[0] if q.actions else ""
    head_hit = head in da
    hit = bool(qa & da)
    related = bool(_CLOSE.get(head, frozenset()) & da)
    opposite = any(_OPPOSITE.get(k) in da for k in qa - da)
    if head in ("connect", "disconnect", "enable", "disable") and not related:
        opposite |= bool(_CLOSE[_OPPOSITE[head]] & da)
    facet_conflict = any(_OPPOSITE.get(k) in d.attributes for k in q.attributes - d.attributes)
    conflict = bool(head and da and not (head_hit or related))
    obj = set(q.objects)
    overlap = obj & targets
    extra = obj - targets - params
    unit_conflict = bool(q.units and units and q.units - units)
    neg, cancel, ask, bulk, restricted, time, step, interval, mark = q.flags
    return list(map(float, (
        hit, head_hit, conflict, opposite, related and not head_hit, bool(qa - da),
        len(qa) > 1, bool(qa), bool(da), bool(d.first and d.first == q.first),
        bool(q.first and q.first in extra),
        len(overlap), len(overlap) / max(1, len(targets)), len(overlap) / max(1, len(obj)),
        bool(d.objects and d.objects[0] in obj), bool(obj and targets and not overlap),
        bool(targets - obj), max(0, len(extra) - strings), len(extra & _OBJECTS),
        len(extra) / max(1, len(obj)), bool(obj & params),
        bool(overlap and not hit), bool(hit and targets and not overlap),
        bool(q.attributes & d.attributes), facet_conflict,
        bool(q.attributes - d.attributes), bool(d.attributes - q.attributes),
        bool(q.units & units), unit_conflict, bool(q.units and not units),
        bool(q.numbers), max(0, q.numbers - numeric), max(0, numeric - q.numbers),
        bool(q.numbers and not numeric),
        neg, cancel, ask, bulk, bulk and not d.flags[3],
        restricted, restricted and not d.flags[4], time, time and not d.flags[5],
        step, interval, mark,
        bool((hit or related) and overlap and not (opposite or facet_conflict or unit_conflict)),
    )))
