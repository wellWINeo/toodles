"""Schema-conditioned, bilingual commands with disjoint held-out tool pools."""
from dataclasses import dataclass
import random

from .data import LANGUAGES, LENGTH, ROOMS, ROOM_WORDS, words


@dataclass(frozen=True)
class Case:
    chunks: tuple[str, str, str]
    tools: tuple[dict, ...]
    labels: tuple[dict, dict, dict]
    kind: str

    @property
    def text(self):
        return " ".join(self.chunks)


# All templates consume named slots in order. A switch is spoken in the verb.
# Alternate verbs are surface forms of one action, not separate tools.
KNOWN = (
    ("set_timer", "seconds", "поставь таймер|запусти таймер|установи таймер", "set a timer|start a timer|set the timer"),
    ("set_volume", "percent", "установи громкость|поставь громкость|выставь громкость", "set the volume|change the volume|set volume"),
    ("set_light", "room on", "@ свет|@ освещение", "@ the light|@ the lights"),
    ("set_brightness", "room percent", "установи яркость|поставь яркость", "set brightness|change the brightness"),
    ("set_color", "room color", "измени цвет лампы|поставь цвет света", "change the light color|set the lamp color"),
    ("set_socket", "room on", "@ розетку|@ питание розетки", "@ the socket|@ the outlet"),
    ("set_tv", "room on", "@ телевизор|@ тв", "@ the tv|@ the television"),
    ("set_camera", "room on", "@ камеру|@ видеокамеру", "@ the camera|@ the video camera"),
    ("set_speaker", "room on", "@ колонку|@ динамик", "@ the speaker|@ the loudspeaker"),
    ("set_radio", "room on", "@ радио|@ радиоприемник", "@ the radio|@ the radio receiver"),
    ("start_cleaning", "room minutes", "запусти уборку|начни уборку", "start cleaning|run the vacuum"),
    ("record_video", "room seconds", "запиши видео|начни видеозапись", "record video|start recording video"),
    ("play_music", "genre minutes", "включи музыку|поставь музыку", "play music|start playing music"),
    ("play_track", "title", "включи песню|поставь трек", "play the song|start the track"),
    ("play_album", "title", "включи альбом|поставь альбом", "play the album|start the album"),
    ("play_channel", "channel", "включи канал|переключи на канал", "play channel|switch to channel"),
    ("pause_playback", "", "приостанови музыку|поставь музыку на паузу", "pause the music|pause playback"),
    ("next_track", "", "включи следующую песню|переключи на следующий трек", "play the next song|skip to the next track"),
    ("seek_forward", "seconds", "перемотай вперед|промотай вперед", "skip ahead|seek forward"),
    ("seek_backward", "seconds", "перемотай назад|отмотай назад", "skip back|seek backward"),
    ("start_focus", "minutes", "запусти режим фокуса|включи режим концентрации", "start focus mode|enable focus mode"),
    ("start_break", "minutes", "начни перерыв|запусти перерыв", "start a break|take a break"),
    ("start_workout", "minutes", "начни тренировку|запусти тренировку", "start a workout|begin a workout"),
    ("stop_timer", "", "останови таймер|отмени таймер", "stop the timer|cancel the timer"),
    ("check_timer", "", "проверь таймер|покажи остаток времени", "check the timer|show the remaining time"),
    ("add_timer_time", "seconds", "продли таймер|увеличь время таймера", "extend the timer|increase the timer"),
    ("send_message", "contact text", "отправь сообщение|пошли сообщение", "send a message|send a text"),
    ("call_contact", "contact", "позвони контакту|набери контакт", "call contact|dial contact"),
    ("send_photo", "contact", "отправь фото контакту|перешли снимок контакту", "send photo to contact|forward photo to contact"),
    ("create_note", "title text", "создай заметку|запиши заметку", "create a note|write a note"),
    ("delete_note", "title", "удали заметку|сотри заметку", "delete the note|erase the note"),
    ("find_note", "title", "найди заметку|покажи заметку", "find the note|show the note"),
    ("create_list", "title", "создай список|заведи список", "create a list|make a list"),
    ("delete_list", "title", "удали список|сотри список", "delete the list|erase the list"),
    ("add_item", "title item count", "добавь в список|запиши в список", "add to list|put on list"),
    ("remove_item", "title item", "удали из списка|убери из списка", "remove from list|delete from list"),
    ("open_app", "app", "открой приложение|запусти приложение", "open app|launch app"),
    ("close_app", "app", "закрой приложение|останови приложение", "close app|quit app"),
    ("install_app", "app", "установи приложение|скачай приложение", "install app|download app"),
    ("search_web", "topic", "найди в интернете|поищи в сети", "search the web for|look up"),
    ("set_limit", "app minutes", "поставь лимит для приложения|установи ограничение для приложения", "set a limit for app|limit usage of app"),
    ("start_scene", "room color minutes", "запусти световую сцену|включи световую сцену", "start a light scene|run a lighting scene"),
    ("schedule_video", "room channel minutes", "запланируй показ|запланируй трансляцию", "schedule a screening|schedule a broadcast"),
    ("check_battery", "", "проверь заряд батареи|покажи заряд аккумулятора", "check battery level|show battery charge"),
)

UNSEEN = (
    ("set_projector", "room on", "@ проектор|@ видеопроектор", "@ the projector|@ the video projector"),
    ("set_microphone", "room on", "@ микрофон|@ настольный микрофон", "@ the microphone|@ the desk microphone"),
    ("play_podcast", "title", "включи подкаст|поставь подкаст", "play the podcast|start the podcast"),
    ("share_note", "title contact", "перешли заметку|отправь заметку", "forward the note|send the note"),
    ("rename_list", "title new_title", "переименуй список|измени название списка", "rename list|change the name of list"),
    ("update_app", "app", "обнови приложение|установи обновление для приложения", "update app|upgrade app"),
    ("start_meditation", "minutes", "запусти медитацию|начни медитацию", "start meditation|begin meditating"),
    ("record_audio", "room seconds", "запиши звук|начни аудиозапись", "record audio|start recording sound"),
)

DOMAINS = (
    ("set_temperature", "room degrees", "выставь температуру|установи температуру", "set temperature|change the temperature"),
    ("set_humidity", "room percent", "выставь влажность|установи влажность", "set humidity|change humidity"),
    ("set_heating", "room on", "@ отопление|@ обогрев", "@ the heating|@ the heater"),
    ("set_cooling", "room on", "@ охлаждение|@ кондиционер", "@ the cooling|@ the air conditioner"),
    ("find_flights", "origin destination", "найди авиабилеты|покажи авиабилеты", "find flights|show air tickets"),
    ("book_train", "origin destination count", "забронируй билеты на поезд|закажи билеты на поезд", "book train tickets|reserve train tickets"),
    ("find_bus", "origin destination", "найди билеты на автобус|покажи билеты на автобус", "find bus tickets|show bus tickets"),
    ("cancel_booking", "number", "отмени бронь номер|сними бронь номер", "cancel reservation number|cancel booking number"),
)

FIELDS = {
    "seconds": ("integer", "длительность в секундах", "duration in seconds"),
    "minutes": ("integer", "длительность в минутах", "duration in minutes"),
    "percent": ("integer", "уровень в процентах", "level in percent"),
    "channel": ("integer", "номер канала", "channel number"),
    "count": ("integer", "количество", "quantity"),
    "degrees": ("integer", "температура в градусах", "temperature in degrees"),
    "number": ("integer", "номер брони", "reservation number"),
    "on": ("boolean", "включить или выключить", "turn on or off"),
    "room": ("string", "комната", "room"),
    "color": ("string", "цвет", "color"),
    "title": ("string", "название", "title"),
    "new_title": ("string", "новое название", "new title"),
    "genre": ("string", "жанр", "genre"),
    "text": ("string", "текст", "text"),
    "item": ("string", "товар", "item"),
    "contact": ("string", "имя контакта", "contact name"),
    "app": ("string", "название приложения", "app name"),
    "topic": ("string", "тема поиска", "search topic"),
    "origin": ("string", "город отправления", "departure city"),
    "destination": ("string", "город прибытия", "arrival city"),
}


def catalog(lang):
    if lang not in LANGUAGES:
        raise ValueError(lang)
    index = 1 if lang == "ru" else 2
    tools = {}
    for name, slots, ru, en in KNOWN + UNSEEN + DOMAINS:
        desc = (ru if lang == "ru" else en).split("|")[0].replace("@", FIELDS["on"][index])
        props = {k: {"type": FIELDS[k][0], "description": FIELDS[k][index]} for k in slots.split()}
        tools[name] = dict(name=name, description=desc,
                           parameters=dict(type="object", properties=props, required=list(props)))
    return tools


LEXICON = {
    "title": ("весна волна рассвет тишина утро дождь вечер лето осень город ритм маяк",
              "spring wave dawn silence morning rain evening summer autumn city rhythm beacon"),
    "color": ("красный белый синий зеленый желтый розовый фиолетовый", "red white blue green yellow pink purple"),
    "genre": ("рок поп джаз блюз рэп техно диско фолк", "rock pop jazz blues rap techno disco folk"),
    "text": ("привет пока спасибо встреча заказ работа покупки обед спорт завтра",
             "hello bye thanks meeting order work errands lunch sports tomorrow"),
    "contact": ("иван анна олег вика егор вера саша алекс ли оля никита миша",
                "john alice chris sam bob mary jane alex lee anna kim josh"),
    "item": ("сок сыр чай кофе хлеб вода рис молоко масло соль сахар перец",
             "juice cheese tea coffee bread water rice milk butter salt sugar pepper"),
    "app": ("почта карты камера часы музыка новости погода фото банк браузер радио календарь",
            "mail maps camera clock music news weather photos bank browser radio calendar"),
    "topic": ("космос лес океан природа наука спорт кино книги музыка птицы футбол роботы",
              "space forest ocean nature science sports movies books music birds football robots"),
    "city": ("сочи тбилиси батуми баку осло токио бордо дели хельсинки чикаго",
             "london paris boston rome oslo tokyo madrid delhi berlin chicago"),
}


def _argument(lang, rng, key, exclude=None):
    """Render one complete argument. Return normalized value and spoken span."""
    ru = lang == "ru"
    if key == "room":
        idx = rng.choice([i for i in range(1, len(ROOMS)) if ROOMS[i] != exclude])
        return ROOMS[idx], ROOM_WORDS[lang][idx]
    if FIELDS[key][0] == "string":
        lookup = {"new_title": "title", "origin": "city", "destination": "city"}.get(key, key)
        value = rng.choice([v for v in LEXICON[lookup][int(not ru)].split() if v != exclude])
        prefix = {
            "origin": ("из ", "from "), "destination": ("в ", "to "), "new_title": ("в ", "to "),
            "text": ("текст ", "saying "), "color": ("на ", "to "),
        }.get(key, ("", ""))[int(not ru)]
        return value, prefix + value
    duration = key in ("seconds", "minutes")
    minutes = key == "minutes" or (key == "seconds" and rng.random() < 0.5)
    scale = 60 if key == "seconds" and minutes else 1
    bounds = {"degrees": (15, 30), "number": (11, 999), "percent": (1, 100),
              "channel": (1, 99), "count": (1, 10)}
    lo, hi = bounds.get(key, (1, 60))
    use_words = lo == 1 and rng.random() < 0.45
    options = list(range(1, 11)) if use_words else list(range(lo, hi + 1))
    n = rng.choice([x for x in options if scale * x != exclude])
    num = str(n)
    if use_words:
        if ru:
            first = "одну две" if duration else "один два"
            num = (first + " три четыре пять шесть семь восемь девять десять").split()[n - 1]
        else:
            num = "one two three four five six seven eight nine ten".split()[n - 1]
    form = 2 if 11 <= n % 100 <= 14 else 0 if n % 10 == 1 else 1 if n % 10 in (2, 3, 4) else 2
    if duration:
        if ru:
            unit = ("минуту минуты минут" if minutes else "секунду секунды секунд").split()[form]
        else:
            unit = ("minute" if minutes else "second") + ("s" if n != 1 else "")
        phrase = ("на " if ru else "for ") + num + " " + unit
    elif key in ("percent", "degrees"):
        if ru:
            unit = ("процент процента процентов" if key == "percent" else "градус градуса градусов").split()[form]
        else:
            unit = "percent" if key == "percent" else "degrees"
        phrase = ("на " if ru else "to ") + num + " " + unit
    elif key == "count":
        phrase = ("количество " if ru else "quantity ") + num
    else:
        phrase = num
    return n * scale, phrase


def _label(tool, args):
    if tool is None:
        return {"status": "no_call"}
    status = "call" if set(tool["parameters"]["required"]) == args.keys() else "incomplete"
    return {"status": status, "tool": tool["name"], "arguments": dict(args)}


def _sample(lang, rng, row, tool, kind):
    ru = lang == "ru"

    def pick(russian, english):
        return rng.choice((russian if ru else english).split("|"))

    intro = pick("пожалуйста|давай|сейчас|срочно|сразу|ладно|хорошо|тогда|слушай|теперь|а теперь|прямо сейчас",
                 "please|could you|can you|would you|okay|now|hey|all right|then|please just|could you please|just")
    tail = pick("если можно|если получится|как можно скорее|по возможности|если можешь|если не трудно",
                "if possible|if you can|as soon as possible|when you can|if you would|if you please")
    name, slots, russian, english = row
    args = {}
    head = pick(russian, english)
    if "on" in slots.split():
        args["on"] = rng.choice((True, False))
        verb = pick("включи", "turn on|switch on") if args["on"] else pick("выключи", "turn off|switch off")
        head = head.replace("@", verb)
    parts = [head]
    labels = [_label(tool, args)]
    for key in slots.split():
        if key == "on":
            continue
        exclude = args.get({"destination": "origin", "new_title": "title"}.get(key))
        value, span = _argument(lang, rng, key, exclude)
        if key == "contact" and name in ("share_note", "send_message"):
            span = ("контакту " if ru else "to ") + span
        if key == "channel" and name == "schedule_video":
            span = ("канал " if ru else "channel ") + span
        if key == "genre":
            span = ("жанр " if ru else "genre ") + span
        args[key] = value
        parts.append(span)
        labels.append(_label(tool, args))
    if kind == "correct":
        key = slots.split()[-1]
        if key == "on":
            key = "room"
        value, span = _argument(lang, rng, key, args[key])
        if key == "destination" and value == args["origin"]:
            return None
        if key == "new_title" and value == args["title"]:
            return None
        args[key] = value
        marker = pick("нет|лучше|ой нет|хотя нет|точнее|погоди", "no|actually|sorry|wait|no actually|i meant")
        parts.append(marker + " " + span)
        labels.append(_label(tool, args))
    elif kind == "cancel":
        parts.append(pick("нет отмени|отмена|ой не надо|ничего не делай|забудь|оставь как было",
                          "cancel that|cancel|never mind|forget it|leave it alone|ignore that"))
        labels.append(_label(None, {}))
    if len(parts) < 3 and (not slots or rng.random() < 0.65):
        parts.insert(0, intro)
        labels.insert(0, _label(None, {}))
    elif rng.random() < 0.7:
        parts[0] = intro + " " + parts[0]
    if len(parts) < 3:
        parts.append(tail)
        labels.append(labels[-1])
    if len(parts) > 3:
        parts = [parts[0], " ".join(parts[1:-1]), parts[-1]]
        labels = [labels[0], labels[-2], labels[-1]]
    return tuple(parts), tuple(labels)


def dataset(lang):
    """Cases are unique by normalized text, even across catalog permutations."""
    tools = catalog(lang)
    rng = random.Random(3701 if lang == "ru" else 3702)
    reserved = "поставь таймер на пять минут" if lang == "ru" else "set a timer for five minutes"
    seen = set()
    splits = {}
    for split, size, targets in (("train", 6144, KNOWN), ("dev", 128, KNOWN), ("test", 384, KNOWN),
                                 ("unseen", 256, UNSEEN), ("domains", 256, DOMAINS)):
        pool = KNOWN if targets is KNOWN else KNOWN + targets
        cases = []
        # Interleave requests with and without a matching tool before deduplication.
        absent_rows = set(rng.sample(range(size), round(size / 5)))
        for _ in range(size * 30):
            row = rng.choice(targets)
            name, slots = row[:2]
            absent = len(cases) in absent_rows
            operation = rng.choices(("plain", "correct", "cancel"), (65, 24 if slots else 0, 0 if absent else 11))[0]
            sample = _sample(lang, rng, row, None if absent else tools[name], operation)
            if sample is None:
                continue
            chunks, labels = sample
            key = tuple(words(" ".join(chunks)))
            if key in seen or len(key) > LENGTH or reserved in " ".join(key):
                continue
            seen.add(key)
            count = rng.randint(1, 32)
            names = rng.sample([r[0] for r in pool if r[0] != name], count - int(not absent))
            if not absent:
                names.append(name)
            rng.shuffle(names)
            cases.append(Case(chunks, tuple(tools[n] for n in names), labels, "absent" if absent else operation))
            if len(cases) == size:
                break
        if len(cases) != size:
            raise RuntimeError(f"Too few distinct utterances in {lang} {split}")
        rng.shuffle(cases)
        splits[split] = cases
    return splits
