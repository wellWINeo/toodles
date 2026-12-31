"""Paired RU/EN requests held out from experiment 28 development."""
import random

from benchmarks.catalog28 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "raise_virtual_hand": (
        ("подними мне руку на видеовстрече", "raise my hand in the video meeting"),
        ("я хочу высказаться нажми поднять руку", "I want to speak hit raise hand"),
        ("попроси слова за меня на конференции", "request the floor for me in the conference"),
        ("покажи всем в звонке что у меня поднята рука", "show everyone on the call that my hand is up"),
        ("включи значок поднятой руки рядом с моим именем", "put the raised hand icon next to my name"),
        ("можешь поднять мою виртуальную руку", "can you put my virtual hand up"),
        ("на совещании дай знать что я прошу слова", "let the meeting know I'd like the floor"),
        ("у меня вопрос руку вверх пожалуйста", "I've got a question hand up please"),
        ("кто первым поднял руку на встрече", "who raised their hand first in the meeting"),
        ("отправь в чат значок поднятой руки", "send a raised hand emoji in the chat"),
        ("напомни мне поднять руку после доклада", "remind me to raise my hand after the talk"),
        ("разреши участникам поднимать руки", "let participants raise their hands"),
        ("подними мне руку хотя подожди я ещё думаю", "raise my hand actually hold on I'm still thinking"),
        ("пока не поднимай мою руку на встрече", "don't raise my hand in the meeting yet"),
    ),
    "lower_virtual_hand": (
        ("опусти мою виртуальную руку", "lower my virtual hand"),
        ("убери у меня значок поднятой руки", "take the raised hand icon off my name"),
        ("на звонке нажми опустить руку", "hit lower hand on the call"),
        ("я уже высказался можно опустить руку", "I've had my say put my hand down now"),
        ("сними мой запрос на слово в конференции", "withdraw my request to speak in the conference"),
        ("руку на встрече мне опусти пожалуйста", "please put my hand down in the meeting"),
        ("сними с меня отметку что рука поднята", "clear my raised hand indicator"),
        ("вопрос отпал убери мою руку в видеочате", "my question's been answered lower my hand in the video chat"),
        ("опусти руки всем участникам", "lower everyone's hands"),
        ("выключи у меня микрофон на встрече", "mute my mic in the meeting"),
        ("проверь опущена ли у меня рука", "check if my hand is down"),
        ("запрети поднимать руки во время доклада", "disable hand raising during the talk"),
        ("опусти мою руку нет я ещё хочу спросить", "put my hand down no I still have a question"),
        ("не убирай значок поднятой руки у меня", "don't clear my raised hand icon"),
    ),
    "scan_fronts": (
        ("отсканируй листы с одной стороны", "scan the sheets on one side only"),
        ("запусти одностороннее сканирование", "start a single sided scan"),
        ("сними скан только с лицевой стороны каждой страницы", "scan just the front of each page"),
        ("на обороте пусто сканируй только спереди", "the backs are blank just scan the fronts"),
        ("прогони эту пачку через сканер в одностороннем режиме", "run this stack through the scanner in simplex mode"),
        ("хочу сканы лицевой стороны всех листов в лотке", "I want scans of the fronts of all sheets in the tray"),
        ("сканируй документы без оборотной стороны", "scan the documents and skip the backs"),
        ("на сканере выбери одну сторону и начинай", "select one sided on the scanner and go"),
        ("отсканируй только оборотную сторону листов", "scan only the backs of the sheets"),
        ("распечатай сканы на одной стороне бумаги", "print the scans on one side of the paper"),
        ("сделай одностороннее сканирование режимом по умолчанию", "make single sided scanning the default"),
        ("вытащи первый лист из сканера", "eject the first sheet from the scanner"),
        ("сканируй с одной стороны стой там ещё печать сзади", "scan one side wait there's a stamp on the back"),
        ("не запускай одностороннее сканирование", "don't start a single sided scan"),
    ),
    "scan_both_sides": (
        ("отсканируй эти бумаги с обеих сторон", "scan both sides of these papers"),
        ("начни двустороннее сканирование", "start a duplex scan"),
        ("сканируй каждый лист и с лица и с оборота", "scan each sheet front and back"),
        ("мне нужны сканы обеих сторон документов", "I need scans of both sides of the documents"),
        ("прогони пачку на сканере в режиме дуплекс", "run the stack through the scanner in duplex mode"),
        ("сними с каждого листа по два скана с разных сторон", "get a scan of each side of every sheet"),
        ("сканируй стопку вместе с оборотной стороной", "scan the stack including the reverse of each page"),
        ("бумаги в лотке запускай сканирование с двух сторон", "the papers are in the tray start a two sided scan"),
        ("умеет ли сканер сканировать с двух сторон", "does this scanner support double sided scanning"),
        ("сделай двустороннюю копию на ксероксе", "make a double sided photocopy"),
        ("раздели двусторонний скан на два файла", "split the duplex scan into two files"),
        ("покажи последний скан оборотной стороны", "show the last scan of the back page"),
        ("запусти двустороннее сканирование нет сначала расправлю листы", "start a duplex scan no let me straighten the pages first"),
        ("не сканируй бумаги с двух сторон", "don't scan both sides of the papers"),
    ),
    "element_symbol": (
        ("какой химический символ у золота", "what's the chemical symbol for gold", ("золота", "gold")),
        ("как обозначают медь в таблице Менделеева", "how is copper written in the periodic table", ("медь", "copper")),
        ("скажи какой буквой обозначается кислород", "which letter stands for oxygen", ("кислород", "oxygen")),
        ("напомни мне символ натрия", "remind me of the symbol for sodium", ("натрия", "sodium")),
        ("серебро как его сокращают в химии", "silver what's the abbreviation in chemistry", ("серебро", "silver")),
        ("покажи обозначение железа как химического элемента", "show me the element symbol for iron", ("железа", "iron")),
        ("мне нужен химический знак для калия", "I need the chemical symbol for potassium", ("калия", "potassium")),
        ("свинец какими буквами он записывается в таблице", "lead which letters represent it on the periodic table", ("свинец", "lead")),
        ("что означает символ Fe в химии", "which element does Fe stand for"),
        ("как по латыни называется серебро", "what is the Latin name for silver"),
        ("вставь символ кислорода в формулу", "insert the symbol for oxygen into the formula"),
        ("назови все элементы с однобуквенным символом", "list all elements with a single letter symbol"),
        ("найди обозначение золота а ладно уже вспомнил", "look up the symbol for gold never mind I remember now"),
        ("не подсказывай мне символ натрия", "don't tell me the symbol for sodium"),
    ),
    "element_number": (
        ("какой порядковый номер у меди", "what is the atomic number of copper", ("меди", "copper")),
        ("под каким номером в таблице Менделеева стоит калий", "what number is potassium on the periodic table", ("калий", "potassium")),
        ("посмотри атомный номер свинца", "look up the atomic number for lead", ("свинца", "lead")),
        ("сколько протонов в ядре атома железа", "how many protons are in the nucleus of an iron atom", ("железа", "iron")),
        ("золото скажи его номер в периодической таблице", "gold tell me its number in the periodic table", ("золото", "gold")),
        ("напомни мне номер элемента натрий", "remind me of the element number for sodium", ("натрий", "sodium")),
        ("каково атомное число кислорода", "what's the atomic number for oxygen", ("кислорода", "oxygen")),
        ("найди серебро в таблице и назови его порядковый номер", "find silver in the table and read out its atomic number", ("серебро", "silver")),
        ("какая атомная масса у серебра", "what's the atomic mass of silver"),
        ("скажи номер группы в которой стоит натрий", "give me the number of the group that contains sodium"),
        ("у какого элемента порядковый номер 8", "which element has atomic number 8"),
        ("упорядочи элементы по атомным номерам", "sort the elements by atomic number"),
        ("скажи порядковый номер меди погоди я сам", "tell me the atomic number of copper wait I'll do it myself"),
        ("не показывай номер железа в таблице Менделеева", "don't show me the number for iron on the periodic table"),
    ),
    "menu_with_ingredient": (
        ("покажи в меню всё что есть с грибами", "show me everything on the menu with mushrooms", ("грибами", "mushrooms")),
        ("что в этом ресторане готовят из курицы", "what do they make with chicken at this restaurant", ("курицы", "chicken")),
        ("отбери только блюда где есть сыр", "filter down to dishes that contain cheese", ("сыр", "cheese")),
        ("хочется рыбы найди такие блюда в меню", "I feel like fish find dishes with it on the menu", ("рыбы", "fish")),
        ("из меню оставь мне варианты с рисом", "keep the options with rice on the menu for me", ("рисом", "rice")),
        ("в каких блюдах тут есть тыква", "which dishes here include pumpkin", ("тыква", "pumpkin")),
        ("давай посмотрим блюда с фасолью в этом заведении", "let's see the dishes with beans at this place", ("фасолью", "beans")),
        ("выведи позиции меню где в составе орехи", "bring up menu items that have nuts in them", ("орехи", "nuts")),
        ("добавь сыр к моему заказу", "add cheese to my order"),
        ("как готовить рис с грибами", "how do I cook rice with mushrooms"),
        ("в этом супе есть курица", "is there chicken in this soup"),
        ("найди рядом рестораны где готовят рыбу", "find nearby restaurants that serve fish"),
        ("покажи блюда с тыквой нет передумала", "show me dishes with pumpkin no I changed my mind"),
        ("не ищи в меню блюда с фасолью", "don't look for dishes with beans on the menu"),
    ),
    "menu_without_ingredient": (
        ("оставь в меню только блюда без орехов", "keep only dishes without nuts on the menu", ("орехов", "nuts")),
        ("что здесь можно заказать без сыра", "what can I order here without cheese", ("сыра", "cheese")),
        ("скрой все блюда с рисом", "hide all dishes with rice", ("рисом", "rice")),
        ("покажи из меню то где нет грибов", "show me the items on the menu that have no mushrooms", ("грибов", "mushrooms")),
        ("исключи из списка блюда в которые входит курица", "exclude dishes that contain chicken from the list", ("курица", "chicken")),
        ("подбери мне варианты из меню без тыквы", "find me some menu options without pumpkin", ("тыквы", "pumpkin")),
        ("убери из выдачи всё что содержит фасоль", "leave anything containing beans out of the results", ("фасоль", "beans")),
        ("отфильтруй меню так чтобы остались блюда без рыбы", "filter the menu to show only dishes with no fish", ("рыбы", "fish")),
        ("попроси сделать мой салат без орехов", "ask them to make my salad without nuts"),
        ("отмени заказ рыбы", "cancel my order of fish"),
        ("можно в этом блюде заменить рис на фасоль", "can I substitute beans for rice in this dish"),
        ("сбрось фильтры по составу блюд в меню", "clear the menu ingredient filters"),
        ("скрой блюда с грибами нет давай оставим", "hide the dishes with mushrooms no let's keep them"),
        ("не исключай из меню блюда с сыром", "don't exclude dishes with cheese from the menu"),
    ),
    "race_finish_time": (
        ("за сколько пробежал дистанцию участник 73", "how long did runner 73 take to complete the course", 73),
        ("скажи время на финише у номера 406", "give me the finish time for bib 406", 406),
        ("какое итоговое время показал бегун под номером 218", "what was the final time for runner number 218", 218),
        ("посмотри за сколько финишировал номер 95", "see how fast number 95 finished the race", 95),
        ("участник забега 542 мне нужно его время", "bib 542 I need their race time", 542),
        ("сколько времени ушло на забег у номера 137", "how much time did number 137 spend running the race", 137),
        ("для стартового номера 64 найди время прохождения трассы", "look up the time to cover the course for bib 64", 64),
        ("покажи результат бегуна 329 в часах минутах и секундах", "show runner 329's result in hours minutes and seconds", 329),
        ("за сколько номер 73 пробежал первый километр", "what was the first kilometer split for bib 73"),
        ("во сколько стартовал участник 218", "when did runner 218 start"),
        ("сравни время бегунов 64 и 95", "compare the times for runners 64 and 95"),
        ("покажи рекорд трассы по времени", "show me the course record time"),
        ("скажи время бегуна 406 стой я перепутал номер", "give me the time for runner 406 wait I got the number wrong"),
        ("не показывай время на финише у номера 137", "don't show the finish time for bib 137"),
    ),
    "race_finish_place": (
        ("какое место занял в забеге номер 218", "what place did number 218 take in the race", 218),
        ("каким по счёту пришёл к финишу участник 73", "where did runner 73 finish in the field", 73),
        ("проверь итоговую позицию бегуна с номером 329", "check the finishing position for runner number 329", 329),
        ("посмотри какое место у стартового номера 64", "see what place bib 64 came in", 64),
        ("номер 137 на каком он месте в общем зачёте забега", "number 137 where did they rank overall in the race", 137),
        ("назови место на финише для бегуна 542", "tell me the finishing place for runner 542", 542),
        ("сколькое место в протоколе забега у номера 406", "where does bib 406 rank in the final race results", 406),
        ("под каким номером в итоговом рейтинге бегун 95", "what's the final ranking for runner 95", 95),
        ("кто занял первое место в забеге", "who came first in the race"),
        ("на каком месте был бегун 218 в середине дистанции", "what position was runner 218 in at the halfway point"),
        ("покажи место бегуна 64 только в его возрастной группе", "show runner 64's place just within their age group"),
        ("кто финишировал сразу после номера 73", "who finished right after bib 73"),
        ("найди место бегуна 95 нет уже вижу", "find runner 95's ranking no I see it now"),
        ("не говори какое место занял номер 329", "don't tell me what place number 329 came in"),
    ),
    "lawn_watering_duration": (
        ("пусть каждый полив газона длится 12 минут", "let each lawn watering cycle last 12 minutes", 12),
        ("настрой дождеватели на 20 минут за раз", "set the sprinklers to run for 20 minutes at a time", 20),
        ("на газоне длительность полива 8 минут поставь", "set the lawn watering duration to 8 minutes", 8),
        ("хочу чтобы газон поливался по 15 минут", "I want the lawn watered for 15 minutes each time", 15),
        ("сократи время работы разбрызгивателей до 6 минут за цикл", "cut the sprinkler run time to 6 minutes per cycle", 6),
        ("увеличь продолжительность полива травы до 25 минут", "increase the grass watering time to 25 minutes", 25),
        ("в расписании полива газона укажи по 10 минут", "put 10 minutes per run on the lawn watering schedule", 10),
        ("каждый раз поливай лужайку по 18 минут пожалуйста", "please water the lawn for 18 minutes each time", 18),
        ("запусти полив газона через 20 минут", "start watering the lawn in 20 minutes"),
        ("продли полив газона на 8 минут", "extend lawn watering by 8 minutes"),
        ("сколько минут ещё будут работать дождеватели", "how many minutes are left on the sprinklers"),
        ("останови полив газона прямо сейчас", "stop watering the lawn right now"),
        ("поливай газон по 15 минут а нет оставь как было", "water the lawn for 15 minutes per cycle actually leave it as it was"),
        ("не меняй длительность полива газона на 12 минут", "don't change the lawn watering duration to 12 minutes"),
    ),
    "lawn_watering_frequency": (
        ("поливай газон раз в 3 дня", "water the lawn every 3 days", 3),
        ("пусть дождеватели включаются каждые 2 дня", "have the sprinklers come on every 2 days", 2),
        ("периодичность полива газона поставь раз в 7 дней", "set the lawn watering frequency to once every 7 days", 7),
        ("для лужайки задай интервал между поливами 4 дня", "set a 4 day interval between lawn waterings", 4),
        ("запускай разбрызгиватели раз в 5 дней", "run the sprinklers once every 5 days", 5),
        ("пусть в расписании полив травы повторяется каждые 10 дней", "schedule the grass to be watered every 10 days", 10),
        ("сделай так чтобы газон поливался раз в 6 дней", "make sure the lawn gets watered once every 6 days", 6),
        ("измени период полива газона на 8 дней", "change the lawn watering interval to 8 days", 8),
        ("приостанови полив газона на 3 дня", "pause lawn watering for 3 days"),
        ("по каким дням сейчас включаются дождеватели", "which days do the sprinklers run now"),
        ("поливай газон только по будням", "water the lawn only on weekdays"),
        ("перенеси следующий полив лужайки на 2 дня позже", "move the next lawn watering back by 2 days"),
        ("включай дождеватели каждые 4 дня хотя нет отбой", "run the sprinklers every 4 days actually scratch that"),
        ("не ставь полив газона раз в 7 дней", "don't set lawn watering to every 7 days"),
    ),
    "course_minimum": (
        ("поставь минимум 8 человек на курсе живописи", "set a minimum of 8 students for painting", ("живописи", "painting"), 8),
        ("на йогу набирай группы от 6 человек", "form yoga classes of at least 6 people", ("йогу", "yoga"), 6),
        ("пусть курс фотографии стартует только если запишутся хотя бы 10 учеников", "only start the photography course if at least 10 students enroll", ("фотографии", "photography"), 10),
        ("для занятий по шахматам задай нижнюю границу группы в 4 ученика", "set the lower limit for chess classes to 4 students", ("шахматам", "chess"), 4),
        ("минимальный размер группы по кулинарии сделай 12 человек", "make the minimum class size for cooking 12 people", ("кулинарии", "cooking"), 12),
        ("на курсе дизайна в группе должно быть не меньше 7 человек", "require no fewer than 7 people per design class", ("дизайна", "design"), 7),
        ("для курса по робототехнике снизь минимум до 5 учеников", "lower the minimum enrollment for robotics to 5 students", ("робототехнике", "robotics"), 5),
        ("повысь порог набора на танцы до 9 человек в группе", "raise the enrollment minimum for dance to 9 per class", ("танцы", "dance"), 9),
        ("какой минимум учеников сейчас на курсе дизайна", "what's the current minimum enrollment for design"),
        ("снизь минимальную стоимость курса живописи до 8 тысяч", "lower the minimum price of the painting course to 8 thousand"),
        ("установи минимальный возраст для шахмат 6 лет", "set the minimum age for chess to 6 years"),
        ("отмени занятие по йоге если запишется меньше 4 человек", "cancel the yoga session if fewer than 4 people sign up"),
        ("минимум на кулинарии сделай 10 нет пока не трогай", "set the minimum for cooking to 10 no hold off for now"),
        ("не меняй минимум на курсе фотографии на 7 человек", "don't change the photography course minimum to 7 students"),
    ),
    "course_maximum": (
        ("ограничь группу на курсе дизайна 15 учениками", "limit the design class to 15 students", ("дизайна", "design"), 15),
        ("на занятия по танцам бери не больше 20 человек в группу", "take no more than 20 people per dance class", ("танцам", "dance"), 20),
        ("для курса робототехники поставь максимум 12 учеников", "set a maximum of 12 students for robotics", ("робототехники", "robotics"), 12),
        ("на йоге увеличь число мест в группе до 18", "increase yoga class capacity to 18", ("йоге", "yoga"), 18),
        ("набор на курс живописи закрой как только запишутся 10 человек", "close enrollment for painting once 10 people sign up", ("живописи", "painting"), 10),
        ("на кулинарии пусть в группе будет до 14 человек", "allow up to 14 people per cooking class", ("кулинарии", "cooking"), 14),
        ("установи верхний предел для группы по шахматам в 16 человек", "set an upper limit of 16 people for chess classes", ("шахматам", "chess"), 16),
        ("сократи максимальный размер группы по фотографии до 8 учеников", "cut the maximum photography class size to 8 students", ("фотографии", "photography"), 8),
        ("сколько ещё мест осталось на курсе робототехники", "how many spots are left in the robotics course"),
        ("запиши группу из 15 человек на танцы", "enroll a group of 15 people in dance"),
        ("ограничь курс кулинарии 12 занятиями", "limit the cooking course to 12 sessions"),
        ("покажи все курсы где максимум 10 человек в группе", "list all courses with a class limit of 10 people"),
        ("на йоге поставь максимум 14 человек хотя нет оставь как есть", "cap yoga classes at 14 actually leave it as it is"),
        ("не ограничивай группу по шахматам 8 учениками", "don't limit the chess class to 8 students"),
    ),
    "keyboard_autocorrect": (
        ("включи автокоррекцию на английской клавиатуре", "enable autocorrect on the English keyboard", ("английской", "english"), True),
        ("отключи исправление опечаток в русской раскладке", "turn off typo correction on the Russian layout", ("русской", "russian"), False),
        ("когда пишу на испанском пусть клавиатура сама исправляет ошибки", "let the keyboard fix typos automatically when I type in Spanish", ("испанском", "spanish"), True),
        ("убери автозамену ошибок при наборе на немецком", "stop correcting mistakes automatically when I type in German", ("немецком", "german"), False),
        ("для французского языка активируй автоматическое исправление слов", "switch on automatic word correction for French", ("французского", "french"), True),
        ("перестань поправлять мои опечатки на итальянском", "stop fixing my typos in Italian", ("итальянском", "italian"), False),
        ("хочу чтобы в польской раскладке опечатки исправлялись автоматически", "I want typos fixed automatically on the Polish keyboard", ("польской", "polish"), True),
        ("выключи автокоррекцию для набора на турецком", "disable autocorrect for typing in Turkish", ("турецком", "turkish"), False),
        ("исправь опечатки в этом письме на английском", "correct the typos in this English email"),
        ("отключи подсказки слов в немецкой раскладке", "switch off word suggestions on the German keyboard"),
        ("автокоррекция для испанского сейчас включена", "is autocorrect on for Spanish right now"),
        ("добавь это слово в словарь русской клавиатуры", "add this word to the Russian keyboard dictionary"),
        ("включи автокоррекцию для польского стой я передумал", "enable Polish autocorrect wait I've changed my mind"),
        ("не отключай исправление опечаток на французском", "don't disable typo correction for French"),
    ),
    "keyboard_auto_capitals": (
        ("включи автоматическую заглавную букву в начале предложений на немецком", "enable automatic capitalization at the start of sentences in German", ("немецком", "german"), True),
        ("на английской клавиатуре отключи автоматические заглавные после точки", "turn off automatic capitals after a period on the English keyboard", ("английской", "english"), False),
        ("при наборе на итальянском начинай каждое предложение с большой буквы", "start each sentence with a capital when I type in Italian", ("итальянском", "italian"), True),
        ("убери автокапитализацию предложений для турецкой раскладки", "disable automatic sentence capitalization for the Turkish layout", ("турецкой", "turkish"), False),
        ("пусть русская клавиатура сама делает первую букву предложения заглавной", "have the Russian keyboard capitalize the first letter of each sentence automatically", ("русская", "russian"), True),
        ("перестань автоматически ставить большую букву в начале фразы на польском", "stop automatically capitalizing the start of a sentence in Polish", ("польском", "polish"), False),
        ("для испанского включи автоматический переход на заглавную после точки", "switch on automatic capitals after a period for Spanish", ("испанского", "spanish"), True),
        ("выключи заглавные в начале предложения при печати на французском", "switch off sentence capitals when typing in French", ("французском", "french"), False),
        ("поменяй первую букву этого предложения на заглавную в немецком тексте", "capitalize the first letter of this sentence in the German text"),
        ("включи постоянный верхний регистр на английской клавиатуре", "turn on caps lock on the English keyboard"),
        ("почему после точки на итальянском получается большая буква", "why do I get a capital after a period in Italian"),
        ("начинай каждое слово на испанском с заглавной буквы", "capitalize every word in Spanish"),
        ("отключи автоматическую заглавную в русской раскладке погоди отбой", "turn off automatic capitals in Russian hang on cancel that"),
        ("не включай заглавные после точки на польской клавиатуре", "don't enable capitals after a period on the Polish keyboard"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel28/menus-v1")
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
