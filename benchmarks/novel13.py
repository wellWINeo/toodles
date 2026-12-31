"""Paired RU/EN requests held out from experiment 13 development."""
import random

from benchmarks.catalog13 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "reopen_closed_tab": (
        ("верни последнюю закрытую вкладку", "bring back the last tab I closed"),
        ("я случайно закрыл вкладку открой её снова", "I closed a tab by accident reopen it"),
        ("отмени закрытие вкладки в браузере", "undo closing that browser tab"),
        ("можно восстановить вкладку которую я только что закрыл", "could you restore the tab I just closed"),
        ("верни в браузер последнюю убранную вкладку", "put the most recently closed tab back in my browser"),
        ("та вкладка мне ещё нужна открой её обратно", "I still need the tab I shut can you get it back"),
        ("снова открой только что закрытую страницу в браузере", "open the browser page I just closed again"),
        ("я зря нажала крестик на вкладке восстанови её", "I hit close on that tab by mistake restore it please"),
        ("верни три последние закрытые вкладки", "restore my last three closed tabs"),
        ("покажи список недавно закрытых вкладок", "show the list of recently closed tabs"),
        ("открой заново последнее закрытое окно браузера", "reopen the last browser window I closed"),
        ("восстанови все вкладки вчерашнего сеанса", "restore all tabs from yesterday's session"),
        ("верни закрытую вкладку нет уже не нужно", "reopen that closed tab wait never mind"),
        ("не восстанавливай последнюю вкладку", "don't bring back the last closed tab"),
    ),
    "close_other_tabs": (
        ("закрой все вкладки кроме этой", "close all tabs except this one"),
        ("оставь в браузере только текущую вкладку", "keep only the current tab open in my browser"),
        ("убери остальные вкладки в браузере", "get rid of the other browser tabs"),
        ("эта вкладка мне нужна остальные закрой", "I need this tab close the rest"),
        ("закрой всё кроме активной вкладки в браузере", "close everything but the active browser tab"),
        ("пусть из всех вкладок останется только эта", "leave just this tab open"),
        ("в браузере закрой другие вкладки эту оставь", "shut the other tabs and leave this one alone"),
        ("сохрани открытой только вкладку которую я сейчас смотрю", "keep the tab I'm looking at and close all the others"),
        ("закрой вкладки справа от текущей", "close the tabs to the right"),
        ("закрой вообще все вкладки включая эту", "close every tab including this one"),
        ("отключи звук на остальных вкладках", "mute all the other tabs"),
        ("закрой только дублирующиеся вкладки", "close only duplicate tabs"),
        ("закрой остальные вкладки ой оставь всё как есть", "close the other tabs actually leave them alone"),
        ("не закрывай другие вкладки браузера", "do not close the other browser tabs"),
    ),
    "mark_email_read": (
        ("отметь это письмо прочитанным", "mark this email as read"),
        ("убери отметку непрочитанного с текущего письма", "clear the unread flag on the current email"),
        ("пусть это письмо считается прочитанным", "count this email as read"),
        ("я уже читал это письмо пометь его соответственно", "I've already read this email mark it that way"),
        ("у выбранного письма поставь статус прочитано", "change the selected email status to read"),
        ("убери у этого письма точку непрочитанного", "take the unread dot off this email"),
        ("переведи текущее письмо в прочитанные", "set the current message in my inbox to read"),
        ("в почте отметь выделенное письмо как прочитанное", "in my mail app mark the highlighted message read"),
        ("пометь всю папку входящие прочитанной", "mark my entire inbox as read"),
        ("прочитай мне письмо вслух", "read the email aloud to me"),
        ("убери звёздочку с письма", "remove the star from this email"),
        ("покажи только прочитанные письма", "show only emails I've read"),
        ("поставь письму статус прочитано нет отмени", "mark the email read no cancel that"),
        ("не помечай это письмо прочитанным", "don't mark this email as read"),
    ),
    "mark_email_unread": (
        ("пометь это письмо непрочитанным", "mark this email unread"),
        ("верни выбранное письмо в непрочитанные", "put the selected email back among my unread messages"),
        ("я вернусь к этому письму позже отметь что не читал", "I'll come back to this email later mark it as unread"),
        ("поставь синюю точку непрочитанного у письма", "put the unread dot back on this email"),
        ("сними отметку о прочтении с текущего письма", "clear the read status on the current email"),
        ("пусть письмо выглядит так будто я его ещё не открывал", "make this email look like I haven't opened it yet"),
        ("у этого письма выставь статус не прочитано", "set the status of this email to unread"),
        ("в почте выделенное сообщение отметь непрочитанным", "flag the highlighted mail message as unread"),
        ("покажи непрочитанные письма", "show me unread emails"),
        ("пометь всю переписку непрочитанной", "mark the whole email thread unread"),
        ("верни это письмо из архива во входящие", "return this email from the archive to the inbox"),
        ("отложи это письмо до завтра", "snooze this email until tomorrow"),
        ("верни письму статус непрочитанного нет я передумал", "set this email back to unread actually I changed my mind"),
        ("не отмечай письмо непрочитанным", "don't flag the email as unread"),
    ),
    "move_file_to_folder": (
        ("перемести этот файл в папку отчёты", "move this file to the reports folder", ("отчеты","reports")),
        ("перенеси выбранный файл в архив", "move the selected file into the archive folder", ("архив","archive")),
        ("убери файл отсюда в папку работа", "take this file out of here and put it in work", ("работа","work")),
        ("переложи файл в каталог фото", "relocate this file to the photos directory", ("фото","photos")),
        ("файл который я выделила перенеси в папку чеки", "move the file I highlighted into receipts", ("чеки","receipts")),
        ("вырежи этот файл и вставь в папку проект", "cut this file and paste it into the project folder", ("проект","project")),
        ("пусть этот файл переедет в папку финансы", "change this file's location to the finance folder", ("финансы","finance")),
        ("отправь выбранный файл в каталог учёба без копии здесь", "move the selected file to study without leaving a copy here", ("учеба","study")),
        ("перемести все файлы в папку работа", "move all the files to the work folder"),
        ("удали выбранный файл из папки чеки", "delete the selected file from receipts"),
        ("перемести папку фото на рабочий стол", "move the photos folder to the desktop"),
        ("создай новую папку отчёты", "make a new folder called reports"),
        ("перенеси файл в папку проект нет оставь здесь", "move the file to project wait leave it here"),
        ("не перемещай этот файл в папку архив", "don't move this file into archive"),
    ),
    "copy_file_to_folder": (
        ("скопируй выделенный файл в папку работа", "copy the selected file to work", ("работа","work")),
        ("положи копию файла в каталог архив", "put a copy of the file in the archive directory", ("архив","archive")),
        ("сделай дубликат этого файла в папке чеки", "duplicate this file in the receipts folder", ("чеки","receipts")),
        ("оставь оригинал здесь а копию отправь в фото", "leave the original here and send a copy to photos", ("фото","photos")),
        ("в папку финансы мне нужна копия этого файла", "I need a copy of this file in finance", ("финансы","finance")),
        ("сохрани ещё один экземпляр файла в папке учёба", "save another copy of this file in the study folder", ("учеба","study")),
        ("сделай в каталоге проект копию того файла что я выбрал", "copy the file I picked into the project directory", ("проект","project")),
        ("размести копию выбранного файла в папке отчёты", "add a duplicate of this file to reports", ("отчеты","reports")),
        ("скопируй ссылку на файл в буфер обмена", "copy a link to this file to the clipboard"),
        ("создай ярлык файла в папке учёба", "make a shortcut to this file in study"),
        ("скопируй папку чеки целиком", "duplicate the entire receipts folder"),
        ("проверь есть ли копия файла в папке фото", "check whether photos contains a copy of this file"),
        ("скопируй файл в работу ой нет забудь", "copy this file to work actually forget it"),
        ("не делай копию файла в папке проект", "don't copy the file to the project folder"),
    ),
    "add_track_to_playlist": (
        ("добавь эту песню в плейлист дорога", "add this song to the road playlist", ("дорога","road")),
        ("сохрани текущий трек в подборку утро", "save the current track to my morning playlist", ("утро","morning")),
        ("закинь то что сейчас играет в плейлист бег", "put what's playing into the running playlist", ("бег","running")),
        ("пусть эта композиция будет в списке джаз", "include this tune in my jazz playlist", ("джаз","jazz")),
        ("в плейлист вечер добавь эту музыку", "put this music on the evening playlist", ("вечер","evening")),
        ("хочу эту песню в подборке лето", "I want this song on my summer playlist", ("лето","summer")),
        ("запиши нынешний трек в список воспроизведения танцы", "add the track I'm hearing to dance", ("танцы","dance")),
        ("пополни плейлист отдых этой композицией", "save this one to the chill playlist", ("отдых","chill")),
        ("добавь весь альбом в плейлист бег", "add the whole album to the running playlist"),
        ("создай плейлист дорога", "create a playlist called road"),
        ("добавь эту песню в очередь", "add this song to the playback queue"),
        ("поделись плейлистом лето", "share my summer playlist"),
        ("добавь трек в плейлист утро нет отбой", "add this track to morning hold on never mind"),
        ("не добавляй песню в плейлист джаз", "don't add this song to jazz"),
    ),
    "remove_track_from_playlist": (
        ("убери текущую песню из плейлиста вечер", "remove the current song from the evening playlist", ("вечер","evening")),
        ("исключи этот трек из подборки бег", "take this track off my running playlist", ("бег","running")),
        ("в плейлисте лето удали то что играет сейчас", "drop what's playing from the summer playlist", ("лето","summer")),
        ("вычеркни эту композицию из списка дорога", "cut this song from my road playlist", ("дорога","road")),
        ("хочу убрать эту песню из подборки отдых", "I'd like this song taken out of chill", ("отдых","chill")),
        ("удали из плейлиста танцы этот трек", "delete this track from the dance playlist", ("танцы","dance")),
        ("пусть в списке джаз больше не будет этой песни", "take this tune out of jazz please", ("джаз","jazz")),
        ("воспроизводимый трек убери из плейлиста утро", "remove the track that's playing from morning", ("утро","morning")),
        ("удали плейлист танцы", "delete the dance playlist"),
        ("убери эту песню из всех плейлистов", "remove this song from every playlist"),
        ("очисти плейлист дорога целиком", "empty the entire road playlist"),
        ("удали загруженную копию этой песни", "delete the downloaded copy of this song"),
        ("убери песню из плейлиста лето нет пусть останется", "take this off the summer playlist wait keep it"),
        ("не удаляй трек из подборки бег", "do not remove this track from running"),
    ),
    "document_zoom": (
        ("поставь масштаб документа 125 процентов", "set document zoom to 125 percent", 125),
        ("в редакторе уменьши масштаб до 80 процентов", "zoom out to 80 percent in the word processor", 80),
        ("хочу видеть документ в масштабе 100 процентов", "I'd like to view the document at 100 percent", 100),
        ("увеличь масштаб просмотра документа до 150%", "zoom in to 150% on this document", 150),
        ("покажи документ в масштабе 90%", "show me the document at 90% zoom", 90),
        ("читать мелко приблизь документ до 175 процентов", "the print is tiny bring the document up to 175 percent zoom", 175),
        ("верни масштаб в текстовом редакторе к 110 процентам", "put the word processor zoom back at 110 percent", 110),
        ("для этого документа выставь масштаб 75 процентов", "use 75 percent zoom for this document", 75),
        ("подгони документ по ширине окна", "fit the document to the window width"),
        ("измени масштаб вкладки браузера на 125 процентов", "set the browser tab zoom to 125 percent"),
        ("уменьши картинку в документе до 80 процентов", "resize the picture in the document to 80 percent"),
        ("какой сейчас масштаб документа", "what's the document zoom right now"),
        ("приблизь документ до 150 процентов ой оставь как было", "zoom the document to 150 percent wait leave it as it was"),
        ("не меняй масштаб документа на 90 процентов", "don't switch the document zoom to 90 percent"),
    ),
    "selection_font_size": (
        ("поставь выделенному тексту шрифт 14 пунктов", "set the selected text to a 14 point font", 14),
        ("сделай то что я выделил кеглем 12", "make what I've highlighted 12 point type", 12),
        ("увеличь шрифт выделенного фрагмента до 18 пунктов", "bump the font size of the selection up to 18 points", 18),
        ("для выделения нужен десятый кегль", "use ten point font for the selection", 10),
        ("вот эти выделенные слова набери шрифтом в 16 пунктов", "put these highlighted words in 16 point type", 16),
        ("уменьши размер шрифта в выделении до 9 пунктов", "shrink the selected text to 9 points", 9),
        ("выделенный заголовок сделай шрифтом в 24 пункта", "make the selected heading 24 points", 24),
        ("у выбранного текста измени размер шрифта на 11", "change the font size to 11 for the text I've selected", 11),
        ("выставь размер шрифта по умолчанию 14 пунктов", "set the default font size to 14 points"),
        ("выделенный текст сделай полужирным", "make the selected text bold"),
        ("установи межстрочный интервал 18 пунктов", "set the line spacing to 18 points"),
        ("скажи какой кегль у выделенного текста", "tell me the font size of the selected text"),
        ("сделай выделение 12 кеглем нет отмени", "change the selection to 12 point font no cancel that"),
        ("не уменьшай выделенный текст до 9 пунктов", "don't reduce the highlighted text to 9 points"),
    ),
    "go_to_pdf_page": (
        ("открой страницу 42 в этом PDF", "open page 42 in this PDF", 42),
        ("перейди на страницу 7 в открытом PDF", "go to page 7 of the open PDF", 7),
        ("покажи мне страницу 19 этого PDF", "show me page 19 of this PDF", 19),
        ("в PDF перелистни на страницу 63", "flip to page 63 in the PDF", 63),
        ("вернись к странице 3 в этом PDF", "take me back to page 3 of this PDF", 3),
        ("хочу в этом PDF посмотреть страницу 105", "I'd like to see page 105 in this PDF", 105),
        ("прокрути PDF до страницы 28", "scroll down to page 28 of the PDF", 28),
        ("давай сразу на страницу 56 в PDF", "skip straight to page 56 in the PDF", 56),
        ("добавь закладку на страницу 42 в PDF", "bookmark page 42 in this PDF"),
        ("поверни страницу 7 в PDF", "rotate page 7 in the PDF"),
        ("найди число 19 в этом PDF", "search this PDF for the number 19"),
        ("покажи миниатюры всех страниц PDF", "show thumbnails of every page in the PDF"),
        ("открой страницу 28 в PDF нет останься здесь", "go to page 28 of the PDF wait stay here"),
        ("не переходи на страницу 56 в PDF", "don't go to page 56 of the PDF"),
    ),
    "print_pdf_page": (
        ("напечатай страницу 28 этого PDF", "print page 28 of this PDF", 28),
        ("из открытого PDF распечатай только страницу 7", "print just page 7 from the open PDF", 7),
        ("отправь на принтер страницу 42 из PDF", "send page 42 of the PDF to the printer", 42),
        ("мне нужна бумажная копия страницы 56 из этого PDF", "I need a hard copy of page 56 of this PDF", 56),
        ("выведи на печать страницу 105 из PDF", "print out page 105 from the PDF", 105),
        ("можно распечатать страницу 3 из этого PDF", "could you print page 3 of this PDF", 3),
        ("в этом PDF мне на печать нужна одна страница номер 19", "I only need page 19 of this PDF printed", 19),
        ("пошли на печать страницу 63 открытого PDF", "get page 63 of the open PDF printed for me", 63),
        ("распечатай страницы с 3 по 7 из PDF", "print pages 3 through 7 of the PDF"),
        ("напечатай весь PDF", "print the whole PDF"),
        ("сохрани страницу 28 из PDF отдельным файлом", "save page 28 of the PDF as a separate file"),
        ("покажи как будет выглядеть на печати страница 42 из PDF", "show a print preview of page 42 of this PDF"),
        ("распечатай страницу 19 из PDF стоп передумала", "print page 19 of the PDF hold on I changed my mind"),
        ("не отправляй на печать страницу 56 этого PDF", "don't print page 56 of this PDF"),
    ),
    "move_event_earlier": (
        ("перенеси обед на 15 минут раньше", "move lunch 15 minutes earlier", ("обед","lunch"), 15),
        ("пусть созвон начнётся на 10 минут раньше", "have the call start 10 minutes earlier", ("созвон","call"), 10),
        ("в календаре сдвинь ужин на 30 минут пораньше", "bring dinner forward by 30 minutes on my calendar", ("ужин","dinner"), 30),
        ("на 20 минут раньше поставь совещание", "schedule the meeting 20 minutes earlier", ("совещание","meeting"), 20),
        ("хочу начать урок на 5 минут раньше поправь расписание", "change my schedule so the lesson starts 5 minutes earlier", ("урок","lesson"), 5),
        ("давай перенесём завтрак на 25 минут пораньше", "let's move breakfast up by 25 minutes", ("завтрак","breakfast"), 25),
        ("сдвинь событие тренировка на 45 минут раньше", "move my workout event 45 minutes earlier", ("тренировка","workout"), 45),
        ("в расписании семинар должен начаться на 35 минут раньше", "change the seminar start time to 35 minutes earlier", ("семинар","seminar"), 35),
        ("напомни про обед за 15 минут до начала", "remind me 15 minutes before lunch"),
        ("сократи созвон на 10 минут", "shorten the call by 10 minutes"),
        ("перенеси ужин на вчера", "move dinner to yesterday"),
        ("пусть совещание закончится на 20 минут раньше а начало оставь", "end the meeting 20 minutes earlier and keep the start time"),
        ("сдвинь урок на 5 минут раньше нет оставь как есть", "move the lesson 5 minutes earlier actually leave it alone"),
        ("не переноси семинар на 35 минут раньше", "don't move the seminar 35 minutes earlier"),
    ),
    "move_event_later": (
        ("сдвинь обед на 15 минут позже", "push lunch back by 15 minutes", ("обед","lunch"), 15),
        ("отложи созвон на 10 минут", "delay the call by 10 minutes", ("созвон","call"), 10),
        ("поставь ужин в расписании на 30 минут попозже", "put dinner 30 minutes later on my schedule", ("ужин","dinner"), 30),
        ("на 20 минут позже перенеси совещание", "move the meeting 20 minutes later", ("совещание","meeting"), 20),
        ("пусть урок начинается на 5 минут позже", "have the lesson start 5 minutes later", ("урок","lesson"), 5),
        ("давай отложим завтрак на 25 минут", "let's postpone breakfast by 25 minutes", ("завтрак","breakfast"), 25),
        ("в календаре перенеси событие тренировка на 45 минут позже", "reschedule my workout for 45 minutes later", ("тренировка","workout"), 45),
        ("измени время начала события семинар на 35 минут позже", "set the seminar start time 35 minutes later", ("семинар","seminar"), 35),
        ("продли обед на 15 минут", "extend lunch by 15 minutes"),
        ("напомни про созвон через 10 минут", "remind me about the call in 10 minutes"),
        ("перенеси ужин на завтра", "move dinner to tomorrow"),
        ("создай совещание с началом через 20 минут", "create a meeting starting in 20 minutes"),
        ("отложи урок на 5 минут ой нет забудь", "delay the lesson by 5 minutes wait forget it"),
        ("не сдвигай семинар на 35 минут позже", "don't push the seminar back by 35 minutes"),
    ),
    "calendar_visibility": (
        ("покажи в расписании события календаря работа", "show events from the work calendar in my schedule", ("работа","work"), True),
        ("скрой календарь семья из общего расписания", "hide the family calendar from the combined schedule", ("семья","family"), False),
        ("сделай календарь спорт видимым", "make the sports calendar visible", ("спорт","sports"), True),
        ("убери из вида события календаря отпуск", "hide the events from my vacation calendar", ("отпуск","vacation"), False),
        ("верни календарь школа на общий экран", "bring the school calendar back into view", ("школа","school"), True),
        ("отключи отображение календаря праздники", "stop displaying the holidays calendar", ("праздники","holidays"), False),
        ("хочу снова видеть события из календаря курсы", "I'd like to see my courses calendar events again", ("курсы","courses"), True),
        ("пусть календарь проект пока будет скрыт", "keep the project calendar hidden for now", ("проект","project"), False),
        ("поделись календарём работа с коллегами", "share the work calendar with my colleagues"),
        ("удали календарь семья", "delete the family calendar"),
        ("смени цвет календаря спорт на зелёный", "change the sports calendar color to green"),
        ("покажи только завтрашние события календаря отпуск", "show only tomorrow's events from the vacation calendar"),
        ("скрой календарь школа нет я передумал", "hide the school calendar no I changed my mind"),
        ("не показывай календарь курсы в общем расписании", "don't show the courses calendar in my combined schedule"),
    ),
    "calendar_reminders": (
        ("включи напоминания для календаря работа", "turn on reminders for the work calendar", ("работа","work"), True),
        ("отключи напоминания о событиях календаря семья", "disable event reminders for the family calendar", ("семья","family"), False),
        ("снова напоминай мне о событиях из календаря спорт", "start reminding me about events on the sports calendar again", ("спорт","sports"), True),
        ("выключи оповещения о событиях календаря отпуск", "switch off event alerts for my vacation calendar", ("отпуск","vacation"), False),
        ("хочу получать напоминания из календаря школа", "I'd like to get reminders from my school calendar", ("школа","school"), True),
        ("перестань напоминать о событиях календаря праздники", "stop sending reminders for events on the holidays calendar", ("праздники","holidays"), False),
        ("разреши напоминания о событиях в календаре курсы", "enable reminders for events in the courses calendar", ("курсы","courses"), True),
        ("убери напоминания для календаря проект", "turn off reminders for the project calendar", ("проект","project"), False),
        ("напоминай за 10 минут до каждого события календаря работа", "remind me 10 minutes before each event on the work calendar"),
        ("отключи напоминания во всех календарях", "disable reminders across all calendars"),
        ("измени звук напоминаний календаря спорт", "change the reminder sound for the sports calendar"),
        ("проверь включены ли напоминания в календаре отпуск", "check whether reminders are enabled for the vacation calendar"),
        ("включи напоминания для календаря школа нет отбой", "turn on school calendar reminders wait never mind"),
        ("не отключай напоминания календаря курсы", "don't disable reminders for the courses calendar"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel13/menus-v1")
    orders = {}
    slots = [slot for _ in range(4) for slot in rng.sample(range(10), 10)]
    for rotation in range(4):
        pairs = rng.sample(range(8), 8)
        for left, right in zip(pairs[::2], pairs[1::2], strict=True):
            flip = rng.randrange(2)
            for side in range(2):
                a, b = 2 * left + side, 2 * right + (side ^ flip)
                others = [i for i in range(16) if i // 2 not in (left, right)]
                fixed = [a ^ 1, b ^ 1, *rng.sample(others, 7)]
                rng.shuffle(fixed)
                slot = slots.pop()
                x, y = (fixed[:slot] + [v] + fixed[slot:] for v in (a, b))
                orders[a, rotation] = x, y
                orders[b, rotation] = y, x
    return orders


def cases(lang):
    """The same menu order and row ID are used in each language."""
    bank, orders = catalog(lang), _orders()
    rows = []
    col = int(lang == "en")
    for i, tool in enumerate(bank):
        name = tool["name"]
        for n, row in enumerate(_QUERIES[name]):
            present, missing = orders[i, n % 4]
            group = "call" if n < 8 else "near" if n < 12 else ("cancel", "negated")[n - 12]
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
