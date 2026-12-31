"""Independent, paired checks of routing with and without a requested tool.

The three parts have independent actions and random streams. Calibration is
for choosing thresholds, challenge is for comparing models, and blind is for
a single evaluation of the frozen system. A pair shares its transcript, tool
positions, catalog size and close competitor. Only the target is replaced.
"""
from dataclasses import dataclass
import random

from .corpus3 import Case, KNOWN, catalog
from .data import LANGUAGES, ROOMS, ROOM_WORDS


@dataclass(frozen=True)
class Field:
    name: str
    kind: str
    ru: str
    en: str
    # Spoken Russian and English spans followed by the normalized value.
    # An empty tuple marks a boolean expressed by the verb itself.
    values: tuple = ()


def _copy(name, ru, en, russian, english, prep_ru="", prep_en=""):
    return Field(name, "string", ru, en, tuple(
        (prep_ru + a, prep_en + b, (a, b))
        for a, b in zip(russian.split(), english.split(), strict=True)))


_ROOM = Field("room", "string", "Комната в доме", "Room in the home", tuple(
    (ROOM_WORDS["ru"][i], ROOM_WORDS["en"][i], ROOMS[i]) for i in range(1, 5)))
_LEVEL = Field("percent", "integer", "Уровень в процентах", "Level as a percentage", (
    ("на двадцать процентов", "to twenty percent", 20), ("на 65 процентов", "to 65 percent", 65),
    ("на сорок пять процентов", "to forty five percent", 45), ("на 90 процентов", "to 90 percent", 90)))
_SECONDS = Field("seconds", "integer", "Продолжительность в секундах", "Duration in seconds", (
    ("на семь минут", "for seven minutes", 420), ("на 45 секунд", "for 45 seconds", 45),
    ("на две минуты", "for two minutes", 120),
    ("на двадцать секунд", "for twenty seconds", 20), ("на 15 минут", "for 15 minutes", 900)))
_MINUTES = Field("minutes", "integer", "Продолжительность в минутах", "Duration in minutes", (
    ("на семь минут", "for seven minutes", 7), ("на 15 минут", "for 15 minutes", 15),
    ("на двадцать пять минут", "for twenty five minutes", 25), ("на 40 минут", "for 40 minutes", 40)))
_NUM = (("четыре", "four", 4), ("12", "12", 12), ("семнадцать", "seventeen", 17),
        ("тридцать два", "thirty two", 32), ("48", "48", 48))


def _number(name, ru, en, prefix_ru="", prefix_en=""):
    return Field(name, "integer", ru, en, tuple((prefix_ru + a, prefix_en + b, n) for a, b, n in _NUM))


_APP = _copy("app", "Приложение", "App name", "почта карты биржа чат музыка", "mail maps stocks chat music")
_BOOK = _copy("book", "Название книги", "Book title", "метель лотос ветер солярис", "blizzard lotus wind solaris")
_PAGE = _number("page", "Номер страницы", "Page number", "на странице ", "at page ")
_FILE = _copy("file", "Имя файла", "File name", "план смета бюджет проект", "plan estimate budget project")
_SRC = _copy("source", "Исходная папка", "Source directory", "май июнь июль январь", "may june july january",
             "из папки ", "from folder ")
_DST = _copy("destination", "Папка назначения", "Destination directory", "зима осень весна лето",
             "winter autumn spring summer", "в папку ", "to folder ")
_SPACE = _number("space", "Номер места на парковке", "Parking space number")
_MIX = _copy("playlist", "Название плейлиста", "Playlist name", "дорога волны снег закат", "road waves snow sunset")
_NEW = _copy("new_name", "Новое название", "New name", "ночь покой зной море", "night peace heat sea", "в ", "to ")
_SHIPMENT = _number("parcel", "Номер посылки", "Parcel number")
_DEPOT = _copy("depot", "Пункт отправки", "Pickup point", "мост запад центр берег",
               "bridge west central shore", "из пункта ", "from depot ")
_LOCKER = _copy("locker", "Адресат доставки", "Destination locker", "сад парк вокзал порт",
                "garden park station port", "в постамат ", "to locker ")
_ZONE = _number("zone", "Номер зоны", "Zone number")
_PRINT = _copy("document", "Имя документа", "Document name", "атлас схема дневник журнал",
               "atlas diagram journal magazine")
_COPIES = Field("copies", "integer", "Число копий", "Copy count", (
    ("в двух экземплярах", "in two copies", 2), ("в трех экземплярах", "in three copies", 3),
    ("в 8 экземплярах", "in 8 copies", 8), ("в 10 экземплярах", "in 10 copies", 10)))
_TEAM = _copy("team", "Название команды", "Team name", "буря искра молния полет", "storm spark lightning flight")
_FIELD = _number("pitch", "Номер поля", "Pitch number", "на поле номер ", "on pitch ")


@dataclass(frozen=True)
class Intent:
    name: str
    fields: tuple[Field, ...]
    # Per language: two descriptions, command paraphrases, negated verb phrase
    # (without the negator). Boolean actions use two positive and two negative
    # imperative forms, in that order. Adjacent intents are close competitors.
    ru: tuple[str, str, str]
    en: tuple[str, str, str]


_CALIBRATION = (
    Intent("run_stopwatch", (),
           ("Запускает секундомер|Начать отсчет прошедшего времени",
            "запусти секундомер|начни отсчет на секундомере|включи секундомер", "запускай секундомер"),
           ("Start the stopwatch|Begin measuring elapsed time",
            "start the stopwatch|begin timing me|start measuring elapsed time", "start the stopwatch")),
    Intent("pause_stopwatch", (),
           ("Приостановить секундомер|Ставит замер времени на паузу",
            "приостанови секундомер|останови замер времени|поставь секундомер на паузу", "останавливай секундомер"),
           ("Pause the stopwatch|Suspend elapsed time measurement",
            "pause the stopwatch|put the stopwatch on hold|pause the elapsed time counter", "pause the stopwatch")),
    Intent("switch_blinds", (_ROOM, Field("open", "boolean", "Открыть или закрыть", "Open or close")),
           ("Открывает или закрывает жалюзи|Управление подъемом жалюзи",
            "открой жалюзи|подними жалюзи|закрой жалюзи|опусти жалюзи", "поднимай жалюзи"),
           ("Open or close the blinds|Raise or lower the window shades",
            "open the blinds|raise the shades|close the blinds|lower the shades", "open the blinds")),
    Intent("tilt_blinds", (_ROOM, _LEVEL),
           ("Настроить наклон жалюзи|Меняет угол поворота ламелей",
            "измени наклон жалюзи|выставь наклон ламелей|установи угол жалюзи", "меняй наклон жалюзи"),
           ("Adjust the blind tilt|Set the slat angle for window shades",
            "set the blind tilt|adjust the angle of the slats|change the tilt of the shades", "change the blind tilt")),
    Intent("snooze_alerts", (_APP, _SECONDS),
           ("Временно отключает уведомления приложения|Приостановить оповещения на заданный срок",
            "отложи уведомления приложения|приглуши оповещения приложения|приостанови уведомления приложения",
            "откладывай уведомления приложения"),
           ("Snooze notifications from an app|Temporarily silence application alerts",
            "snooze notifications from|silence alerts from|pause notifications from", "snooze notifications from")),
    Intent("read_alerts", (_APP,),
           ("Читает вслух уведомления приложения|Озвучить оповещения программы",
            "прочти уведомления приложения|озвучь оповещения приложения|зачитай уведомления приложения",
            "читай уведомления приложения"),
           ("Read app notifications aloud|Speak the alerts from an application",
            "read notifications from|read out the alerts from|tell me the notifications from", "read alerts from")),
    Intent("mark_page", (_BOOK, _PAGE),
           ("Добавляет закладку в книге|Сохраняет место для чтения",
            "сделай закладку в книге|поставь метку в книге|добавь закладку в книге", "ставь закладку в книге"),
           ("Bookmark a page in a book|Save the reading position in a book",
            "add a bookmark in|mark my place in|save a bookmark in", "add a bookmark in")),
    Intent("unmark_page", (_BOOK, _PAGE),
           ("Удаляет закладку в книге|Снять метку со страницы книги",
            "убери закладку в книге|удали метку в книге|сними закладку в книге", "удаляй закладку в книге"),
           ("Remove a bookmark from a book|Delete a saved reading position",
            "remove the bookmark in|delete my bookmark in|clear the page marker in", "remove the bookmark in")),
    Intent("duplicate_file", (_FILE, _SRC, _DST),
           ("Скопировать файл между папками|Создает копию файла в другой папке",
            "скопируй файл|сделай копию файла|продублируй файл", "копируй файл"),
           ("Copy a file between folders|Make a duplicate of a file in a different directory",
            "copy the file|make a copy of the file|duplicate the file", "copy the file")),
    Intent("relocate_file", (_FILE, _SRC, _DST),
           ("Переместить файл между папками|Переносит файл в другую папку",
            "перемести файл|перенеси файл|переложи файл", "переноси файл"),
           ("Move a file between folders|Transfer a file to another directory",
            "move the file|relocate the file|transfer the file", "move the file")),
)

_CHALLENGE = (
    Intent("refresh_tab", (),
           ("Перезагружает текущую вкладку браузера|Обновить открытую веб страницу",
            "обнови страницу|перезагрузи вкладку|загрузи страницу заново", "обновляй страницу"),
           ("Reload the current browser tab|Refresh the web page on screen",
            "reload this page|refresh the tab|load the current page again", "refresh the page")),
    Intent("dismiss_tab", (),
           ("Закрывает активную вкладку|Закрыть текущую страницу браузера",
            "закрой вкладку|закрой текущую страницу|убери активную вкладку", "закрывай вкладку"),
           ("Close the active browser tab|Dismiss the current web page",
            "close this tab|close the current page|dismiss the active tab", "close this tab")),
    Intent("locate_space", (_SPACE,),
           ("Показывает расположение парковочного места|Найти место на парковке по номеру",
            "найди парковочное место номер|покажи место на парковке номер|укажи парковочное место номер",
            "ищи парковочное место номер"),
           ("Locate a parking space by number|Show a spot on the parking map",
            "locate parking space|show me parking spot|find parking bay", "locate parking space")),
    Intent("extend_parking", (_SPACE, _MINUTES),
           ("Продлить парковку на выбранном месте|Добавляет время к стоянке автомобиля",
            "продли парковку на месте номер|увеличь время стоянки на месте номер|продли стоянку на месте номер",
            "продлевай парковку на месте номер"),
           ("Extend a parking session|Add time to the parking meter at a specific spot",
            "extend parking at space|extend my stay at parking spot|top up the meter at space",
            "extend parking at space")),
    Intent("rename_playlist", (_MIX, _NEW),
           ("Меняет название плейлиста|Задать новое имя подборке песен",
            "переименуй плейлист|переименуй подборку песен|переименуй список воспроизведения",
            "переименовывай плейлист"),
           ("Rename a playlist|Change the name of a music collection",
            "rename playlist|change the name of playlist|rename the music collection", "rename playlist")),
    Intent("archive_playlist", (_MIX,),
           ("Убрать плейлист в архив|Архивирует подборку песен",
            "заархивируй плейлист|отправь в архив подборку песен|убери в архив плейлист",
            "архивируй плейлист"),
           ("Archive a playlist|Move a music collection into the archive",
            "archive playlist|file away the music collection|archive the playlist called", "archive playlist")),
    Intent("arm_detector", (_ROOM, Field("armed", "boolean", "Включить охрану", "Enable monitoring")),
           ("Управляет датчиком движения|Включить или отключить контроль движения",
            "активируй датчик движения|включи контроль движения|отключи датчик движения|выключи контроль движения",
            "активируй датчик движения"),
           ("Arm or disarm a motion sensor|Switch movement detection on or off",
            "arm the motion sensor|turn on motion detection|disarm the motion sensor|turn off motion detection",
            "arm the motion sensor")),
    Intent("tune_detector", (_ROOM, _LEVEL),
           ("Настроить чувствительность датчика движения|Задает порог чувствительности детектора движения",
            "установи чувствительность датчика движения|поставь чувствительность детектора движения|измени чувствительность датчика движения",
            "меняй чувствительность датчика движения"),
           ("Set motion sensor sensitivity|Adjust the sensitivity of the movement detector",
            "set the motion sensor sensitivity|adjust the motion detector sensitivity|change motion detection sensitivity",
            "set the motion sensor sensitivity")),
    Intent("reroute_package", (_SHIPMENT, _DEPOT, _LOCKER),
           ("Перенаправить посылку в постамат|Заменить пункт выдачи посылки на постамат",
            "перенаправь посылку номер|переадресуй посылку номер|переведи доставку посылки номер",
            "перенаправляй посылку номер"),
           ("Redirect a parcel to a locker|Change a shipment destination to a parcel locker",
            "redirect parcel|reroute package|forward shipment", "redirect parcel")),
    Intent("quote_package", (_SHIPMENT, _DEPOT, _LOCKER),
           ("Рассчитать цену доставки посылки|Узнать стоимость пересылки до постамата",
            "рассчитай стоимость доставки посылки номер|узнай цену пересылки посылки номер|покажи тариф на доставку посылки номер",
            "рассчитывай цену доставки посылки номер"),
           ("Quote the price of sending a parcel|Estimate the shipping fee to a locker",
            "quote the shipping cost for parcel|check the delivery fee for package|estimate postage for shipment",
            "calculate the cost of sending parcel")),
)

_BLIND = (
    Intent("rinse_brewer", (),
           ("Запускает промывку кофемашины|Споласкивает кофейный аппарат водой",
            "промой кофемашину|запусти ополаскивание кофемашины|сполосни кофейный аппарат",
            "промывай кофемашину"),
           ("Run the coffee machine rinse cycle|Flush the coffee maker with water",
            "rinse the coffee maker|flush the espresso machine|run a rinse cycle on the coffee machine",
            "rinse the coffee maker")),
    Intent("descale_brewer", (),
           ("Очищает кофемашину от накипи|Запустить удаление известкового налета в кофеварке",
            "удали накипь в кофемашине|очисти кофеварку от накипи|запусти удаление накипи в кофейном аппарате",
            "удаляй накипь в кофемашине"),
           ("Descale the coffee machine|Remove limescale from the coffee maker",
            "descale the coffee maker|remove scale from the espresso machine|start descaling the coffee machine",
            "descale the coffee maker")),
    Intent("print_document", (_PRINT, _COPIES),
           ("Отправляет документ на печать|Распечатать заданное число экземпляров документа",
            "распечатай документ|отправь на печать документ|напечатай документ", "печатай документ"),
           ("Print copies of a document|Send a file to the printer",
            "print the document|print the file|print the document named", "print the document")),
    Intent("stop_printing", (_PRINT,),
           ("Снимает документ с печати|Отменить задание в очереди принтера",
            "отмени печать документа|сними с печати документ|удали из очереди принтера документ",
            "отменяй печать документа"),
           ("Cancel a print job|Remove a document from the printer queue",
            "cancel printing the document|stop the print job for|cancel the print job named",
            "cancel the print job for")),
    Intent("irrigate", (_ZONE, _SECONDS),
           ("Запускает полив участка на заданное время|Орошение выбранной зоны сада",
            "включи полив в зоне|начни орошение зоны|запусти полив участка номер", "включай полив в зоне"),
           ("Water a garden zone for a specified duration|Start timed irrigation in a garden section",
            "water garden zone|start irrigation in zone|turn on the sprinklers in zone", "water garden zone")),
    Intent("check_moisture", (_ZONE,),
           ("Измеряет влажность почвы в саду|Проверить содержание воды в грунте на участке",
            "проверь влажность почвы в зоне|измерь влажность грунта на участке номер|покажи влажность земли в зоне",
            "измеряй влажность почвы в зоне"),
           ("Check soil moisture in a garden zone|Read the soil water level for a garden section",
            "check soil moisture in zone|read the soil moisture in garden zone|measure the water in the soil in zone",
            "check soil moisture in zone")),
    Intent("toggle_scoreboard", (_FIELD, Field("visible", "boolean", "Показать счет", "Display the score")),
           ("Управляет видимостью счета на табло|Показать или скрыть счет матча",
            "покажи счет на табло|выведи результат на табло|скрой счет на табло|убери результат с табло",
            "показывай счет на табло"),
           ("Show or hide the match score|Control score visibility on the scoreboard",
            "show the score|display the match score|hide the score|hide the match score", "show the score")),
    Intent("scoreboard_level", (_FIELD, _LEVEL),
           ("Меняет яркость спортивного табло|Настроить подсветку табло на стадионе",
            "настрой яркость табло|измени подсветку табло|выставь яркость экрана табло", "меняй яркость табло"),
           ("Set scoreboard brightness|Adjust the backlight of the stadium scoreboard",
            "set the scoreboard brightness|adjust the scoreboard backlight|change scoreboard brightness",
            "change scoreboard brightness")),
    Intent("reserve_pitch", (_TEAM, _FIELD, _MINUTES),
           ("Бронирует поле для тренировки команды|Зарезервировать тренировочное время для команды на поле",
            "забронируй тренировку для команды|зарезервируй время для команды|назначь тренировку команды",
            "бронируй тренировку для команды"),
           ("Reserve a pitch for team practice|Book a training session for a team on a pitch",
            "book practice for team|reserve a session for team|schedule training for team",
            "book practice for team")),
    Intent("extend_practice", (_TEAM, _FIELD, _MINUTES),
           ("Продлевает занятие команды на поле|Добавить время к тренировке команды",
            "продли тренировку команды|увеличь время занятия команды|продли занятие команды",
            "продлевай тренировку команды"),
           ("Extend team practice on a pitch|Add time to a training session for a team",
            "extend practice for team|extend the training session for team|lengthen practice for team",
            "extend practice for team")),
)

_INTRO = (
    "пожалуйста|слушай|сейчас|ладно|а теперь|хорошо|давай|тогда|если можно|теперь|будь добр|прошу",
    "please|hey|now|could you|and now|okay|can you|then|if possible|would you|could you please|kindly",
)
_TAIL = (
    "прямо сейчас|как можно скорее|если получится|без задержки",
    "right away|as soon as possible|when you can|without delay",
)


def _language(action, lang):
    return action.ru if lang == "ru" else action.en


def _schema(action, lang, rng):
    descriptions = _language(action, lang)[0].split("|")
    fields = list(action.fields)
    rng.shuffle(fields)
    props = {f.name: dict(type=f.kind, description=getattr(f, lang)) for f in fields}
    return dict(name=action.name, description=rng.choice(descriptions),
                parameters=dict(type="object", properties=props, required=list(props)))


def _catalogs(lang, actions, familiar, index, size, rng):
    # Keep one semantically adjacent rival in both catalogs, plus familiar
    # tools and additional novel options. Replacement is always a novel tool
    # so counting unfamiliar descriptions cannot reveal target availability.
    rival = index ^ 1
    rest = [i for i in range(len(actions)) if i not in (index, rival)]
    rng.shuffle(rest)
    replacement = _schema(actions[rest.pop()], lang, rng)
    novel = [index, rival] + rest[:min(6, size // 4 - 1)]
    tools = [_schema(actions[i], lang, rng) for i in novel]
    target = tools[0]
    tools.extend(rng.sample(familiar, size - len(tools)))
    rng.shuffle(tools)
    missing = tuple(replacement if t is target else t for t in tools)
    return tuple(tools), missing


def _utterance(action, lang, i, offset):
    """Emit labels only after an entire field has been spoken."""
    col = int(lang == "en")
    _, imperatives, prohibition = _language(action, lang)
    variants = imperatives.split("|")
    verb = (i + offset) % len(variants)
    head = variants[verb]
    intro = _INTRO[col].split("|")[i % 12]
    tail = _TAIL[col].split("|")[(i + offset) % 4]
    no = {"status": "no_call"}
    args = {}

    def label():
        status = "call" if len(args) == len(action.fields) else "incomplete"
        return dict(status=status, tool=action.name, arguments=args.copy())

    def span(field, n):
        # Vary values independently of e.g. the four on/off verb forms.
        phase = i // 4 if len(variants) == 4 else 0
        item = field.values[(offset + n + phase) % len(field.values)]
        value = item[2]
        args[field.name] = value[col] if isinstance(value, tuple) else value
        return item[col]

    spoken = []
    for field in action.fields:
        if field.kind == "boolean":
            args[field.name] = verb < 2
        else:
            spoken.append(field)
    initial = label()
    parts, labels = [], []
    for j, field in enumerate(spoken):
        parts.append(span(field, i + 2 * j))
        labels.append(label())
    complete = label()
    details = " ".join(parts)
    if i >= 14:
        negator = (("не", "пожалуйста не"), ("do not", "please do not"))[col][i - 14]
        return (negator, prohibition, details or tail), (no, no, no), "negated"
    if i >= 12:
        cancel = (("стоп передумал", "нет ничего не делай"), ("wait cancel that", "actually never mind"))[col][i - 12]
        if not parts:
            return (intro, head, cancel), (no, complete, no), "cancel"
        return (head, details, cancel), (initial, complete, no), "cancel"
    if i >= 9 and parts:
        cue = (("нет лучше", "ой точнее", "погоди лучше"), ("no actually", "sorry i meant", "wait rather"))[col][i - 9]
        correction = span(spoken[-1], i + 2 * (len(parts) - 1) + 1)
        return (head, details, cue + " " + correction), (initial, complete, label()), "correct"
    if not parts:
        return (intro, head, tail), (no, complete, complete), "plain"
    if len(parts) == 1:
        return (intro, head, details), (no, initial, complete), "plain"
    start = head if i % 2 == 0 else intro + " " + head
    return (start, parts[0], " ".join(parts[1:])), (initial, labels[0], complete), "plain"


def samples(lang):
    """Return twelve positive pairs and four explicit negatives per tool.

    Adjacent positive/absent cases stay paired after the group-level shuffle.
    Each part has its own action pool and seed; the two languages use matching
    semantic scenarios and tool orders. No examples are selected by model score.
    """
    if lang not in LANGUAGES:
        raise ValueError(lang)
    old = catalog(lang)
    familiar = [old[name] for name, *_ in KNOWN]
    result = {}
    for split, actions in (("calibration", _CALIBRATION), ("challenge", _CHALLENGE), ("blind", _BLIND)):
        rng = random.Random("holdout4/" + split)
        groups = []
        for index, action in enumerate(actions):
            for i in range(16):
                chunks, labels, kind = _utterance(action, lang, i, index)
                if i % 4 == 0:
                    sizes = rng.sample((4, 8, 16, 32), 4)
                size = sizes[i % 4]
                present, absent = _catalogs(lang, actions, familiar, index, size, rng)
                group = [Case(chunks, present, labels, kind)]
                if labels[-1]["status"] == "call":
                    group.append(Case(chunks, absent, ({"status": "no_call"},) * 3, "absent"))
                groups.append(group)
        rng.shuffle(groups)
        result[split] = [c for group in groups for c in group]
    return result
