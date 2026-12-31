"""Paired RU/EN requests held out from experiment 24 development."""
import random

from benchmarks.catalog24 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "selection_uppercase": (
        ("сделай выделенный текст заглавными буквами", "make the selected text all caps"),
        ("переведи выделение в верхний регистр", "convert the selection to uppercase"),
        ("хочу чтобы тут все буквы стали прописными", "I want every letter here capitalized"),
        ("напиши то что выделено большими буквами", "put everything highlighted in capital letters"),
        ("замени все строчные буквы в выделении на заглавные", "change all lowercase letters in the selection to capitals"),
        ("давай этот фрагмент целиком капсом", "let's put this whole passage in caps"),
        ("для выбранного текста включи верхний регистр", "switch the selected text to upper case"),
        ("всё что я выделил сделай прописными", "capitalize every letter I selected"),
        ("сделай заглавной первую букву каждого слова", "capitalize just the first letter of each word"),
        ("напиши выделенный фрагмент жирным шрифтом", "apply bold formatting to the selected passage"),
        ("включи на клавиатуре капслок", "turn on caps lock on the keyboard"),
        ("найди все слова написанные заглавными буквами", "find every word written in all caps"),
        ("переведи выделенный текст в верхний регистр нет передумал", "convert the selection to uppercase no I changed my mind"),
        ("не делай выделение заглавными буквами", "don't put the selection in capitals"),
    ),
    "selection_lowercase": (
        ("сделай все выделенные буквы строчными", "make all the selected letters lowercase"),
        ("переведи выбранный текст в нижний регистр", "convert the chosen text to lower case"),
        ("хочу чтобы выделенное было маленькими буквами", "I want what's highlighted in small letters"),
        ("замени в этом фрагменте заглавные буквы на строчные", "change the capitals in this passage to lowercase letters"),
        ("напиши всё выделение строчными", "put the entire selection in lowercase"),
        ("нижний регистр для выделенных слов пожалуйста", "lower case for the highlighted words please"),
        ("убери все заглавные буквы из выделения сделай маленькими", "turn every capital in the selection into a small letter"),
        ("тут весь текст надо перевести в нижний регистр", "switch all the text here to lowercase"),
        ("оставь заглавную только в начале предложения", "keep a capital only at the start of the sentence"),
        ("уменьши размер шрифта в выделении", "reduce the font size of the selection"),
        ("сними выделение с текста", "deselect the text"),
        ("сосчитай строчные буквы в этом фрагменте", "count the lowercase letters in this passage"),
        ("сделай всё строчными хотя нет оставь как есть", "make it all lowercase actually leave it as it is"),
        ("не переводи выделенные слова в нижний регистр", "don't change the highlighted words to lowercase"),
    ),
    "capture_full_screen": (
        ("сделай снимок всего экрана", "take a screenshot of the whole screen"),
        ("сохрани скриншот рабочего стола целиком", "save a screenshot of the entire desktop"),
        ("сними всё что сейчас на мониторе", "capture everything currently on the monitor"),
        ("мне нужен скрин на весь экран", "I need a full screen capture"),
        ("сфотографируй экран целиком со всеми окнами", "take a picture of the entire screen including all windows"),
        ("захвати весь экран в один снимок", "grab the full display in one shot"),
        ("хочу скриншот всего что вижу на компьютере", "I want a screenshot of everything I see on the computer"),
        ("сделай полный снимок дисплея пожалуйста", "take a snapshot of the full display please"),
        ("начни запись всего экрана", "start recording the whole screen"),
        ("покажи последний скриншот рабочего стола", "show the last desktop screenshot"),
        ("сделай снимок выделенной части экрана", "take a screenshot of the selected part of the screen"),
        ("сними весь экран через 10 секунд", "capture the full screen in 10 seconds"),
        ("сделай полный скриншот погоди не надо", "take a full screenshot wait never mind"),
        ("не снимай экран целиком", "don't capture the entire screen"),
    ),
    "capture_active_window": (
        ("сделай снимок активного окна", "take a screenshot of the active window"),
        ("сними только это окно программы", "capture just this application window"),
        ("нужен скриншот текущего окна без рабочего стола", "I need a screenshot of the current window without the desktop"),
        ("захвати окно которое сейчас на переднем плане", "grab the window that's in front right now"),
        ("сфотографируй одно окно в фокусе", "take a picture of just the window in focus"),
        ("сохрани скрин открытого сейчас окна", "save a snapshot of the window I'm using"),
        ("только активное окно на снимок пожалуйста", "just the active window in the screenshot please"),
        ("хочу снимок этого приложения без остального экрана", "I want a shot of this app without the rest of the screen"),
        ("запиши видео активного окна", "record a video of the active window"),
        ("сделай длинный скриншот всей веб страницы", "take a scrolling screenshot of the whole web page"),
        ("разверни это окно на весь экран", "maximize this window"),
        ("поделись последним снимком окна", "share the last window capture"),
        ("сними активное окно стоп отмена", "capture the active window stop cancel that"),
        ("не делай скриншот текущего окна", "don't take a screenshot of the current window"),
    ),
    "assign_task_owner": (
        ("назначь Ирину исполнителем этой задачи", "assign this task to Irene", ("ирину", "irene")),
        ("пусть за выполнение отвечает Павел", "put Paul in charge of doing it", ("павел", "paul")),
        ("поручи открытую задачу Анне", "give Anna the current task to work on", ("анне", "anna")),
        ("поставь Максима ответственным за выполнение задачи", "make Max responsible for completing the task", ("максима", "max")),
        ("эту задачу отдаём в работу Лене", "let's hand this task to Helen to do", ("лене", "helen")),
        ("выбери исполнителем Олега", "choose Oleg as the assignee", ("олега", "oleg")),
        ("передай задачу в работу Борису", "pass this task to Boris for implementation", ("борису", "boris")),
        ("хочу чтобы эту задачу делала Нина", "I want Nina to work on this task", ("нина", "nina")),
        ("сними с Ирины ответственность за эту задачу", "remove Irene as the assignee of this task"),
        ("какие задачи сейчас у Павла", "what tasks is Paul working on now"),
        ("добавь Анну в наблюдатели задачи", "add Anna as a watcher on the task"),
        ("напомни Максиму выполнить задачу", "remind Max to do the task"),
        ("назначь Лену исполнителем нет пока не надо", "assign it to Helen no not yet"),
        ("не поручай эту задачу Борису", "don't assign this task to Boris"),
    ),
    "assign_task_reviewer": (
        ("назначь Максима проверяющим этой задачи", "assign Max to review this task", ("максима", "max")),
        ("пусть открытое задание проверит Ирина", "have Irene check the open task", ("ирина", "irene")),
        ("передай задачу на проверку Борису", "send the task to Boris for review", ("борису", "boris")),
        ("добавь Нину как проверяющего", "set Nina as the reviewer", ("нину", "nina")),
        ("в поле проверяющий поставь Анну", "put Anna in the reviewer field", ("анну", "anna")),
        ("проверку результата поручаем Олегу", "let's have Oleg review the result", ("олегу", "oleg")),
        ("выбери Лену для ревью этой задачи", "pick Helen to do the review on this task", ("лену", "helen")),
        ("за проверку задачи будет отвечать Павел", "make Paul responsible for checking the task", ("павел", "paul")),
        ("кто проверяет эту задачу", "who is reviewing this task"),
        ("покажи задачи Ирины на проверке", "show Irene's tasks under review"),
        ("убери Бориса из проверяющих", "remove Boris as a reviewer"),
        ("отправь Нине результаты проверки", "send Nina the review results"),
        ("поставь Олега на проверку хотя нет отбой", "put Oleg down as reviewer actually cancel that"),
        ("не отдавай задачу на проверку Анне", "don't send the task to Anna for review"),
    ),
    "city_clock": (
        ("сколько сейчас времени в Токио", "what time is it in Tokyo right now", ("токио", "tokyo")),
        ("подскажи который час сейчас в Париже", "tell me what time it is in Paris right now", ("париже", "paris")),
        ("назови местное время для Стамбула", "tell me the local time for Istanbul", ("стамбула", "istanbul")),
        ("проверь что показывают часы в Берлине", "check what the clock says in Berlin", ("берлине", "berlin")),
        ("Сидней сколько там сейчас на часах", "Sydney what time is it there", ("сидней", "sydney")),
        ("хочу узнать текущее время в Лондоне", "I'd like the current time in London", ("лондоне", "london")),
        ("по Каиру сейчас который час", "what time is it now in Cairo", ("каиру", "cairo")),
        ("покажи мне время в Сеуле", "show me the time in Seoul", ("сеуле", "seoul")),
        ("добавь часы Токио на главный экран", "add a Tokyo clock to the home screen"),
        ("во сколько темнеет в Париже", "when does it get dark in Paris"),
        ("какое сегодня число в Сиднее", "what date is it in Sydney today"),
        ("когда у нас полдень сколько времени в Берлине", "when it's noon here what time is it in Berlin"),
        ("скажи время в Каире а нет забудь", "tell me the time in Cairo actually forget it"),
        ("не показывай время в Сеуле", "don't show the time in Seoul"),
    ),
    "city_timezone": (
        ("какой часовой пояс у Берлина", "what time zone is Berlin in", ("берлина", "berlin")),
        ("скажи в какой временной зоне находится Токио", "tell me which time zone Tokyo is in", ("токио", "tokyo")),
        ("узнай часовой пояс Стамбула", "look up the Istanbul time zone", ("стамбула", "istanbul")),
        ("в каком часовом поясе живут в Каире", "which time zone do people in Cairo use", ("каире", "cairo")),
        ("проверь к какому поясу времени относится Сидней", "check which time zone Sydney belongs to", ("сидней", "sydney")),
        ("Лондон назови его часовой пояс", "London give me its time zone", ("лондон", "london")),
        ("интересует название часового пояса для Парижа", "I'd like the name of the time zone for Paris", ("парижа", "paris")),
        ("в какой часовой зоне Сеул", "which time zone covers Seoul", ("сеул", "seoul")),
        ("переведи часы телефона на часовой пояс Берлина", "switch my phone to the Berlin time zone"),
        ("какая разница во времени между Стамбулом и Каиром", "what's the time difference between Istanbul and Cairo"),
        ("переходит ли Лондон на летнее время", "does London observe daylight saving time"),
        ("покажи карту часовых поясов", "show a map of time zones"),
        ("проверь часовой пояс Сеула стой не нужно", "check Seoul's time zone wait don't bother"),
        ("не ищи часовой пояс Токио", "don't look up Tokyo's time zone"),
    ),
    "support_request_details": (
        ("покажи подробности обращения 174 в поддержку", "show the details of support ticket 174", 174),
        ("открой заявку номер 82 в службе поддержки", "open support request number 82 for me", 82),
        ("что написано в тикете 326", "what does ticket 326 say", 326),
        ("выведи карточку обращения 59", "bring up the details for request 59", 59),
        ("дай взглянуть на заявку в поддержку 215", "let me see support ticket 215", 215),
        ("хочу прочитать обращение с номером 403", "I want to read request number 403", 403),
        ("найди в поддержке тикет 97 и покажи его", "pull up ticket 97 in the help desk", 97),
        ("расскажи что за заявка под номером 638", "tell me about support case 638", 638),
        ("покажи все открытые заявки в поддержку", "show all open support requests"),
        ("добавь комментарий к заявке 82", "add a comment to ticket 82"),
        ("перешли обращение 174 администратору", "forward request 174 to the administrator"),
        ("скачай вложения из тикета 97", "download the attachments from ticket 97"),
        ("открой заявку 326 нет отбой", "open ticket 326 no cancel that"),
        ("не показывай подробности заявки 215", "don't show the details of ticket 215"),
    ),
    "resolve_support_request": (
        ("закрой заявку в поддержку номер 82", "close support ticket number 82", 82),
        ("отметь обращение 174 как решённое", "mark request 174 as resolved", 174),
        ("с тикетом 59 всё готово закрывай", "we're done with ticket 59 close it out", 59),
        ("переведи заявку 403 в статус решено", "change case 403 to resolved", 403),
        ("закрой в службе поддержки обращение 326", "close request 326 in the help desk", 326),
        ("поставь отметку решено по тикету 638", "flag ticket 638 as solved", 638),
        ("проблема устранена можно закрыть заявку 97", "the issue is fixed go ahead and close ticket 97", 97),
        ("заверши работу по обращению номер 215", "resolve support case number 215", 215),
        ("открой заново закрытый тикет 59", "reopen closed ticket 59"),
        ("проверь закрыта ли заявка 82", "check if ticket 82 is closed"),
        ("отметь обращение 97 как дубликат", "mark request 97 as a duplicate"),
        ("закрой все решённые обращения", "close all resolved support tickets"),
        ("закрой тикет 403 погоди ещё рано", "close ticket 403 wait it's too early"),
        ("не закрывай обращение 638", "don't close request 638"),
    ),
    "blanket_heat": (
        ("выставь температуру электроодеяла 35 градусов", "set the electric blanket temperature to 35 degrees", 35),
        ("нагрей одеяло до 32 градусов", "warm the blanket to 32 degrees", 32),
        ("на электрическом одеяле поставь 38 градусов", "put the heated blanket at 38 degrees", 38),
        ("хочу чтобы одеяло грело до 36 градусов", "I'd like the blanket to heat up to 36 degrees", 36),
        ("убавь нагрев одеяла до 30 градусов", "turn down the blanket heat to 30 degrees", 30),
        ("пусть электроодеяло держит 34 градуса", "have the electric blanket stay at 34 degrees", 34),
        ("сделай подогрев одеяла 37 градусов по Цельсию", "set blanket heating to 37 degrees Celsius", 37),
        ("одеяло с подогревом настрой на 33 градуса", "adjust the heated blanket to 33 degrees", 33),
        ("на сколько градусов сейчас нагрето одеяло", "how warm is the electric blanket right now"),
        ("подними температуру одеяла на 3 градуса", "raise the blanket temperature by 3 degrees"),
        ("выключи нагрев электрического одеяла", "switch off the electric blanket heat"),
        ("включи обогрев только на левой половине одеяла", "heat just the left half of the blanket"),
        ("нагрей одеяло до 35 градусов нет не надо", "warm the blanket to 35 degrees no never mind"),
        ("не ставь электроодеяло на 38 градусов", "don't set the heated blanket to 38 degrees"),
    ),
    "blanket_shutoff": (
        ("отключи электроодеяло через 30 минут", "switch off the electric blanket in 30 minutes", 30),
        ("поставь таймер отключения одеяла на 45 минут", "set the blanket shutoff timer for 45 minutes", 45),
        ("пусть подогрев одеяла выключится спустя 60 минут", "have the blanket heating turn off after 60 minutes", 60),
        ("настрой автоотключение электрического одеяла через 20 минут", "configure the electric blanket to shut off after 20 minutes", 20),
        ("дай одеялу погреть ещё 15 минут и выключи", "let the blanket run another 15 minutes then shut it off", 15),
        ("для одеяла с подогревом задай отключение через 90 минут", "set the heated blanket to turn off in 90 minutes", 90),
        ("хочу чтобы электроодеяло само отключилось через 40 минут", "I want the electric blanket to turn itself off in 40 minutes", 40),
        ("на одеяле таймер выключения 35 минут пожалуйста", "blanket power off timer 35 minutes please", 35),
        ("включи подогрев одеяла через 30 минут", "turn the blanket heating on in 30 minutes"),
        ("сними таймер отключения электроодеяла", "cancel the electric blanket shutoff timer"),
        ("через сколько минут отключится одеяло", "how many minutes until the blanket shuts off"),
        ("продли таймер выключения одеяла на 15 минут", "extend the blanket shutoff timer by 15 minutes"),
        ("поставь таймер одеяла на 45 минут хотя нет забудь", "set the blanket timer for 45 minutes actually forget it"),
        ("не отключай одеяло через 60 минут", "don't switch off the blanket in 60 minutes"),
    ),
    "project_estimate": (
        ("оцени трудозатраты на проект Маяк в 12 часов", "set the work estimate for Beacon to 12 hours", ("маяк", "beacon"), 12),
        ("заложи на проект Орбита 8 рабочих часов", "budget 8 hours of work for the Orbit project", ("орбита", "orbit"), 8),
        ("для проекта Старт поставь плановую оценку 6 часов", "put 6 hours as the planned estimate for Launch", ("старт", "launch"), 6),
        ("на проект Атлас планируем всего 15 часов", "plan a total of 15 hours for project Atlas", ("атлас", "atlas"), 15),
        ("укажи в оценке проекта Волна 4 часа", "enter 4 hours in the estimate for Wave", ("волна", "wave"), 4),
        ("проект Север задай ожидаемый объём работы 10 часов", "for North set the expected workload to 10 hours", ("север", "north"), 10),
        ("запиши что на Сокол должно уйти 7 часов", "record an estimate of 7 hours for Falcon", ("сокол", "falcon"), 7),
        ("измени план по проекту Мост на 9 часов работы", "revise the plan for project Bridge to 9 hours of work", ("мост", "bridge"), 9),
        ("покажи оценку трудозатрат на проект Маяк", "show the estimated hours for Beacon"),
        ("добавь к оценке проекта Север ещё 4 часа", "add another 4 hours to the estimate for North"),
        ("сравни фактические часы с планом проекта Волна", "compare actual hours with the plan for Wave"),
        ("распредели 8 часов проекта Орбита между участниками", "divide 8 hours of work on Orbit between the team members"),
        ("оцени проект Атлас в 12 часов нет отмени", "estimate 12 hours for Atlas no cancel that"),
        ("не меняй оценку проекта Мост на 7 часов", "don't change the estimate for Bridge to 7 hours"),
    ),
    "project_timesheet": (
        ("запиши в табель 8 часов по проекту Маяк", "log 8 hours on Beacon in the timesheet", ("маяк", "beacon"), 8),
        ("над проектом Атлас я работал 6 часов внеси это", "I worked 6 hours on Atlas put that down", ("атлас", "atlas"), 6),
        ("отметь 4 отработанных часа на проекте Мост", "record 4 hours worked on Bridge", ("мост", "bridge"), 4),
        ("занеси 10 часов работы по проекту Старт", "enter 10 hours of work against project Launch", ("старт", "launch"), 10),
        ("по проекту Волна закрой мне в табеле 7 часов", "put me down for 7 hours on Wave in the timesheet", ("волна", "wave"), 7),
        ("учти что на Север потрачено 12 часов", "log that I spent 12 hours on North", ("север", "north"), 12),
        ("время работы над проектом Сокол запиши 9 часов", "time worked on Falcon record 9 hours", ("сокол", "falcon"), 9),
        ("внеси в отчёт по времени 15 часов проекта Орбита", "add a 15 hour time entry for Orbit", ("орбита", "orbit"), 15),
        ("удали из табеля 4 часа по проекту Маяк", "remove 4 hours on Beacon from the timesheet"),
        ("сколько часов я потратил на проект Волна", "how many hours did I spend on Wave"),
        ("запусти учёт времени для проекта Орбита", "start time tracking for project Orbit"),
        ("отправь табель по проекту Север руководителю", "send the timesheet for North to my manager"),
        ("запиши 6 часов работы на Мост нет оставь как есть", "log 6 hours on Bridge actually leave it as it is"),
        ("не вноси в табель 8 часов по проекту Сокол", "don't log 8 hours on Falcon in the timesheet"),
    ),
    "site_popups": (
        ("разреши всплывающие окна на сайте Почта", "allow popups on the Mail site", ("почта", "mail"), True),
        ("блокируй всплывающие окна на сайте Форум", "block popup windows on Forum", ("форум", "forum"), False),
        ("дай сайту Афиша открывать всплывающие окна", "let the Events website open popup windows", ("афиша", "events"), True),
        ("запрети сайту Лента показывать всплывающие окна", "prevent Feed from showing popups", ("лента", "feed"), False),
        ("отключи блокировку всплывающих окон для сайта Карты", "turn off the popup blocker for Maps", ("карты", "maps"), True),
        ("включи блокировку всплывающих окон на сайте Кино", "enable popup blocking on the Cinema website", ("кино", "cinema"), False),
        ("для сайта Новости включи разрешение на всплывающие окна", "grant popup permission to the News site", ("новости", "news"), True),
        ("отзови у сайта Рынок разрешение на всплывающие окна", "revoke popup permission for Market", ("рынок", "market"), False),
        ("разреши уведомления от сайта Новости", "allow notifications from the News website"),
        ("закрой всплывающее окно на сайте Почта", "close the popup on the Mail site"),
        ("проверь заблокированы ли всплывающие окна на сайте Форум", "check if popups are blocked on Forum"),
        ("запрети всплывающие окна на всех сайтах", "block popups on all websites"),
        ("разреши всплывающие окна на сайте Рынок нет отбой", "allow popups on Market actually cancel that"),
        ("не блокируй всплывающие окна на сайте Карты", "don't block popup windows on Maps"),
    ),
    "site_external_cookies": (
        ("разреши сторонние куки на сайте Форум", "allow third party cookies on Forum", ("форум", "forum"), True),
        ("запрети сторонние файлы cookie для сайта Почта", "block third party cookies on the Mail website", ("почта", "mail"), False),
        ("дай сайту Кино использовать куки других сайтов", "let Cinema use cookies from other sites", ("кино", "cinema"), True),
        ("на сайте Карты блокируй сторонние куки", "on Maps prevent third party cookies", ("карты", "maps"), False),
        ("отключи блокировку сторонних куки на сайте Афиша", "disable third party cookie blocking on Events", ("афиша", "events"), True),
        ("включи запрет сторонних куки для сайта Рынок", "enable the third party cookie block for Market", ("рынок", "market"), False),
        ("на сайте Лента включи сторонние файлы cookie", "turn on third party cookies for Feed", ("лента", "feed"), True),
        ("выключи сторонние куки на сайте Новости", "turn off third party cookies on News", ("новости", "news"), False),
        ("очисти куки сайта Почта", "clear cookies from the Mail site"),
        ("проверь разрешены ли сторонние куки на сайте Кино", "check whether Cinema allows third party cookies"),
        ("покажи все куки сайта Карты", "show all cookies for Maps"),
        ("блокируй сторонние куки во всём браузере", "block third party cookies across the browser"),
        ("запрети сторонние куки на сайте Форум нет погоди", "block third party cookies on Forum no wait"),
        ("не разрешай сторонние куки на сайте Рынок", "don't allow third party cookies on Market"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel24/menus-v1")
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
