"""Description-only evidence of a conflicting action, entity, or condition.

Each line describes one comparison axis. A slash separates alternatives, spaces
separate synonyms, underscores join words and * denotes a suffix. Only aggregate
counts leave this module, so adding an axis never changes the feature schema.
"""
from functools import lru_cache
import re


# Alternatives are exclusive only when both sides specify a value.
_AXES = """
arriv* land landing* inbound incoming прилет* прибы* посадк* входящ*/depart* takeoff* outbound outgoing leaving вылет* отправлен* отъезд* исходящ*
up upstairs ascend* upward* вверх наверх выш* верхн* подняться/down downstairs descend* downward* вниз внизу ниже нижн* спуститься
north север*/south южн* юг/east восток* восточн*/west запад*
indoor* inside внутр* помещен*/outdoor* outside наруж* улиц*
today tonight сегодня сегодняш* этот_день/tomorrow завтра завтраш*/yesterday вчера вчераш*/day_after_tomorrow послезавтра
past previous prior прошл* предыдущ*/future upcoming following next следующ* будущ* предстоящ*
current live now текущ* сейчас данн*/historic* archive* earlier вчера* прошл* архив* ранее
wind winds windy gust* ветер ветр* порыв*/rain* shower* drizzle* дожд* лив* осадк*/snow* blizzard* снег* метел*/hail град града граде/fog* туман*/storm* thunder* гроз* шторм*/frost* ice гололед* мороз*/heat жара зно*
phone telephone mobile cell number номер* телефон* мобил*/birth* born рожд* родил*/email mail почт* имейл*/age возраст* how_old
name имя имен* названи*/surname lastname фамил*/nickname кличк* псевдоним*
espresso эспрессо/cappuccino капучино капуччино/latte латте/americano американо/mocha мокка мокко/tea чай чая/juice сок сока
scooter* самокат*/bike* bicycle* cycling cycle велосипед* велик*/car cars automobile* авто автомобил* машин*/taxi такси/bus buses автобус*/train trains поезд поездом электричк*/flight* plane* самолет* рейс*/tram* трамва*/boat* ship* лодк* корабл*
coin* penny pennies монет* орел решк*/die dice кубик* кости костей/card cards карт* playing_cards
tempo bpm speed темп* скорост* удар*_в_минут*/per_bar each_bar measure measures meter_signature time_signature bar bars такт* долей доли долю размер_такта
cruise cruising maintain hold_speed keep_speed круиз* поддерж*/warn* alert* notice notif* remind* предупре* оповещен* уведом* сигнал* напом*/cap limit limiter огранич* лимит*
purchase* buy* payment* spend* transaction* покуп* оплат* купи* трат*/multiplayer online_play play_online play_together network_play other_players мультипле* сетев* по_сети онлайн_игр* совместн*_игр*/voice_chat chat messaging чат* переписк*
fill* draw_water напол* набра* набер*/drain* empty* слить слив* спуст* опустош*
automati* auto_join автоподключ* автоматич*/data_sav* low_data data_usage reduce_data econom* эконом* трафик*
cellular mobile_data сотов* мобильн*_данн*/wi_fi wifi беспровод* вайфай*/bluetooth блюту*/ethernet wired проводн*
account* profile* пользовател* учетн* профил*/guest* гост*
brightness ярк*/contrast* контраст*/sharp* резк*/saturat* насыщ*/hue tint оттен*/exposure экспозиц*
single one_time once разов* один_раз однократ*/daily every_day per_day ежедн* суточ* в_день/weekly every_week per_week еженед* в_недел*/monthly every_month per_month ежемес* в_месяц
manual* вручную ручн*/scheduled recurring periodic* расписан* регулярн* периодич*
child* kid* детск* ребенок ребенк* детям/adult* grownup* взросл*
owner* владел*/guest* гост*/admin* админ*
available free vacant свобод* доступ*/busy occupied taken занят*
public shared публич* общедоступ*/private personal личн* приватн*
mail* email* почт* письм*/sms text_message* смс/chat* чат*
stream* поток* трансляц*/recorded recording* запись записи записанн*
start* begin* opening kickoff нача* старт* перв*/final* finish* end result results результат* итог* конц* окончан*
cash налич*/credit_card debit_card картой карту
radius range радиус* дальност*/height высот*/depth глубин*/length длин*/width ширин*
"""
# Specific operations can distinguish otherwise identical descriptions.
_OPERATIONS = """
subscribe* подписат* подпиш* follow following/unsubscribe* unfollow* отпис* отпиш* отмени*_подписк* отменять_подписк* stop_follow* stop_receiv* cancel*_*_subscription* cancel*_subscription* stop_subscrib*
cancel* отмен* останов* stop quit end прекращ* прекрат*/request* call order summon start вызвать вызов* заказать закаж* запуст* начни
reset* clear* zero* wipe* delet* remove* erase* сбро* обнул* удал* очист* пусты* стер*/read* speak* aloud tell say озвуч* проч* вслух скаж*/record* log mark* add* save* register* запис* отмет* сохрани* зафикс* добав* засек*
download* offline скач* загруз* без_интернет*/play* watch* listen* stream* put_on запуст* воспроизв* смотр* посмотр* проигр* послуш*
add* insert* create* attach* добав* внес* созд* прикреп*/find* search* look_up check* lookup* tell узна* найд* найти посмотри проверь поищ*
send* forward* share* text_me text_to отправ* пошл* пришл* подел* перешл*/find* look_up lookup* check* най* узнай*
start* begin* run* launch* запуст* нач* старт*/stop* finish* quit end* останов* заверш* прекрат*/restart* resume* перезапуст* перезагр* возобнов* продолж*
allow* grant* enable* permit* разреш* позвол* включ*/disallow* prohibit* forbid* deny* block* disable* запре* заблок* выключ* отключ*
accept* answer* receive* pick_up ответ* прин* подними_трубк*/reject* decline* dismiss* hang_up отклон* сбро* откаж*
disconnect* unpair* отсоедин* отключ*/connect* pair* подключ* соед*
full* completely entire* до_конца полност* целик*/partial* half* partway чуть* наполов* частич*
drop_off deliver* send* bring принеси* принест* достав*/collect* pick_up pick_*_up take_away забер* забра* унес*
read* show* tell* check* look_up проч* покаж* показ* узнай* узнать скаж*/edit* modify* rename* change* исправ* измен* переимен*
"""
# These qualifiers often add a new operation, output or restriction. They must
# be supported individually, even when every other word matches the schema.
_CONSTRAINTS = """
if unless whenever provided in_case conditional* once_i если при_условии когда_я как_только
until till as_long_as лишь_пока до_тех_пор
via накануне спустя
except excluding apart_from кроме исключая за_исключением
at_least at_most fewer more_than less_than minimum maximum exceed* threshold* больше_чем меньше_чем минимум* максимум* не_менее не_более превыш* порог*
every_time each_time recurring periodic* regularly каждый_раз ежедн* регуляр* периодич*
weekday* weekend* monday* tuesday* wednesday* thursday* friday* saturday* sunday* будн* выходн* понедельник* вторник* средам четверг* пятниц* суббот* воскресень*
next_week next_month this_week last_week week* month* annual* year* yesterday tomorrow недел* месяц* ежемес* еженед* год года вчера завтра
delay* postponed* delayed late canceled cancelled on_time вовремя опозд* задерж* отмененн* отменен*
later tonight midnight sunset sunrise at_noon tomorrow_morning this_evening at_night позже потом сегодня_вечером полуноч* закат* рассвет* утром вечером ночью
in_*_minute* in_*_hour* in_*_second* from_now через_*_минут* через_*_час* через_*_секунд*
also as_well along_with together plus both simultaneously кроме_того еще_и вместе одновременно
temporary temporarily permanent* forever default* временно навсегда постоянн* по_умолчанию
twice triple* double* repeatedly несколько_раз двой* тройн* дважды
repeat_last replay previous last_time recent* последн* прошл* предыдущ*
compare* comparison versus difference* срав* разниц*
odds probability chance* likelihood вероятност* шанс*
statistics* total* average* mean median суммарн* средн* статистик* итог*
recap* trailer* summary preview* synopsis* обзор* трейлер* анонс* пересказ* кратк*
reserve* book_a book_the booking* reservation* заброни* брони* бронь
repair* ремонт* почини*
price* cost* fee* rates fare* pricing стоим* цен* тариф*
sync* синхрони*
paste* встав* вкле*
translat* переве* перевод*
dial* call_back позвон* набери*
replace* swap* exchang* substitut* замен* обменять
limit* cap огранич* лимит*
remind* напом* напомин*
location* route* address* direction* маршрут* адрес* направлен*
path* lane* road* дорожк* троп*
template* example* sample* шаблон* пример образец
sort* filter* группир* отсорт* фильтр*
milk* cream* sugar* strength* flavor* молок* сливк* сахар* крепост* вкус*
from_*_store in_*_store в_магазин* из_магазин*
freight cargo грузов*
"""


# Short ambiguous words can also describe argument values or ordinary phrasing.
# Keep these as weak features unless corroborated by another mismatch.
_WEAK_TERMS = """
while before after during between после перед во_время между пока
only exclusively только исключительно
without без
all everyone everybody whole entire both every все всех всем весь всю оба обе целиком
delete* erase* remove* удал* стереть сотри
sound* tone* volume mute* звук* громк* тон сигна*
friend* family родствен* друз* семьей
share* share_with подел* расшар*
archive* архив*
map* chart* graph* картограф* на_карте график* диаграмм*
"""


def _compile(terms):
    return re.compile(r"\b(?:" + "|".join(t.replace("_", " ").replace("*", r"\w*")
                                         for t in terms.split()) + r")\b")


def _families(source):
    return tuple(tuple(_compile(side) for side in axis.split("/"))
                 for axis in source.splitlines() if axis)


AXES = _families(_AXES)
OPERATIONS = _families(_OPERATIONS)
CONSTRAINTS = tuple(_compile(line) for line in _CONSTRAINTS.splitlines() if line)
STRONG = frozenset(range(len(CONSTRAINTS)))
CONSTRAINTS += tuple(_compile(line) for line in _WEAK_TERMS.splitlines() if line)
RETRACT = _compile("scratch_that never_mind on_second_thought actually_no no_wait wait_no "
                   "changed_my_mind forget_it no_thanks отбой передумал* не_надо нет_пусть нет_не")
QUANTITY = _compile("two three four five six seven eight nine ten several many multiple "
                    "два две трех три четыре пять шесть семь восемь девять десять несколько")
NUMERIC = re.compile(r"\b\d+\b")


def _signature(sentence, families):
    return {i: frozenset(matches) for i, axis in enumerate(families)
            if (matches := [j for j, p in enumerate(axis) if p.search(sentence)])}


@lru_cache(maxsize=16384)
def _parse(text):
    sentence = " ".join(re.findall(r"\w+", text.casefold().replace("ё", "е")))
    sentence = sentence.replace("day after tomorrow", "послезавтра")
    return (_signature(sentence, AXES), _signature(sentence, OPERATIONS),
            frozenset(i for i, p in enumerate(CONSTRAINTS) if p.search(sentence)),
            bool(RETRACT.search(sentence)), bool(QUANTITY.search(sentence) or NUMERIC.search(sentence)))


def _compare(q, d):
    shared = q.keys() & d.keys()
    conflict = sum(q[i].isdisjoint(d[i]) for i in shared)
    mixed = sum(not q[i].issubset(d[i]) for i in shared) - conflict
    return conflict, len(shared) - conflict, mixed, len(q) - len(shared), len(d) - len(shared)


NAMES = ("cost", "conflict", "agreement", "mixed", "extra_axis", "missing_axis",
         "operation_conflict", "operation_match", "mixed_operation", "extra_operation",
         "missing_operation", "unsupported", "supported", "missing", "retraction",
         "extra_quantity", "unsupported_only", "conflict_only", "strong_condition")


def features(text: str, tool: dict, lang: str) -> list[float]:
    """The first feature is a bounded soft penalty, never a hard veto."""
    fields = tool.get("parameters", {}).get("properties", {}).values()
    desc = " ".join([tool.get("description", ""), *sorted(p.get("description", "") for p in fields)])
    q, qa, qc, retracted, quantity = _parse(text)
    d, da, dc, _, counted = _parse(desc)
    axis = _compare(q, d)
    operation = _compare(qa, da)
    extra = len(qc - dc)
    excess = quantity and not counted and not any(p.get("type") in ("integer", "number") for p in fields)
    # Discount overlapping evidence. A condition and a conflicting value can
    # refer to the same words, e.g. a different day in a scheduled operation.
    conflict = max(2.2 * bool(axis[0]), 1.4 * bool(operation[0]))
    strong = len((qc - dc) & STRONG)
    unsupported = max(min(2., 1.3 * strong + .4 * (extra - strong)), 1.5 * excess)
    cost = min(4., max(conflict, unsupported) + .25 * min(conflict, unsupported)
               + .35 * bool(axis[2]) + 3. * retracted)
    return list(map(float, (cost, *axis, *operation, extra, len(qc & dc), len(dc - qc),
                            retracted, excess, bool(extra and not conflict), bool(conflict and not extra), strong)))
