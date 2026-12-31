"""Independent training-only grammar for extracting arguments from a single schema."""
import random
from typing import NamedTuple

from .corpus3 import Case
from .data import LENGTH, words


# Role descriptions are independent of whether the value is corrected or reordered.
FIELDS = {
    "room": ("string", "комната|помещение устройства|название комнаты",
             "room|device location|room name"),
    "on": ("boolean", "включить или выключить|свет включен|включенное состояние",
           "on or off|light is on|power enabled"),
    "opened": ("boolean", "открыть или закрыть|открыто|оставить открытым",
               "open or close|is open|leave open"),
    "channel": ("integer", "номер канала|индекс дорожки|номер аудиоканала",
                "channel number|track index|audio channel id"),
    "seconds": ("integer", "длительность в секундах|число секунд|время в секундах",
                "duration in seconds|number of seconds|time in seconds"),
    "percent": ("integer", "громкость в процентах|процент громкости|уровень от нуля до ста",
                "volume in percent|volume percentage|level from zero to one hundred"),
    "title": ("string", "название файла|имя документа|название",
              "file name|document title|name"),
    "source": ("string", "исходная папка|откуда копировать|каталог источник",
               "source folder|copy from|origin directory"),
    "destination": ("string", "целевая папка|куда копировать|каталог назначения",
                    "target folder|copy to|destination directory"),
    "old": ("string", "старое имя|исходное название|текущее имя файла",
            "old name|original title|current file name"),
    "new": ("string", "новое имя|желаемое название|новое имя файла",
            "new name|replacement title|new file name"),
    "folder": ("string", "имя папки|каталог файла|название папки",
               "folder name|containing directory|parent folder"),
}

# Relative frequency, localized tool descriptions and required arguments.
TOOLS = {
    "illumination": (15, "управлять светом в комнате|включить или погасить свет",
                    "control room lighting|switch the lights on or off", "room on"),
    "blinds": (7, "управлять жалюзи|открыть или закрыть шторы в комнате",
               "control the blinds|open or close the curtains in a room", "room opened"),
    "garage": (3, "открыть или закрыть гараж|управлять воротами",
               "open or close the garage|control the garage door", "opened"),
    "countdown": (12, "запустить таймер|установить обратный отсчет",
                  "start a timer|set a countdown", "seconds"),
    "speaker": (9, "установить громкость|изменить уровень звука",
                "set volume|change sound level", "percent"),
    "sample_channel": (8, "записать канал на время|запустить запись дорожки",
                       "record a channel for a duration|capture audio from a track", "channel seconds"),
    "mix_channel": (8, "изменить громкость канала|установить уровень дорожки",
                    "change channel volume|set a track level", "channel percent"),
    "preview": (5, "воспроизвести файл на время|прослушать фрагмент документа",
                "play a file for a duration|preview part of a recording", "title seconds"),
    "read_file": (4, "прочитать документ|показать файл",
                  "read a document|show a file", "title"),
    "rename_file": (6, "переименовать файл|изменить название документа",
                    "rename a file|change the document title", "old new"),
    "rename_in_folder": (6, "переименовать файл внутри папки|изменить имя документа в каталоге",
                         "rename a file in a folder|change a document title in a directory", "folder old new"),
    "copy_folder": (6, "скопировать содержимое папки|перенести данные между каталогами",
                    "copy folder contents|transfer data between directories", "source destination"),
    "copy_file": (8, "скопировать файл между папками|перенести документ в другой каталог",
                  "copy a file between folders|transfer a document to a directory", "source destination title"),
    "test_print": (3, "напечатать тестовую страницу|проверить принтер",
                   "print a test page|check the printer", ""),
}

NAMES = ("атлас ирис берег сосна гранит компас парус шахматы гавань искра спутник аккорд скрипка "
         "лист фокус обзор дельта схрон якорь план таблица эскиз букет альфа мост узор жемчуг",
         "atlas iris shore pine granite compass sail chess harbor spark satellite chord violin "
         "leaf focus brief delta vault anchor plan table sketch bouquet alpha bridge pattern pearl")
ROOMS = {
    "kitchen": ("на кухне", "in the kitchen"),
    "office": ("в кабинете", "in the office"),
    "bedroom": ("в спальне", "in the bedroom"),
    "hall": ("в коридоре", "in the hall"),
}
SMALL = ("ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать "
         "тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать",
         "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
         "fifteen sixteen seventeen eighteen nineteen")
TENS = ("ноль десять двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто",
        "zero ten twenty thirty forty fifty sixty seventy eighty ninety")


class Mention(NamedTuple):
    key: str
    phrase: str
    value: object
    correction: str
    revised: object


def _schema(name, index, rng):
    spec = TOOLS[name]
    description = rng.choice(spec[index + 1].split("|"))
    keys = spec[-1].split()
    rng.shuffle(keys)
    # Limit the number of schema embeddings in a training batch.
    variant = rng.randrange(3)
    props = {k: {"type": FIELDS[k][0], "description": FIELDS[k][index + 1].split("|")[variant]}
             for k in keys}
    return dict(name=name, description=description,
                parameters=dict(type="object", properties=props, required=keys))


def _number(n, index, feminine, rng):
    if rng.random() < 0.45:
        return str(n)
    if n == 100:
        return ("сто", "one hundred")[index]
    if n < 20:
        tail = n
        first = ""
    else:
        first = TENS[index].split()[n // 10]
        tail = n % 10
        if not tail:
            return first
    last = SMALL[index].split()[tail]
    if not index and feminine and tail in (1, 2):
        last = "одну" if tail == 1 else "две"
    return (first + " " + last).strip()


def _unit(n, unit, index):
    if index:
        return unit if n == 1 or unit == "percent" else unit + "s"
    forms = {"minute": ("минуту", "минуты", "минут"),
             "second": ("секунду", "секунды", "секунд"),
             "percent": ("процент", "процента", "процентов")}
    last = 0 if 11 <= n <= 14 else n % 10
    return forms[unit][0 if last == 1 else 1 if 2 <= last <= 4 else 2]


def _mentions(name, index, rng):
    """Return an action and ordered speech spans with two distinct value choices."""
    def pick(ru, en):
        return rng.choice((ru, en)[index].split("|"))

    if name == "test_print":
        return pick("распечатай пробную страницу|проверь печать|напечатай тестовую страницу|проверь принтер",
                    "print a test page|check my printer|run a print test|print a sample page"), []

    if name in ("illumination", "blinds", "garage"):
        if name == "illumination":
            key = "on"
            noun = pick("свет|лампу|освещение|люстру", "the light|the lamp|the lights|the ceiling light")
            yes = pick("зажги|включи", "turn on|switch on")
            no = pick("погаси|выключи|отключи", "turn off|switch off|shut off")
        else:
            key = "opened"
            noun = (pick("гараж|ворота гаража", "the garage door|the garage") if name == "garage"
                    else pick("шторы|жалюзи", "the curtains|the blinds"))
            yes = pick("открой", "open")
            no = pick("закрой", "close|shut")
        active = rng.choice((True, False))
        verb, opposite = (yes, no) if active else (no, yes)
        switch = Mention(key, verb + " " + noun, active, opposite + " " + noun, not active)
        if name == "garage":
            return "", [switch]
        a, b = rng.sample(list(ROOMS), 2)
        room = Mention("room", ROOMS[a][index], a, ROOMS[b][index], b)
        if rng.random() < .35:
            # The action comes after the location. The location alone is not a call.
            return "", [room, switch]
        return "", [switch, room]

    if name in ("speaker", "countdown", "sample_channel", "mix_channel", "preview"):
        percent = name in ("speaker", "mix_channel")
        amount = "percent" if percent else "seconds"
        # Separate the channel range from the other number and its scaled values.
        numbered = name in ("sample_channel", "mix_channel")
        pool = (list(range(17, 60)) + [65, 70, 75, 80, 90, 95, 100] if numbered
                else list(range(1, 21)) + [21, 22, 25, 30, 35, 40, 45, 50, 55, 60, 70, 75, 80, 90, 100])

        def quantity(n):
            unit = "percent" if percent else rng.choice(("minute", "second"))
            value = n * (60 if unit == "minute" else 1)
            prep = pick("на", "to" if percent else "for")
            text = _number(n, index, not percent, rng)
            return f"{prep} {text} {_unit(n, unit, index)}", value

        a, b = rng.sample(pool, 2)
        initial, value = quantity(a)
        revised, final = quantity(b)
        while value == final:
            revised, final = quantity(b)
        size = Mention(amount, initial, value, revised, final)
        if name == "speaker":
            return pick("поставь громкость|выставь уровень звука|измени громкость|настрой звук",
                        "set the volume|adjust the volume|set the sound level|change volume"), [size]
        if name == "countdown":
            return pick("заведи таймер|поставь таймер|начни отсчет|запусти таймер|выставь таймер",
                        "set a timer|start a timer|begin a countdown|set the timer"), [size]
        if numbered:
            a, b = rng.sample(range(1, 17), 2)
            counter = pick("номер", "number")
            prefix = (pick("канала|дорожки", "of channel|of track") if percent
                      else pick("канал|дорожку", "channel|track"))
            if rng.random() < .55:
                prefix += " " + counter
            other = Mention("channel", prefix + " " + _number(a, index, False, rng), a,
                            counter + " " + _number(b, index, False, rng), b)
            head = (pick("поставь громкость|измени уровень", "set the volume|adjust the level") if percent
                    else pick("запиши|сохрани", "record|capture"))
        else:
            a, b = rng.sample(NAMES[index].split(), 2)
            other = Mention("title", pick("файл|документ", "file|the file") + " " + a, a, b, b)
            head = pick("проиграй|включи|поставь", "play|preview")
        if numbered and not percent and rng.random() < .35:
            if index:
                other = other._replace(phrase="from " + other.phrase)
            return head, [size, other]
        return head, [other, size]

    names = iter(rng.sample(NAMES[index].split(), 6))

    def text(key, ru, en):
        a, b = next(names), next(names)
        prefix = pick(ru, en)
        return Mention(key, prefix + " " + a, a, prefix + " " + b, b)

    if name == "read_file":
        return pick("прочти|покажи|открой", "read|show|display"), [
            text("title", "файл|документ", "the file|document")]
    if name in ("rename_file", "rename_in_folder"):
        if rng.random() < .35:
            head = pick("присвой|дай", "give|assign")
            spans = [text("new", "имя|новое имя", "the name|the new name"),
                     text("old", "файлу|документу", "to file|to document")]
        else:
            head = pick("переименуй", "rename")
            spans = [text("old", "файл|документ", "the file|document"), text("new", "в", "to")]
        if name == "rename_in_folder":
            spans.insert(rng.choice((0, 2)), text("folder", "в папке|в каталоге", "in folder|inside directory"))
        return head, spans

    spans = [text("source", "из папки|из каталога", "from folder|from directory"),
             text("destination", "в папку|в каталог", "to folder|into directory")]
    if name == "copy_file":
        spans.append(text("title", "файл|документ", "the file|document"))
    rng.shuffle(spans)
    head = (pick("скопируй|перенеси", "copy|transfer") if name == "copy_file"
            else pick("скопируй все|перенеси данные", "copy everything|transfer data"))
    return head, spans


def _sample(name, index, rng):
    tool = _schema(name, index, rng)
    head, fields = _mentions(name, index, rng)
    args = {}
    none = {"status": "no_call"}

    def pick(ru, en):
        return rng.choice((ru, en)[index].split("|"))

    def snapshot():
        complete = len(args) == len(tool["parameters"]["required"])
        return dict(tool=name, arguments=args.copy(), status="call" if complete else "incomplete")

    # Each span carries the annotation available at its end. Never project later
    # values or correction targets onto an earlier prefix.
    spans = [(head, snapshot())] if head else []
    for field in fields:
        args[field.key] = field.value
        location_only = not spans and field.key == "room"
        spans.append((field.phrase, none if location_only else snapshot()))

    p = rng.random()
    kind = "cancel" if p < .035 else "correct" if fields and p < .36 else "plain"
    minimum = 3 if kind == "plain" else 2
    if len(spans) == 1 or rng.random() < .32:
        intro = pick("давай|сейчас|слушай|а теперь|сразу|тогда|если можно|эй|быстро|пожалуй",
                     "now|hey|could you|would you|okay|then|right now|can you|next|just")
        spans.insert(0, (intro, none))
    if kind == "plain" and (len(spans) < minimum or rng.random() < .24):
        tail = pick("пожалуйста|прямо сейчас|как можно скорее|если получится|сразу же|для меня",
                    "please|right away|as soon as possible|for me|if you can|at once")
        spans.append((tail, snapshot()))

    if kind == "plain":
        cuts = sorted(rng.sample(range(1, len(spans)), 2))
    else:
        # The second draft already includes the original complete call.
        cuts = [rng.randrange(1, len(spans)), len(spans)]
        if kind == "cancel":
            tail = pick("нет отмени|стоп отмени|ой не надо|погоди отмена",
                        "cancel that|no never mind|wait cancel|actually forget it")
            spans.append((tail, none))
        else:
            marker = pick("нет|точнее|ой нет|лучше|погоди лучше|я имел в виду",
                          "actually|sorry|no|wait|i meant|no make that|on second thought")
            last = fields[-1]
            args[last.key] = last.revised
            spans.append((marker + " " + last.correction, snapshot()))

    ends = [*cuts, len(spans)]
    chunks = tuple(" ".join(text for text, _ in spans[a:b]) for a, b in zip([0, *cuts], ends))
    labels = tuple(spans[i - 1][1] for i in ends)
    return Case(chunks, (tool,), labels, kind)


def extra(lang, n=4096, seed=146) -> list[Case]:
    """Generate distinct normalized utterances using only this local grammar."""
    if lang not in ("ru", "en") or not isinstance(n, int) or n < 0:
        raise ValueError("Expected ru or en and a nonnegative sample count")
    index = int(lang == "en")
    rng = random.Random(seed)
    names = list(TOOLS)
    weights = [TOOLS[k][0] for k in names]
    seen, cases = set(), []
    for _ in range(10 * n):
        case = _sample(rng.choices(names, weights=weights)[0], index, rng)
        key = tuple(words(case.text))
        if key in seen or len(key) > LENGTH:
            continue
        seen.add(key)
        cases.append(case)
        if len(cases) == n:
            break
    if len(cases) != n:
        raise ValueError(f"Only {len(cases)} distinct commands found")
    return cases

