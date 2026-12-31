"""Paired, manually reviewed MASSIVE 1.1 test requests for unseen tool schemas."""
from dataclasses import dataclass
from functools import lru_cache
import re

from benchmarks.novel34 import _orders
from toodles import real4


@dataclass(frozen=True)
class _Action:
    name: str
    ru: str
    en: str
    intent: str
    calls: tuple[int, ...]
    near: tuple[int, ...]
    # MASSIVE slot, parameter, RU and EN parameter descriptions, in utterance order.
    fields: tuple[tuple[str, str, str, str], ...] = ()


# Fixed source IDs shared by both locales. Adjacent actions stay in the menu
# when one of them is replaced. No outcomes are used to select the requests.
_ACTIONS = (
    _Action("available_lists", "Показать все доступные на устройстве списки",
            "Show all available lists on this device", "lists_query",
            (10577, 10851, 11172, 11174), (10565, 10684, 10956, 11081)),
    _Action("named_list_contents", "Прочитать содержимое списка по его названию",
            "Read the items in a named list", "lists_query",
            (10493, 10757, 10759, 10804), (10427, 10501, 10755, 10843),
            (("list_name", "name", "Название списка", "List name"),)),
    _Action("personal_agenda", "Показать личное расписание на указанный период",
            "Show my calendar for a given date or period", "calendar_query",
            (7120, 8461, 8469, 9197), (6801, 8042, 8043, 9116),
            (("date", "period", "Дата или период", "Date or period"),)),
    _Action("clear_entire_calendar", "Удалить все события из личного календаря",
            "Delete every event in my calendar", "calendar_remove",
            (7080, 8925, 9015, 9088), (6798, 7117, 7741, 9194)),
    _Action("pending_reminders", "Показать мои действующие напоминания",
            "List my pending reminders", "calendar_query",
            (7762, 7844, 8129, 8795), (6836, 7262, 7455, 8900)),
    _Action("check_new_mail", "Проверить, есть ли новые письма в почтовом ящике",
            "Check whether any new email has arrived", "email_query",
            (15763, 15777, 15785, 16384), (16385, 17138, 16361, 16730)),
    _Action("company_share_price", "Узнать текущую цену акции компании",
            "Get the current share price of a company", "qa_stock",
            (13754, 14090, 14253, 14342), (13639, 14919, 14925, 13934),
            (("business_name", "company", "Название компании", "Company name"),)),
    _Action("currency_pair_rate", "Узнать курс одной валюты к другой",
            "Get the exchange rate between two currencies", "qa_currency",
            (13684, 14763, 14928, 15032), (13666, 13966, 14142, 14526),
            (("currency_name", "base", "Исходная валюта", "Base currency"),
             ("currency_name", "quote", "Валюта котировки", "Quote currency"))),
    _Action("nearby_businesses", "Найти поблизости заведения указанного типа",
            "Find nearby businesses of a given type", "recommendation_locations",
            (11942, 11947, 11954, 11959), (11628, 11700, 11922, 12020),
            (("business_type", "category", "Тип заведения", "Business type"),)),
    _Action("nearby_events", "Найти поблизости мероприятия указанного типа",
            "Find nearby events of a given type", "recommendation_events",
            (11681, 11841, 11875, 12098), (11612, 11705, 11767, 11867),
            (("event_name", "category", "Вид мероприятия", "Type of event"),)),
    _Action("play_artist_music", "Включить музыку исполнителя или группы",
            "Play music by an artist or band", "play_music",
            (397, 2962, 3002, 4909), (1489, 3400, 3401, 3146),
            (("artist_name", "artist", "Исполнитель или группа", "Artist or band"),)),
    _Action("start_named_playlist", "Включить мой плейлист по названию",
            "Play one of my playlists by name", "play_music",
            (220, 1546, 3780, 5683), (1833, 1962, 3982, 5258),
            (("playlist_name", "playlist", "Название плейлиста", "Playlist name"),)),
    _Action("next_podcast_episode", "Перейти к следующему выпуску текущего подкаста",
            "Play the next episode of the current podcast", "play_podcasts",
            (11345, 11438, 11458, 11490), (11366, 11451, 11459, 11505)),
    _Action("resume_named_audiobook", "Продолжить прослушивание аудиокниги по названию",
            "Resume a named audiobook from the saved position", "play_audiobook",
            (9680, 9718, 9720, 9909), (9674, 9691, 9726, 9896),
            (("audiobook_name", "title", "Название аудиокниги", "Audiobook title"),)),
    _Action("brew_default_coffee", "Приготовить кофе сейчас со стандартными настройками",
            "Brew coffee now using the default settings", "iot_coffee",
            (1413, 2026, 5017, 5917), (1812, 2288, 3138, 3418)),
    _Action("mute_speakers", "Отключить звук динамиков",
            "Mute the speakers", "audio_volume_mute",
            (804, 2796, 4653, 4994), (1065, 4166, 5221, 5812)),
)


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)
    tools = []
    for action in _ACTIONS:
        props = {key: dict(type="string", description=ru if lang == "ru" else en)
                 for _, key, ru, en in action.fields}
        tools.append(dict(name=action.name, description=getattr(action, lang),
                          parameters=dict(type="object", required=list(props), properties=props)))
    return tools


@lru_cache(maxsize=1)
def _sources():
    wanted = {str(uid) for a in _ACTIONS for uid in a.calls + a.near}
    sources, groups, used = {}, {}, set()
    for lang, group, row, text in real4._sources():
        if real4._classify(row, text, lang) is not None:
            used.add(group)
        uid = row["id"]
        if uid in wanted and row["partition"] == "test":
            if groups.setdefault(uid, group) != group or (lang, uid) in sources:
                raise ValueError(f"Ambiguous source for MASSIVE ID {uid}")
            sources[lang, uid] = row, text
    if set(sources) != {(lang, uid) for lang in ("ru", "en") for uid in wanted}:
        raise ValueError("Incomplete bilingual MASSIVE test inputs")
    if len(set(groups.values())) != len(wanted) or used.intersection(groups.values()):
        raise ValueError("Repeated or previously used real4 group")
    return sources


def _arguments(action, row, text):
    slots = re.findall(r"\[([^ :]+) : ([^\]]+)\]", row["annot_utt"])
    # These tags encode the fixed operation itself, including "move on" in 11458.
    if action.name == "next_podcast_episode":
        cues = ("player_setting", "podcast_descriptor") if row["id"] == "11458" else ("podcast_descriptor",)
    elif action.name == "resume_named_audiobook":
        cues = ("player_setting",)
    else:
        cues = ()
    labels = cues + tuple(field[0] for field in action.fields)
    if row["intent"] != action.intent or tuple(tag for tag, _ in slots) != labels:
        raise ValueError(f"Unexpected MASSIVE annotation for {row['id']}")
    args = {field[1]: real4._normalize(value) for field, (_, value) in
            zip(action.fields, slots[len(cues):], strict=True)}
    if any(not value or f" {value} " not in f" {text} " for value in args.values()):
        raise ValueError(f"Argument outside utterance for {row['id']}")
    return args


def cases(lang):
    """Four call/missing pairs and four distinct unsupported queries per tool."""
    tools, orders = catalog(lang), _orders()
    sources = _sources()
    rows = []
    for i, action in enumerate(_ACTIONS):
        for rotation, (positive, near) in enumerate(zip(action.calls, action.near, strict=True)):
            present, missing = orders[i, rotation]
            for group, uid, indices in (("call", positive, present), ("missing", positive, missing),
                                        ("near", near, present)):
                source, text = sources[lang, str(uid)]
                expected = dict(status="no_call")
                if group == "call":
                    expected = dict(status="call", tool=action.name, arguments=_arguments(action, source, text))
                rows.append(dict(id=f"{action.name}-{uid}-{group}", group=group, target=action.name,
                                 text=text, expected=expected, tools=[tools[j] for j in indices]))
    return rows
