"""Paired, hand-written queries for new tools. No model or example index needed."""
import random


_CHAT = ("chat", "string", "Название чата", "Chat name")
_LIMIT = ("percent", "integer", "Предельный заряд в процентах", "Charge limit in percent")
_CLIP = ("clip", "string", "Имя аудиоклипа", "Audio clip name")
_LENGTH = ("seconds", "integer", "Длительность перехода в секундах", "Fade duration in seconds")
_SLIDE = ("slide", "integer", "Номер слайда", "Slide number")

# Consecutive entries are rivals. Every operation applies to one object.
_TOOLS = (
    ("undo_edit", "Отменить последнее изменение фотографии", "Undo the last photo edit", ()),
    ("redo_edit", "Вернуть последнее отменённое изменение фотографии", "Redo the last undone photo edit", ()),
    ("pause_dishwasher", "Приостановить текущую программу посудомойки", "Pause the current dishwasher cycle", ()),
    ("resume_dishwasher", "Продолжить прерванную программу посудомойки", "Resume the paused dishwasher cycle", ()),
    ("pin_chat", "Закрепить чат по названию вверху списка", "Pin a named chat to the top of the list", (_CHAT,)),
    ("unpin_chat", "Открепить чат по названию", "Unpin a named chat from the list", (_CHAT,)),
    ("limit_phone_charge", "Задать предел зарядки телефона", "Set the phone charging limit", (_LIMIT,)),
    ("limit_laptop_charge", "Задать предел зарядки ноутбука", "Set the laptop charging limit", (_LIMIT,)),
    ("hide_slide", "Скрыть слайд при показе презентации", "Hide a slide during the presentation", (_SLIDE,)),
    ("duplicate_slide", "Создать копию слайда в презентации", "Duplicate a slide in the presentation", (_SLIDE,)),
    ("fade_in", "Задать плавное нарастание звука в начале аудиоклипа", "Fade in the start of an audio clip", (_CLIP, _LENGTH)),
    ("fade_out", "Задать плавное затухание звука в конце аудиоклипа", "Fade out the end of an audio clip", (_CLIP, _LENGTH)),
)


def catalog(lang):
    """The public schemas, sealed before writing the utterances."""
    if lang not in ("ru", "en"):
        raise ValueError(lang)
    result = []
    for name, ru, en, fields in _TOOLS:
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        result.append(dict(name=name, description=ru if lang == "ru" else en,
                           parameters=dict(type="object", properties=props, required=list(props))))
    return result


# Each row contains an utterance in each language and its positional values.
# Integers are language-independent. A tuple holds (Russian copy, English copy).
# The first eight requests ask for a supported action. The next four ask for
# something close but unsupported, followed by cancellation and prohibition.
_QUERIES = {
    "undo_edit": (
        ("верни фото к виду до последнего изменения", "take the photo back to how it looked one edit ago"),
        ("откати последнюю правку снимка", "roll back the latest change to the picture"),
        ("убери с фотографии только что внесённое изменение", "remove the edit I just made to this photo"),
        ("в фоторедакторе вернись на шаг назад", "go back one step in the photo editor"),
        ("отмени моё последнее действие с фотографией", "undo my last action on this image"),
        ("это последнее исправление на снимке надо убрать", "get rid of that last adjustment to the photo"),
        ("хочу вернуть предыдущую версию фото на один шаг назад", "bring back the previous version of the photo by undoing one step"),
        ("сделай отмену на один шаг в редакторе снимков", "step back once in the picture editor"),
        ("откати сразу три правки на фото", "undo the last three edits to the photo"),
        ("покажи как выглядел снимок до последнего изменения", "preview the photo before the last change"),
        ("отмени последнюю правку видео", "undo the last edit to the video"),
        ("сбрось все изменения на фотографии", "revert every edit on this photo"),
        ("откати правку фотографии нет ничего не делай", "undo the recent photo edit wait never mind"),
        ("не отменяй последнюю правку фотографии", "do not undo the last change to the photo"),
    ),
    "redo_edit": (
        ("снова примени к фото правку которую я только что отменил", "apply the edit I just undid on the photo again"),
        ("отмени последнюю отмену в редакторе фотографий", "reverse the last undo in the photo editor"),
        ("верни на снимок убранное последней отменой изменение", "put the most recently undone adjustment back on the picture"),
        ("повтори отменённую правку фотографии", "redo the change I undid on this photo"),
        ("в истории правок снимка пройди на один шаг вперёд", "go forward one step in the photo edit history"),
        ("на фото восстанови последнюю отменённую операцию", "restore my last undone operation on this image"),
        ("нажми повтор в фоторедакторе после отмены", "hit redo after that undo in the image editor"),
        ("я отменил изменение снимка и теперь хочу его вернуть", "I undid a photo edit and I want it back"),
        ("верни все отменённые правки фотографии", "redo all undone edits on the photo"),
        ("повтори отменённое изменение звуковой дорожки", "redo the undone change to the audio track"),
        ("верни два последних отменённых изменения снимка", "restore the last two undone changes to the photo"),
        ("какую отменённую правку можно вернуть на фото", "which undone edit can I restore on this photo"),
        ("верни отменённое изменение фото хотя нет отбой", "redo the photo edit actually cancel that"),
        ("не возвращай последнюю отменённую правку снимка", "do not bring back that undone picture edit"),
    ),
    "pause_dishwasher": (
        ("поставь мытьё посуды на паузу", "put the dishwashing cycle on pause"),
        ("ненадолго приостанови работу посудомоечной машины", "pause the dishwasher for a moment"),
        ("пусть посудомойка пока прервёт цикл", "have the dishwasher hold its cycle for now"),
        ("посуду пока перестань мыть без сброса программы", "stop washing the dishes for now without cancelling the program"),
        ("нужна пауза в работе посудомойки", "I need a break in the dishwasher cycle"),
        ("притормози посудомойку я хочу добавить тарелку", "pause the wash in the dishwasher so I can add a plate"),
        ("на посудомойке нажми кнопку паузы", "press the pause button on the dishwasher"),
        ("приостанови запущенную мойку посуды", "suspend the running dishwashing program"),
        ("прерви программу посудомойки окончательно и слей воду", "abort the dishwasher program and drain it"),
        ("поставь стиральную машину на паузу", "put the washing machine on pause"),
        ("поставь посудомойку на паузу через десять минут", "pause the dishwasher ten minutes from now"),
        ("посудомойка сейчас на паузе", "is the dishwasher paused right now"),
        ("поставь посудомойку на паузу нет оставь как было", "pause the dishwasher wait leave it alone"),
        ("не прерывай мытьё посуды", "do not pause the dishwashing cycle"),
    ),
    "resume_dishwasher": (
        ("сними посудомойку с паузы", "take the dishwasher off pause"),
        ("продолжай мыть посуду с места остановки", "pick up washing the dishes where you left off"),
        ("запусти дальше прерванный цикл посудомойки", "let the interrupted dishwasher cycle continue"),
        ("посудомоечная машина пусть домоет посуду после паузы", "let the dishwasher finish washing after the pause"),
        ("нажми продолжить на посудомойке", "press resume on the dishwasher"),
        ("возобнови мойку посуды", "resume washing the dishes"),
        ("в посудомойке продолжи ту же программу", "continue the same program in the dishwasher"),
        ("пауза закончилась пусть посудомойка снова работает", "the break is over get the dishwasher going again"),
        ("начни текущую программу посудомойки заново", "restart the dishwasher cycle from the beginning"),
        ("сними с паузы стиральную машину", "unpause the washing machine"),
        ("возобнови мойку посуды в полночь", "resume dishwashing at midnight"),
        ("когда посудомойка продолжит работу", "when will the dishwasher resume"),
        ("продолжи мойку посуды погоди я передумал", "resume dishwashing wait I changed my mind"),
        ("не снимай посудомойку с паузы", "do not unpause the dishwasher"),
    ),
    "pin_chat": (
        ("закрепи наверху чат туризм", "pin the hiking chat at the top", ("туризм", "hiking")),
        ("пусть чат школа всегда будет в начале списка", "keep the school chat at the top of my list", ("школа", "school")),
        ("добавь беседу дизайн в закреплённые", "add the design conversation to my pinned chats", ("дизайн", "design")),
        ("переписку ремонт прикрепи к верху списка", "stick the renovation conversation to the top of my chats", ("ремонт", "renovation")),
        ("в списке чатов закрепи афиша", "pin events in my chat list", ("афиша", "events")),
        ("сделай так чтобы чат орбита оставался сверху", "make the orbit chat stay at the top", ("орбита", "orbit")),
        ("в закрепы отправь разговор волейбол", "put the volleyball thread in my pinned conversations", ("волейбол", "volleyball")),
        ("поставь закреп на группу походы", "give the trails group chat a pin", ("походы", "trails")),
        ("закрепи последнее сообщение в чате туризм", "pin the last message inside the hiking chat"),
        ("закрепи чат школа только до завтра", "pin the school chat until tomorrow only"),
        ("покажи закреплённые беседы", "show me my pinned chats"),
        ("добавь чат дизайн в архив", "archive the design chat"),
        ("закрепи чат орбита нет отмени", "pin the orbit chat actually cancel that"),
        ("не закрепляй беседу ремонт", "do not pin the renovation chat"),
    ),
    "unpin_chat": (
        ("сними закреп с чата афиша", "remove the pin from the events chat", ("афиша", "events")),
        ("убери переписку хоккей из закреплённых", "take the hockey conversation out of pinned chats", ("хоккей", "hockey")),
        ("открепи беседу соседи", "unpin the neighbors conversation", ("соседи", "neighbors")),
        ("хватит держать чат билеты вверху списка", "stop keeping the tickets chat pinned at the top", ("билеты", "tickets")),
        ("пусть диалог книги больше не будет закреплён", "make sure the books thread is no longer pinned", ("книги", "books")),
        ("в списке чатов открепи школа", "unpin school from my chat list", ("школа", "school")),
        ("чату выпускники верни обычное место убрав закреп", "return the alumni chat to its normal spot by unpinning it", ("выпускники", "alumni")),
        ("из закрепов удали чат велоклуб", "drop the cycling chat from the pinned section", ("велоклуб", "cycling")),
        ("открепи сообщение в чате хоккей", "unpin a message in the hockey chat"),
        ("удали переписку соседи целиком", "delete the entire neighbors conversation"),
        ("сними закреп сразу со всех бесед", "remove pins from every chat at once"),
        ("открепи чат книги после выходных", "unpin the books chat after the weekend"),
        ("убери чат билеты из закрепов нет забудь", "unpin the tickets chat no forget it"),
        ("не открепляй диалог школа", "do not unpin the school conversation"),
    ),
    "limit_phone_charge": (
        ("ограничь заряд телефона до 82 процентов", "cap my phone charge at 82 percent", 82),
        ("установи максимум заряда телефона на девяносто процентов", "keep my phone from charging past ninety percent", 90),
        ("порог зарядки смартфона выставь на 75 процентов", "set the charging threshold on my smartphone to 75 percent", 75),
        ("хочу чтобы мобильник набирал максимум восемьдесят процентов заряда", "I want my mobile phone to charge to eighty percent at most", 80),
        ("пусть зарядка телефона отключается на отметке 68 процентов", "have the phone stop charging once it hits 68 percent", 68),
        ("для смартфона сделай максимум заряда 95 процентов", "make 95 percent the maximum charge for my smartphone", 95),
        ("телефону поставь лимит заряда в семьдесят процентов", "give my phone a charging limit of seventy percent", 70),
        ("замени верхнюю границу заряда телефона на 88 процентов", "change the upper battery limit on the phone to 88 percent", 88),
        ("какой предел зарядки сейчас стоит на телефоне", "what is the current charging limit on my phone"),
        ("снизь предел заряда телефона на пять процентов", "reduce the phone charging limit by five percent"),
        ("выставь предел зарядки планшета на 75 процентов", "cap my tablet charge at 75 percent"),
        ("при заряде телефона в 82 процента пришли уведомление", "notify me when the phone reaches 82 percent charge"),
        ("поставь предел зарядки телефона 80 процентов нет я передумал", "limit my phone charge to 80 percent wait I changed my mind"),
        ("не ограничивай заряд телефона до 70 процентов", "do not cap the phone charge at 70 percent"),
    ),
    "limit_laptop_charge": (
        ("ноутбук должен заряжаться только до 75 процентов", "have the laptop charge only up to 75 percent", 75),
        ("поставь ноутбуку потолок заряда в девяносто процентов", "set a ninety percent charge ceiling for my laptop", 90),
        ("сделай 85 процентов пределом зарядки ноутбука", "make 85 percent the charging limit on the laptop", 85),
        ("ограничь заряд аккумулятора ноутбука поставь максимум шестьдесят процентов", "cap the laptop battery at sixty percent charge", 60),
        ("измени лимит зарядки на ноутбуке до 82 процентов", "change my laptop charge cap to 82 percent", 82),
        ("выставь верхний порог заряда ноутбука в 68 процентов", "put the upper charging threshold on the laptop at 68 percent", 68),
        ("хочу чтобы ноутбук переставал заряжаться когда будет восемьдесят процентов", "I want the laptop to quit charging at eighty percent", 80),
        ("задай максимум для зарядки ноутбука 92 процента", "limit laptop charging to a maximum of 92 percent", 92),
        ("проверь лимит зарядки ноутбука", "check the charging cap on my laptop"),
        ("повысь лимит заряда ноутбука на 10 процентов", "raise the laptop charging limit by 10 percent"),
        ("включи уведомления о заряде ноутбука при 60 процентах", "send a notification when the laptop reaches 60 percent"),
        ("ограничь заряд ноутбука до 75 процентов только по будням", "limit laptop charge to 75 percent only on weekdays"),
        ("задать лимит заряда ноутбука 90 процентов погоди отбой", "cap laptop charge at 90 percent actually never mind"),
        ("не ставь ноутбуку лимит заряда в 85 процентов", "do not set a charging limit of 85 percent on the laptop"),
    ),
    "hide_slide": (
        ("скрой в презентации слайд номер 13", "hide slide number 13 in the presentation", 13),
        ("слайд семь не должен быть виден при показе", "slide seven should be hidden during the show", 7),
        ("убери слайд 24 из показа сохранив его в файле", "keep slide 24 in the file but skip it during the slideshow", 24),
        ("сделай невидимым слайд номер пять", "make slide number five invisible", 5),
        ("исключи из демонстрации слайд 16", "exclude slide 16 from the slideshow", 16),
        ("включи скрытие для слайда номер восемь", "turn on hiding for slide number eight", 8),
        ("в списке слайдов пометь номер 32 как скрытый", "mark number 32 as hidden in the slide list", 32),
        ("при показе пропускай слайд двенадцать", "skip slide twelve when presenting", 12),
        ("покажи скрытый слайд 13", "unhide slide 13"),
        ("полностью удали из презентации слайд восемь", "delete slide eight from the presentation entirely"),
        ("скрой только заголовок слайда 24", "hide only the title on slide 24"),
        ("сделай невидимыми слайды пять и семь", "hide both slide five and slide seven"),
        ("скрой слайд 16 нет отмени", "hide slide 16 wait cancel that"),
        ("не скрывай слайд номер 32", "do not hide slide number 32"),
    ),
    "duplicate_slide": (
        ("сделай копию слайда семь", "make a copy of slide seven", 7),
        ("нужен дубликат слайда номер 16", "I need a duplicate of slide number 16", 16),
        ("продублируй в презентации слайд десять", "duplicate slide ten in the presentation", 10),
        ("вставь в презентацию ещё один такой же слайд как номер 24", "insert another slide just like number 24 in this deck", 24),
        ("создай точный клон слайда номер три", "make an exact clone of slide number three", 3),
        ("добавь ещё одну копию слайда 13", "add another copy of slide 13", 13),
        ("для слайда 30 выбери команду дублировать", "use the duplicate command on slide 30", 30),
        ("хочу повторить слайд двенадцать сделай такой же", "I want to repeat slide twelve create an identical one", 12),
        ("скопируй слайд номер 30 в буфер обмена", "copy slide number 30 to the clipboard"),
        ("сделай три копии слайда десять", "make three copies of slide ten"),
        ("дублируй только таблицу со слайда 16", "duplicate just the table on slide 16"),
        ("создай копию слайда семь в другой презентации", "make a copy of slide seven in another presentation"),
        ("продублируй слайд три нет ничего не делай", "duplicate slide three no leave it alone"),
        ("не создавай копию слайда 24", "do not make a copy of slide 24"),
    ),
    "fade_in": (
        ("настрой плавное появление звука в клипе маяк на 4 секунды", "fade in the audio clip beacon over 4 seconds", ("маяк", "beacon"), 4),
        ("пусть запись волна начинается с трёх секунд нарастания громкости", "start the wave recording with a fade in lasting three seconds", ("волна", "wave"), 3),
        ("для аудио рассвет сделай плавный вход за 6 секунд", "give the sunrise audio a 6 second fade in", ("рассвет", "sunrise"), 6),
        ("в начале клипа ветер наращивай звук в течение пяти секунд", "ramp up the sound for five seconds at the start of the wind clip", ("ветер", "wind"), 5),
        ("добавь к звуку ручей нарастание длиной 2 секунды", "add a 2 second fade in to the brook sound", ("ручей", "brook"), 2),
        ("первые восемь секунд дорожки закат сделай плавно громче от тишины", "bring the sunset track up from silence over the first eight seconds", ("закат", "sunset"), 8),
        ("растяни вступительное нарастание звука в записи туман до 7 секунд", "set the opening fade in on the mist recording to 7 seconds", ("туман", "mist"), 7),
        ("клип осень должен плавно набрать громкость за десять секунд в начале", "the autumn clip should build up in volume for ten seconds at the beginning", ("осень", "autumn"), 10),
        ("удали нарастание звука в начале клипа маяк", "remove the fade in on the beacon clip"),
        ("добавь 4 секунды тишины перед аудиоклипом ветер", "insert 4 seconds of silence before the wind audio clip"),
        ("сделай плавное появление картинки в видео рассвет за 6 секунд", "fade in the picture of the sunrise video over 6 seconds"),
        ("сколько секунд длится нарастание громкости в записи туман", "how many seconds is the fade in on the mist recording"),
        ("добавь нарастание звука в клипе волна на 3 секунды нет отбой", "fade in the wave clip over 3 seconds wait never mind"),
        ("не добавляй плавный вход в клипе закат на 8 секунд", "do not fade in the sunset clip over 8 seconds"),
    ),
    "fade_out": (
        ("в конце записи осень плавно убавляй звук до тишины за 6 секунд", "bring the autumn recording down to silence over the last 6 seconds", ("осень", "autumn"), 6),
        ("сделай затухание звука в клипе ручей за четыре секунды", "fade out the brook clip over four seconds", ("ручей", "brook"), 4),
        ("для аудиоклипа ветер выставь длительность затухания в 8 секунд", "set the fade out length on the wind audio clip to 8 seconds", ("ветер", "wind"), 8),
        ("включи плавное затихание на последние две секунды трека туман", "let the mist track fade away during its last two seconds", ("туман", "mist"), 2),
        ("звук маяк заверши плавным спадом громкости за 5 секунд", "end the beacon sound with a 5 second fade out", ("маяк", "beacon"), 5),
        ("добавь десять секунд затухания в конец записи волна", "add ten seconds of fade out to the end of the wave recording", ("волна", "wave"), 10),
        ("пусть громкость клипа закат в конце за 3 секунды сойдёт на нет", "make the volume of the sunset clip drop to zero over the final 3 seconds", ("закат", "sunset"), 3),
        ("на дорожке рассвет нужен плавный выход длиной семь секунд", "I need a seven second fade out on the sunrise track", ("рассвет", "sunrise"), 7),
        ("отмени затухание в конце клипа осень", "remove the fade out from the autumn clip"),
        ("обрежь последние 6 секунд записи ручей", "trim the last 6 seconds off the brook recording"),
        ("сделай затухание картинки за 3 секунды в конце видео закат", "fade the picture to black over 3 seconds at the end of the sunset video"),
        ("проверь длительность затухания у дорожки рассвет", "check the fade out duration of the sunrise track"),
        ("сделай затухание звука в клипе туман за 2 секунды нет забудь", "fade out the mist clip over 2 seconds actually forget it"),
        ("не добавляй затухание звука к записи маяк на 5 секунд", "do not apply a 5 second fade out to the beacon recording"),
    ),
}


def _orders():
    """Build 36 layouts. Each also serves as a missing-target control.

    Three distinct pairs compete for a single rotating slot. The fixed nine
    include all three rivals and all six tools from the other three pairs.
    Rotating the slot changes exactly one tool, keeping the order of the rest.
    """
    rng = random.Random("novel8/layout-v1")
    orders = {}
    for rotation in range(3):
        pairs = list(range(6))
        rng.shuffle(pairs)
        for group in (pairs[:3], pairs[3:]):
            initial = [2 * pair + rng.randrange(2) for pair in group]
            for flip in range(2):
                moving = [i ^ flip for i in initial]
                fixed = [i for i in range(len(_TOOLS)) if i not in moving]
                rng.shuffle(fixed)
                slot = rng.randrange(10)
                for j, index in enumerate(moving):
                    def fill(value):
                        return fixed[:slot] + [value] + fixed[slot:]
                    orders[index, rotation] = fill(index), fill(moving[(j + 1) % 3])
    return orders


def cases(lang):
    """Emit 96 positive/absent pairs and 72 other negatives per language."""
    bank, orders = catalog(lang), _orders()
    rows = []
    col = int(lang == "en")
    for i, tool in enumerate(bank):
        name = tool["name"]
        for n, row in enumerate(_QUERIES[name]):
            present, missing = orders[i, n % 3]
            group = "call" if n < 8 else "near" if n < 12 else ("cancel", "negated")[n-12]
            versions = [(group, present)]
            if group == "call":
                versions.append(("missing", missing))
            for kind, indices in versions:
                expected = {"status": "no_call"}
                if kind == "call":
                    args = {k: v[col] if isinstance(v, tuple) else v for k, v in
                            zip(tool["parameters"]["required"], row[2:], strict=True)}
                    expected = dict(status="call", tool=name, arguments=args)
                rows.append(dict(id=f"{name}-{n:02d}-{kind}", group=kind, target=name,
                                 text=row[col], expected=expected, tools=[bank[j] for j in indices]))
    return rows
