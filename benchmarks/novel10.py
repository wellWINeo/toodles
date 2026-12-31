"""Fresh parallel queries for the public schemas of experiment 10."""
from benchmarks.catalog10 import catalog
from benchmarks.novel8 import _orders


# Eight supported requests, four unsupported neighbors, one cancellation and
# one prohibition per tool. Numbers denote the shared gold value, tuples the
# one-word copy in each language. Query text is never inferred from a schema.
_QUERIES = {
    "eject_disc": (
        ("выдвинь лоток дисковода", "eject the optical drive tray"),
        ("открой привод чтобы я мог забрать диск", "open the drive so I can take out the disc"),
        ("достань диск из дисковода", "pop the disc out of the drive"),
        ("мне нужно вставить диск открой лоток", "I need to load a disc open the tray"),
        ("нажми кнопку извлечения диска", "press the eject button on the disc drive"),
        ("выпусти наружу лоток для компакт дисков", "slide the CD tray out"),
        ("открой дисковод на компьютере", "open the computer's disc drive"),
        ("пусть привод выдаст мне диск", "have the drive eject my disc"),
        ("извлеки флешку из системы", "eject the USB stick"),
        ("проверь открыт ли лоток дисковода", "check whether the drive tray is open"),
        ("выдвинь лоток принтера для бумаги", "open the printer paper tray"),
        ("извлеки диск когда закончится запись", "eject the disc once burning is finished"),
        ("открой лоток для диска хотя нет отбой", "open the disc tray actually never mind"),
        ("не выдвигай лоток дисковода", "do not eject the drive tray"),
    ),
    "close_tray": (
        ("задвинь лоток дисковода", "close the optical drive tray"),
        ("убери лоток с диском обратно внутрь", "slide the disc tray back inside"),
        ("закрой дисковод я уже вставил диск", "close the drive now that the disc is in"),
        ("пусть привод втянет лоток", "have the drive pull the tray in"),
        ("загрузи диск закрыв лоток", "load the disc by closing the tray"),
        ("лоток дисковода торчит задвинь его", "the CD tray is sticking out push it back in"),
        ("закрыть лоток для компакт дисков", "shut the CD drive tray"),
        ("верни выдвинутый лоток в дисковод", "retract the open tray on the disc drive"),
        ("задвинь лоток для бумаги в принтер", "close the paper tray on the printer"),
        ("закрой окно дисковода на экране", "close the disc drive window on my screen"),
        ("заблокируй закрытый лоток дисковода", "lock the closed drive tray"),
        ("закрывай дисковод автоматически при запуске компьютера", "close the disc tray automatically on every startup"),
        ("задвинь лоток для дисков нет я передумал", "close the CD tray wait I changed my mind"),
        ("не закрывай дисковод", "don't close the optical drive"),
    ),
    "accept_call": (
        ("ответь на входящий телефонный звонок", "answer the incoming phone call"),
        ("сними трубку телефон звонит", "the phone is ringing pick it up"),
        ("прими вызов который сейчас идёт", "accept the call coming in now"),
        ("соедини меня со звонящим", "put the caller through to me"),
        ("да возьми этот звонок", "yes take this call"),
        ("подними трубку за меня", "pick up the phone for me"),
        ("нажми принять на экране входящего вызова", "tap accept on the incoming call screen"),
        ("хочу поговорить с тем кто сейчас звонит ответь", "answer so I can speak to whoever is calling"),
        ("скажи кто мне сейчас звонит", "tell me who is calling right now"),
        ("ответь на входящее текстовое сообщение", "reply to the incoming text message"),
        ("включи автоматический ответ на все звонки", "enable automatic answering for all calls"),
        ("перезвони на последний пропущенный номер", "call back my last missed caller"),
        ("возьми звонок ой нет ничего не делай", "take the call no forget it"),
        ("не отвечай на этот звонок", "do not answer this call"),
    ),
    "reject_call": (
        ("отклони входящий телефонный звонок", "decline the incoming phone call"),
        ("я занят сбрось этот входящий", "I'm busy reject this incoming call"),
        ("дай отбой тому кто сейчас звонит", "turn down the call that's coming in"),
        ("нажми отклонить на экране звонка", "press decline on the call screen"),
        ("отбей входящий вызов", "dismiss the incoming call"),
        ("сбрось звонок пока телефон ещё звонит", "reject the call while the phone is still ringing"),
        ("разговаривать не хочу отклони вызов", "I don't want to talk decline the call"),
        ("телефон звонит нажми красную кнопку", "the phone is ringing hit the red button"),
        ("заверши текущий разговор по телефону", "hang up my active phone conversation"),
        ("заблокируй все звонки с этого номера", "block all future calls from this number"),
        ("только заглуши мелодию не сбрасывай вызов", "just silence the ringtone without rejecting the call"),
        ("перенаправь входящий звонок на рабочий телефон", "forward the incoming call to my office phone"),
        ("отклони звонок погоди оставь как было", "reject the incoming call wait leave it alone"),
        ("не сбрасывай входящий вызов", "don't decline the incoming call"),
    ),
    "tag_note": (
        ("добавь метку отпуск к текущей заметке", "add the vacation tag to the current note", ("отпуск", "vacation")),
        ("пометь эту заметку словом срочно", "tag this note as urgent", ("срочно", "urgent")),
        ("у открытой заметки должен быть тег семья", "the open note should have the family tag", ("семья", "family")),
        ("поставь на заметку ярлык идеи", "put an ideas label on the note", ("идеи", "ideas")),
        ("присвой текущей записи метку покупки", "assign the shopping tag to this entry", ("покупки", "shopping")),
        ("в список тегов этой заметки внеси финансы", "add finance to this note's list of tags", ("финансы", "finance")),
        ("хочу видеть на этой заметке метку план", "give the note I'm viewing the label plan", ("план", "plan")),
        ("отметь в заметках эту запись тегом чтение", "in my notes mark this entry with the reading tag", ("чтение", "reading")),
        ("поставь метку план всем заметкам", "tag all my notes with plan"),
        ("добавь к заметке сразу две метки идеи и семья", "add both ideas and family tags to the note"),
        ("добавь слово отпуск в конец текста заметки", "append the word vacation to the note text"),
        ("найди заметки с тегом срочно", "find notes tagged urgent"),
        ("поставь тег отпуск на заметку нет забудь", "tag this note vacation actually forget it"),
        ("не добавляй к заметке метку покупки", "do not tag this note with shopping"),
    ),
    "untag_note": (
        ("удали метку семья с текущей заметки", "remove the family tag from the current note", ("семья", "family")),
        ("убери у этой заметки тег ремонт", "take the renovation tag off this note", ("ремонт", "renovation")),
        ("сними ярлык отпуск с открытой записи", "strip the vacation label from the open entry", ("отпуск", "vacation")),
        ("в тегах заметки вычеркни архив", "drop archive from the tags on this note", ("архив", "archive")),
        ("отвяжи от заметки метку работа", "detach the work label from this note", ("работа", "work")),
        ("эта заметка больше не должна иметь тег срочно", "this note should no longer be tagged urgent", ("срочно", "urgent")),
        ("оставь на заметке все теги кроме финансы", "keep every tag on this note except finance", ("финансы", "finance")),
        ("убрать метку черновик у заметки на экране", "untag the note on screen by removing draft", ("черновик", "draft")),
        ("очисти все теги у заметки", "clear every tag on this note"),
        ("удали заметку с меткой архив", "delete the note tagged archive"),
        ("переименуй метку отпуск в отдых", "rename the vacation tag to holiday"),
        ("сними метку ремонт со всех заметок в папке", "remove the renovation label from every note in this folder"),
        ("убери тег семья с заметки нет отмени", "remove the family label from this note wait cancel that"),
        ("не убирай метку работа у заметки", "do not remove the work tag from the note"),
    ),
    "rotate_left": (
        ("поверни изображение влево на 90 градусов", "rotate the image to the left by 90 degrees", 90),
        ("разверни фото против часовой стрелки на сорок пять градусов", "turn the photo counterclockwise by forty five degrees", 45),
        ("наклони картинку на 7 градусов влево", "tilt the picture 7 degrees left", 7),
        ("для снимка сделай поворот влево на пятнадцать градусов", "give the shot a fifteen degree rotation to the left", 15),
        ("на 30 градусов против часовой стрелки поверни это фото", "spin this photo 30 degrees anticlockwise", 30),
        ("мне нужно повернуть рисунок налево на десять градусов", "I need the drawing turned ten degrees to the left", 10),
        ("примени к изображению левый поворот на 60 градусов", "apply a 60 degree left rotation to the image", 60),
        ("чуть завали фото влево на три градуса", "slant the photo left by three degrees", 3),
        ("сдвинь изображение влево на 90 пикселей", "move the image 90 pixels to the left"),
        ("отрази фото по горизонтали", "mirror the photo horizontally"),
        ("поверни видео влево на 30 градусов", "rotate the video left by 30 degrees"),
        ("на сколько градусов фото повёрнуто влево", "how many degrees is the photo rotated to the left"),
        ("поверни фото налево на 60 градусов ой нет отбой", "rotate the photo left by 60 degrees wait never mind"),
        ("не поворачивай рисунок влево на десять градусов", "do not rotate the drawing ten degrees left"),
    ),
    "rotate_right": (
        ("поверни изображение вправо на 45 градусов", "rotate the image to the right by 45 degrees", 45),
        ("фотографию надо развернуть на девяносто градусов по часовой стрелке", "turn the photograph ninety degrees clockwise", 90),
        ("наклони рисунок вправо на 12 градусов", "tilt the drawing right by 12 degrees", 12),
        ("сделай для этой картинки поворот на тридцать градусов вправо", "give this picture a thirty degree turn to the right", 30),
        ("по часовой стрелке крутаните снимок на 60 градусов", "spin the shot clockwise by 60 degrees", 60),
        ("фото направо на пять градусов", "photo five degrees to the right", 5),
        ("примени поворот вправо на 15 градусов к открытому изображению", "apply a 15 degree right rotation to the open image", 15),
        ("хочу чтобы картинка была повёрнута на двадцать градусов по часовой стрелке", "I want the picture rotated twenty degrees clockwise", 20),
        ("поверни экран вправо на 90 градусов", "rotate the screen 90 degrees to the right"),
        ("наклони вправо только текст поверх фотографии на пять градусов", "rotate just the text over the photo five degrees right"),
        ("поверни все изображения в папке на 45 градусов вправо", "rotate every image in this folder 45 degrees clockwise"),
        ("сдвинь фотографию на 15 пикселей вправо", "shift the photo 15 pixels right"),
        ("разверни фото вправо на 90 градусов хотя нет я передумал", "turn the photo 90 degrees right actually I changed my mind"),
        ("не наклоняй фото вправо на пять градусов", "don't tilt the photo five degrees to the right"),
    ),
    "insert_row": (
        ("вставь пустую строку в таблицу под номером 17", "insert a blank spreadsheet row at row 17", 17),
        ("добавь перед строкой восемь пустую строку", "add an empty row before row eight", 8),
        ("в таблице нужна новая строка на месте строки 35", "I need a new spreadsheet row where row 35 is now", 35),
        ("создай пустую строку номер четыре на листе", "create blank row number four on this sheet", 4),
        ("раздвинь таблицу вставив строку на позицию 12", "make space in the table by inserting a row at position 12", 12),
        ("новую строку в таблице поставь над строкой двадцать", "place a fresh row above row twenty in the sheet", 20),
        ("вставка пустой строки на позицию 6 в таблице", "insert an empty row into the table at position 6", 6),
        ("на этом листе перед строкой тридцать два добавь ещё одну", "on this spreadsheet add a row just before row thirty two", 32),
        ("вставь пустой столбец номер 17", "insert blank column number 17"),
        ("добавь сразу три строки перед строкой восемь", "insert three rows before row eight"),
        ("скопируй строку 35 в конец таблицы", "copy row 35 to the end of the sheet"),
        ("вставь разрыв страницы перед строкой 12", "insert a page break before row 12"),
        ("добавь строку в таблице на место 6 нет ничего не делай", "insert a row at position 6 wait leave it alone"),
        ("не вставляй пустую строку перед строкой четыре", "do not insert an empty row before row four"),
    ),
    "delete_row": (
        ("удали строку таблицы под номером 12", "delete spreadsheet row number 12", 12),
        ("выброси из таблицы строку пять", "drop row five from the table", 5),
        ("убери на этом листе всю строку 17", "remove the entire row 17 on this sheet", 17),
        ("строку номер тридцать два сотри целиком со сдвигом вверх", "delete row thirty two and shift the rest up", 32),
        ("в электронной таблице больше не нужна строка 6 удали её", "I no longer need row 6 in the spreadsheet delete it", 6),
        ("исключи строку восемь из таблицы", "take row eight out of the spreadsheet", 8),
        ("на строке 40 выбери удаление строки", "choose delete row for row 40", 40),
        ("на текущем листе удали целиком строку четырнадцать", "get rid of row fourteen on the current sheet", 14),
        ("очисти содержимое строки 12 оставив её в таблице", "clear the contents of row 12 but keep the row"),
        ("удали из таблицы столбец пять", "delete column five in the spreadsheet"),
        ("скрой строку 17 на этом листе", "hide row 17 on this sheet"),
        ("удали все строки с восьмой по четырнадцатую", "delete rows eight through fourteen"),
        ("убери из таблицы строку 40 нет отбой", "remove row 40 from the sheet actually cancel that"),
        ("не удаляй из таблицы строку 6", "do not delete row 6 from the table"),
    ),
    "log_work": (
        ("запиши время работы над проектом маяк 35 минут", "log 35 minutes of work on project beacon", ("маяк", "beacon"), 35),
        ("учти двадцать минут работы по проекту орбита", "record twenty minutes spent working on the orbit project", ("орбита", "orbit"), 20),
        ("я работал над проектом атлас 12 минут внеси это в табель", "I worked on atlas for 12 minutes add that to my timesheet", ("атлас", "atlas"), 12),
        ("отметь в журнале сорок пять минут работы над проектом радуга", "put forty five minutes of work on project rainbow in the log", ("радуга", "rainbow"), 45),
        ("в отчёт по проекту весна добавь 25 рабочих минут", "add 25 working minutes to the report for project spring", ("весна", "spring"), 25),
        ("занеси в учёт времени пятнадцать минут труда по проекту мост", "enter fifteen minutes of labor against the bridge project", ("мост", "bridge"), 15),
        ("проект север запиши 50 минут как рабочее время", "for project north mark down 50 minutes as work time", ("север", "north"), 50),
        ("потратил на проект компас тридцать минут работы зафиксируй", "track the thirty minutes I spent working on compass", ("компас", "compass"), 30),
        ("запусти отсчёт рабочего времени для проекта мост", "start a work timer for the bridge project"),
        ("сколько минут я работал над проектом маяк", "how many minutes have I worked on beacon"),
        ("удали запись о 25 минутах работы над проектом весна", "delete the 25 minute work entry for project spring"),
        ("запланируй на завтра 50 минут работы над проектом север", "schedule 50 minutes of work on project north for tomorrow"),
        ("занеси 12 минут работы по проекту атлас нет забудь", "log 12 minutes of work on atlas wait forget it"),
        ("не записывай двадцать минут работы над проектом орбита", "do not log twenty minutes of work on orbit"),
    ),
    "log_break": (
        ("запиши время перерыва в проекте орбита 10 минут", "log 10 minutes of break time for project orbit", ("орбита", "orbit"), 10),
        ("отметь пять минут отдыха по проекту север", "record a five minute rest on the north project", ("север", "north"), 5),
        ("в проекте мост был перерыв 15 минут внеси его в отчёт", "add my 15 minute break on bridge to the report", ("мост", "bridge"), 15),
        ("в журнал проекта маяк добавь двадцать минут паузы", "enter twenty minutes of break time in the beacon project log", ("маяк", "beacon"), 20),
        ("укажи в табеле 12 минут как перерыв в проекте весна", "mark 12 minutes as a break on the spring project timesheet", ("весна", "spring"), 12),
        ("отдыхал тридцать минут на проекте компас учти это", "I took thirty minutes off while working on compass log that break", ("компас", "compass"), 30),
        ("добавь к учёту времени проекта радуга перерыв на 8 минут", "add an 8 minute break to the time record for rainbow", ("радуга", "rainbow"), 8),
        ("проект атлас зафиксируй семь минут отдыха", "for project atlas put down seven minutes of rest", ("атлас", "atlas"), 7),
        ("покажи суммарное время перерывов по проекту атлас", "show the total break time for project atlas"),
        ("напомни о перерыве на проекте мост через 15 минут", "remind me to take a break from bridge in 15 minutes"),
        ("убери запись о перерыве на 10 минут в проекте орбита", "remove the 10 minute break entry from project orbit"),
        ("запланируй перерыв на двадцать минут в проекте маяк", "schedule a twenty minute break for the beacon project"),
        ("отметь перерыв в проекте север на 5 минут нет я передумал", "record a 5 minute break on north actually never mind"),
        ("не добавляй семь минут отдыха в отчёт проекта атлас", "don't log seven minutes of break time on atlas"),
    ),
}


def cases(lang):
    """Reuse the previous balanced layouts without reading the earlier texts."""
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
