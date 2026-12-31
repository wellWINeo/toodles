"""Paired RU/EN requests held out from experiment 33 development."""
import random

from benchmarks.catalog33 import catalog


# Each action has eight supported requests, four unsupported alternatives,
# one cancellation and one prohibition. Only strings need localized labels.
_QUERIES = {
    "enable_airplane_mode": (
        ("включи на телефоне режим полёта", "turn on airplane mode on my phone"),
        ("переведи телефон в авиарежим", "put my phone in flight mode"),
        ("мы взлетаем включи режим самолёта", "we're taking off switch on airplane mode"),
        ("хочу чтобы на смартфоне был включён режим полёта", "I want flight mode enabled on my smartphone"),
        ("активируй авиарежим пожалуйста", "please activate airplane mode"),
        ("давай перейдём в режим полёта", "let's go into flight mode"),
        ("можешь включить режим самолёта на мобильном", "could you put my mobile in airplane mode"),
        ("пора переключить телефон в режим полёта", "time to switch the phone to flight mode"),
        ("проверь включён ли на телефоне режим полёта", "check whether airplane mode is on"),
        ("добавь кнопку авиарежима в быстрые настройки", "add an airplane mode button to quick settings"),
        ("переведи телефон в беззвучный режим", "put my phone on silent"),
        ("расскажи как включить режим полёта вручную", "tell me how to enable airplane mode manually"),
        ("включи авиарежим стой мне ещё должны позвонить", "turn on airplane mode wait I'm still expecting a call"),
        ("не переключай телефон в режим полёта", "don't switch the phone to flight mode"),
    ),
    "disable_airplane_mode": (
        ("отключи режим полёта на смартфоне", "disable flight mode on the smartphone"),
        ("выведи телефон из авиарежима", "take the phone out of airplane mode"),
        ("мы уже сели выключай режим самолёта", "we've landed now turn airplane mode off"),
        ("пора выйти из режима полёта", "time to come out of flight mode"),
        ("убери на мобильном режим самолёта", "get my mobile out of airplane mode"),
        ("можно уже отключить авиарежим", "can you switch off airplane mode now"),
        ("верни телефон из режима полёта в обычный режим", "switch my phone from flight mode back to normal"),
        ("выключи пожалуйста режим полёта", "please turn off flight mode"),
        ("выключи на телефоне режим энергосбережения", "turn off power saving mode on my phone"),
        ("скрой значок режима полёта в строке состояния", "hide the airplane mode icon in the status bar"),
        ("как выйти из авиарежима на телефоне", "how do I get my phone out of airplane mode"),
        ("включи вайфай в режиме полёта", "turn on wifi while in airplane mode"),
        ("отключи режим самолёта нет оставь как есть", "turn off airplane mode no leave it as it is"),
        ("пока не выключай авиарежим", "don't turn off flight mode yet"),
    ),
    "merge_cells": (
        ("объедини выделенные ячейки таблицы", "merge the selected spreadsheet cells"),
        ("сделай из этих ячеек одну большую", "make these cells into one large cell"),
        ("склей все ячейки в выделенном диапазоне", "join all the cells in the selected range"),
        ("хочу одну ячейку на всю выделенную область", "I want one cell covering the whole selection"),
        ("в таблице соедини выбранные ячейки в одну", "combine the chosen cells into one in the spreadsheet"),
        ("давай объединим эти ячейки", "let's merge these cells"),
        ("вот этот блок ячеек сделай одной ячейкой", "turn this block of cells into a single cell"),
        ("можешь слить вместе ячейки которые я выделил", "can you merge the cells I highlighted"),
        ("склей текст из выделенных ячеек через запятую", "join the text from the selected cells with commas"),
        ("объедини эти листы таблицы в один", "merge these spreadsheet tabs into one sheet"),
        ("выдели все объединённые ячейки", "select all merged cells"),
        ("нарисуй общую рамку вокруг этих ячеек", "draw a border around this group of cells"),
        ("объедини эти ячейки хотя нет они нужны по отдельности", "merge these cells actually I need them separate forget it"),
        ("не объединяй выбранные ячейки", "don't merge the selected cells"),
    ),
    "unmerge_cells": (
        ("отмени объединение этих ячеек", "unmerge these cells"),
        ("разъедини ячейки в выделенной области", "unmerge the cells in the selected area"),
        ("раздели эту объединённую ячейку обратно", "split this merged cell back up"),
        ("в таблице сними объединение с выделенных ячеек", "remove the merge from the selected spreadsheet cells"),
        ("хочу чтобы эти склеенные ячейки снова стали отдельными", "I want these merged cells to be separate again"),
        ("верни исходные ячейки из этой объединённой", "restore the original cells that were merged here"),
        ("вот тут разъедини склеенные ячейки пожалуйста", "please separate the joined cells here"),
        ("можешь разбить объединённую ячейку на исходные", "can you split the merged cell into its original cells"),
        ("раздели текст в ячейке по пробелам", "split the text in the cell at spaces"),
        ("убери заливку с объединённой ячейки", "clear the fill color of the merged cell"),
        ("проверь объединены ли эти ячейки", "check whether these cells are merged"),
        ("покажи как отменить объединение ячеек с клавиатуры", "show me the keyboard shortcut to unmerge cells"),
        ("разъедини эти ячейки нет я передумала", "unmerge these cells no I changed my mind"),
        ("не снимай объединение с этих ячеек", "don't unmerge these cells"),
    ),
    "mineral_hardness": (
        ("какая твёрдость у кварца", "what's the hardness of quartz", ("кварца", "quartz")),
        ("насколько твёрдый топаз по шкале Мооса", "how hard is topaz on the Mohs scale", ("топаз", "topaz")),
        ("найди твёрдость флюорита", "look up the hardness of fluorite", ("флюорита", "fluorite")),
        ("где на шкале твёрдости находится алмаз", "where does diamond fall on the hardness scale", ("алмаз", "diamond")),
        ("сколько баллов по Моосу у кальцита", "what's the Mohs rating for calcite", ("кальцита", "calcite")),
        ("подскажи твёрдость минерала корунд", "tell me how hard the mineral corundum is", ("корунд", "corundum")),
        ("какую твёрдость имеет циркон", "what hardness does zircon have", ("циркон", "zircon")),
        ("хочу узнать твёрдость апатита по Моосу", "I'd like to know the Mohs hardness of apatite", ("апатита", "apatite")),
        ("какая плотность у кварца", "what's the density of quartz"),
        ("как проверить твёрдость топаза дома", "how can I test the hardness of topaz at home"),
        ("покажи всю шкалу твёрдости Мооса", "show me the full Mohs hardness scale"),
        ("при какой температуре плавится корунд", "at what temperature does corundum melt"),
        ("поищи твёрдость циркона а нет я уже нашёл", "look up the hardness of zircon never mind I found it"),
        ("не ищи твёрдость алмаза по Моосу", "don't look up the Mohs hardness of diamond"),
    ),
    "mineral_colors": (
        ("каких цветов бывает флюорит", "what colors does fluorite come in", ("флюорит", "fluorite")),
        ("расскажи про окраску кальцита", "tell me about the colors of calcite", ("кальцита", "calcite")),
        ("какого цвета в природе встречается топаз", "what colors does topaz occur in naturally", ("топаз", "topaz")),
        ("перечисли возможные оттенки кварца", "list the possible shades of quartz", ("кварца", "quartz")),
        ("какие цвета характерны для апатита", "what colors are typical of apatite", ("апатита", "apatite")),
        ("хочу узнать какого цвета бывает корунд", "I want to know what colors corundum can be", ("корунд", "corundum")),
        ("подскажи какие бывают алмазы по цвету", "tell me which colors diamonds come in", ("алмазы", "diamonds")),
        ("а циркон каких бывает оттенков", "what shades can zircon come in", ("циркон", "zircon")),
        ("почему кварц меняет цвет при нагревании", "why does quartz change color when heated"),
        ("покажи фото голубого топаза", "show me a picture of blue topaz"),
        ("какого цвета черту оставляет флюорит", "what color streak does fluorite leave"),
        ("где добывают цветные алмазы", "where are colored diamonds mined"),
        ("назови цвета корунда ладно отбой", "list the colors of corundum oh forget it"),
        ("не рассказывай про окраску апатита", "don't tell me about the colors of apatite"),
    ),
    "courses_by_subject": (
        ("найди курсы по фотографии", "find photography courses", ("фотографии", "photography")),
        ("хочу изучать психологию подбери курсы", "I want to study psychology find me some courses", ("психологию", "psychology")),
        ("где можно пройти курс по бухгалтерии", "where can I take a course in accounting", ("бухгалтерии", "accounting")),
        ("покажи какие есть курсы рисования", "show me what drawing classes are available", ("рисования", "drawing")),
        ("есть в каталоге курсы по астрономии", "anything on astronomy in the course catalog", ("астрономии", "astronomy")),
        ("посмотри какие есть курсы по маркетингу", "see what marketing courses are on offer", ("маркетингу", "marketing")),
        ("мне бы найти курсы керамики", "I'd like to find some pottery classes", ("керамики", "pottery")),
        ("подбери мне курс по статистике из каталога", "pick out a statistics course for me from the course list", ("статистике", "statistics")),
        ("запиши меня на курс фотографии", "enroll me in the photography course"),
        ("найди учебник по статистике", "find a statistics textbook"),
        ("покажи мои оценки за курс психологии", "show my grades for the psychology course"),
        ("отмени мою запись на курсы керамики", "cancel my enrollment in the pottery class"),
        ("поищи курсы рисования нет давай в другой раз", "find drawing classes actually let's do that another time"),
        ("не подбирай мне курсы по маркетингу", "don't look for marketing courses for me"),
    ),
    "courses_by_language": (
        ("найди курсы где преподают на испанском", "find courses taught in Spanish", ("испанском", "spanish")),
        ("покажи все курсы с лекциями на итальянском", "show all courses with lectures in Italian", ("итальянском", "italian")),
        ("какие курсы ведут на немецком языке", "which courses are taught in German", ("немецком", "german")),
        ("язык обучения французский подбери мне курсы", "find me courses where the language of instruction is French", ("французский", "french")),
        ("есть курсы с преподаванием на корейском", "are there any classes taught in Korean", ("корейском", "korean")),
        ("из каталога курсов выбери те что читают на английском", "filter the course catalog to classes taught in English", ("английском", "english")),
        ("поищи курсы где занятия проходят на португальском", "look for courses where classes are conducted in Portuguese", ("португальском", "portuguese")),
        ("хочу пройти курс на японском языке какие есть варианты", "what are my options for courses delivered in Japanese", ("японском", "japanese")),
        ("поменяй язык сайта с курсами на испанский", "change the course website language to Spanish"),
        ("переведи описание курса на корейский", "translate the course description into Korean"),
        ("какие языки преподавания есть у этого курса", "what languages is this course taught in"),
        ("включи для лекций субтитры на немецком", "turn on German subtitles for the lectures"),
        ("найди курсы на итальянском стоп уже не надо", "find courses taught in Italian wait never mind"),
        ("не ищи курсы с преподаванием на французском", "don't search for courses taught in French"),
    ),
    "add_breakpoint": (
        ("поставь точку останова на строке 42", "set a breakpoint on line 42", 42),
        ("в отладчике добавь брейкпоинт на строку 118", "add a breakpoint at line 118 in the debugger", 118),
        ("отметь строку 73 точкой останова", "mark line 73 with a breakpoint", 73),
        ("хочу чтобы отладчик останавливался на строке 9", "I want the debugger to break at line 9", 9),
        ("на строку номер 26 поставь брейкпоинт", "put a breakpoint on line number 26", 26),
        ("нужна ещё одна точка останова в строке 154", "I need another breakpoint at line 154", 154),
        ("сделай так чтобы при отладке мы каждый раз останавливались на строке 61", "make the debugger stop every time we hit line 61", 61),
        ("можешь поставить точку останова в строке 35 этого файла", "could you set a breakpoint at line 35 of this file", 35),
        ("перейди к строке 42 в редакторе кода", "go to line 42 in the code editor"),
        ("проверь есть ли точка останова на строке 9", "check for a breakpoint on line 9"),
        ("добавь строку 26 в закладки редактора", "bookmark line 26 in the editor"),
        ("поставь точку останова на входе в текущую функцию", "set a breakpoint at the entry to the current function"),
        ("поставь брейкпоинт на строке 35 отбой он там уже есть", "add a breakpoint on line 35 never mind there's one there already"),
        ("не добавляй точку останова в строке 73", "don't add a breakpoint at line 73"),
    ),
    "remove_breakpoint": (
        ("сними точку останова со строки 81", "remove the breakpoint from line 81", 81),
        ("на строке 17 удали брейкпоинт", "delete the breakpoint on line 17", 17),
        ("убери из отладчика точку останова на строке 94", "clear the debugger breakpoint at line 94", 94),
        ("мне больше не нужна точка останова на строке 112 убери её", "I no longer need the breakpoint on line 112 remove it", 112),
        ("сотри точку останова в строке 28", "clear the breakpoint on line 28", 28),
        ("давай избавимся от брейкпоинта в строке 6", "let's get rid of the breakpoint at line 6", 6),
        ("точку останова на строке 53 можно удалить", "you can delete the breakpoint at line 53", 53),
        ("убери пожалуйста брейкпоинт со строки номер 137", "please take the breakpoint off line number 137", 137),
        ("временно отключи точку останова на строке 81 без удаления", "temporarily disable the breakpoint at line 81 without deleting it"),
        ("убери все точки останова в файле", "clear all breakpoints in the file"),
        ("удали строку 94 из кода", "delete line 94 from the code"),
        ("сними условие у точки останова в строке 28", "remove the condition from the breakpoint on line 28"),
        ("сними брейкпоинт со строки 6 погоди он ещё пригодится", "remove the breakpoint on line 6 wait I still need it"),
        ("не удаляй точку останова на строке 17", "don't delete the breakpoint on line 17"),
    ),
    "seating_plan_rows": (
        ("сделай на схеме зала 12 рядов", "make 12 rows on the seating plan", 12),
        ("в зале будет 8 рядов кресел отметь их на плане", "we'll have 8 rows of seats put them on the plan", 8),
        ("задай количество рядов в зрительном зале 15", "set the number of seating rows in the auditorium to 15", 15),
        ("расставь кресла в 6 рядов на плане зала", "arrange the seats in 6 rows on the venue plan", 6),
        ("хочу видеть на схеме рассадки 20 рядов", "I'd like 20 rows on the seating chart", 20),
        ("на плане зрительного зала оставь всего 9 рядов", "leave just 9 rows on the auditorium seating plan", 9),
        ("пусть на схеме будет 14 рядов для зрителей", "let's have 14 rows for the audience on the seating chart", 14),
        ("нарисуй на плане зала 23 ряда мест", "draw 23 rows of seats on the hall plan", 23),
        ("добавь к существующим рядам в зале ещё 3", "add 3 more rows to the existing seating plan"),
        ("выдели на схеме зала ряд номер 12", "highlight row number 12 on the seating chart"),
        ("сколько рядов сейчас на схеме зала", "how many rows are on the seating plan now"),
        ("задай расстояние между рядами в зале 90 сантиметров", "set the spacing between rows in the auditorium to 90 centimeters"),
        ("сделай на плане зала 15 рядов а нет повремени", "make 15 rows on the seating plan actually hold off"),
        ("не расставляй кресла в 6 рядов на схеме", "don't arrange the seats in 6 rows on the chart"),
    ),
    "seating_plan_seats": (
        ("на схеме зала сделай по 18 мест в ряду", "put 18 seats in each row on the seating chart", 18),
        ("расположи в каждом ряду по 10 кресел на плане зала", "place 10 chairs in every row on the venue plan", 10),
        ("задай число мест в ряду на схеме рассадки 24", "set the number of seats per row on the seating plan to 24", 24),
        ("пусть в зале будет по 16 мест в каждом ряду", "let's have 16 seats per row in the hall", 16),
        ("нарисуй на схеме по 7 кресел в каждом ряду", "draw 7 seats in each row of the chart", 7),
        ("на плане зала оставь в каждом ряду только 11 мест", "leave only 11 seats in each row on the seating plan", 11),
        ("хочу ряды по 22 места на схеме зрительного зала", "I want rows of 22 seats on the auditorium plan", 22),
        ("для всех рядов зала поставь одинаковое количество кресел по 30", "give every row in the hall the same seat count of 30", 30),
        ("на схеме добавь по 2 кресла в каждый ряд", "add 2 extra seats to each row on the seating plan"),
        ("сколько мест в последнем ряду зала", "how many seats are in the last row of the hall"),
        ("подпиши кресла в каждом ряду начиная с номера 1", "number the seats in each row starting at 1"),
        ("забронируй 7 мест в одном ряду", "reserve 7 seats in the same row"),
        ("поставь по 18 кресел в ряд на схеме стой ничего не меняй", "put 18 seats per row on the plan wait don't change anything"),
        ("не делай на схеме зала по 10 мест в каждом ряду", "don't put 10 seats in each row on the seating chart"),
    ),
    "order_bouquet_delivery": (
        ("закажи букет из 11 роз с доставкой", "order a bouquet of 11 roses for delivery", ("роз", "roses"), 11),
        ("пусть мне привезут 5 пионов в букете", "have a bouquet of 5 peonies delivered to me", ("пионов", "peonies"), 5),
        ("хочу заказать с доставкой 15 тюльпанов", "I'd like to order 15 tulips for delivery", ("тюльпанов", "tulips"), 15),
        ("оформи доставку букета из 7 гербер", "arrange delivery of a bouquet of 7 gerberas", ("гербер", "gerberas"), 7),
        ("мне 3 лилии в букет и доставку курьером", "I'll take 3 lilies in a bouquet delivered by courier", ("лилии", "lilies"), 3),
        ("закажи 9 хризантем пусть привезёт курьер", "order 9 chrysanthemums for courier delivery", ("хризантем", "chrysanthemums"), 9),
        ("пришли мне букет из 21 ромашки", "send me a bouquet of 21 daisies", ("ромашки", "daisies"), 21),
        ("можешь заказать 25 ирисов с доставкой на дом", "can you order 25 irises for home delivery", ("ирисов", "irises"), 25),
        ("сколько стоит букет из 11 роз с доставкой", "how much is a bouquet of 11 roses including delivery"),
        ("отмени доставку букета из 5 пионов", "cancel delivery of the bouquet of 5 peonies"),
        ("когда курьер привезёт мои 15 тюльпанов", "when will the courier deliver my 15 tulips"),
        ("поменяй адрес доставки букета из 7 гербер", "change the delivery address for the bouquet of 7 gerberas"),
        ("закажи с доставкой 9 ирисов нет отбой", "order 9 irises for delivery no cancel that"),
        ("не заказывай букет из 3 лилий с доставкой", "don't order a bouquet of 3 lilies for delivery"),
    ),
    "order_bouquet_pickup": (
        ("закажи на самовывоз 7 тюльпанов", "order 7 tulips for pickup", ("тюльпанов", "tulips"), 7),
        ("оформи заказ на 15 роз заберу сам", "order 15 roses I'll pick them up myself", ("роз", "roses"), 15),
        ("хочу забрать из магазина букет из 3 пионов закажи пожалуйста", "please order a bouquet of 3 peonies for me to collect at the shop", ("пионов", "peonies"), 3),
        ("закажи букет из 11 ирисов с самовывозом", "place a pickup order for a bouquet of 11 irises", ("ирисов", "irises"), 11),
        ("отложите мне 25 ромашек я за ними зайду", "set aside 25 daisies for me to pick up", ("ромашек", "daisies"), 25),
        ("мне букет из 5 лилий самовывозом", "I'd like a bouquet of 5 lilies for pickup", ("лилий", "lilies"), 5),
        ("закажи 21 герберу я сама заеду в цветочный", "order 21 gerberas I'll collect them at the florist", ("герберу", "gerberas"), 21),
        ("давай оформим самовывоз букета из 9 хризантем", "let's order a bouquet of 9 chrysanthemums for collection", ("хризантем", "chrysanthemums"), 9),
        ("где можно забрать заказанные 15 роз", "where can I pick up the 15 roses I ordered"),
        ("готов ли к выдаче букет из 3 пионов", "is the bouquet of 3 peonies ready for pickup"),
        ("перенеси самовывоз букета из 11 ирисов на завтра", "reschedule pickup of the bouquet of 11 irises for tomorrow"),
        ("покажи фото букета из 7 тюльпанов", "show a picture of a bouquet of 7 tulips"),
        ("закажи на самовывоз 5 лилий стой я ещё выбираю", "order 5 lilies for pickup wait I'm still deciding"),
        ("не оформляй самовывоз букета из 25 ромашек", "don't place a pickup order for a bouquet of 25 daisies"),
    ),
    "news_homepage_section": (
        ("добавь рубрику спорт на главную страницу новостей", "add the sports section to the news homepage", ("спорт", "sports"), True),
        ("убери с главной новости экономики", "remove economics news from the front page", ("экономики", "economics"), False),
        ("пусть на главной странице будут новости науки", "put science news on the homepage", ("науки", "science"), True),
        ("хочу главную страницу новостей без политики", "I want a news homepage without politics", ("политики", "politics"), False),
        ("скрой раздел культура на главной странице новостей", "hide the culture section on the news homepage", ("культура", "culture"), False),
        ("верни на главную рубрику технологии", "bring the technology section back to the front page", ("технологии", "technology"), True),
        ("включи показ новостей туризма на главной", "enable tourism news on the homepage", ("туризма", "tourism"), True),
        ("хватит показывать на главной новости моды", "stop showing fashion news on the front page", ("моды", "fashion"), False),
        ("перемести спорт в самый низ главной страницы новостей", "move sports to the bottom of the news homepage"),
        ("прочитай заголовки новостей экономики с главной страницы", "read the economics headlines from the front page"),
        ("открой страницу рубрики культура", "open the culture section page"),
        ("увеличь шрифт новостей науки на главной", "make the science news font bigger on the homepage"),
        ("убери политику с главной хотя нет оставь как есть", "remove politics from the homepage actually leave it as it is"),
        ("не добавляй новости моды на главную", "don't add fashion news to the homepage"),
    ),
    "news_digest_section": (
        ("исключи спорт из ежедневной рассылки новостей", "exclude sports from the daily news email", ("спорт", "sports"), False),
        ("добавь новости науки в ежедневную подборку по почте", "add science news to my daily email roundup", ("науки", "science"), True),
        ("убери рубрику туризм из рассылки новостей", "drop the tourism section from the newsletter", ("туризм", "tourism"), False),
        ("хочу получать в ежедневном письме новости культуры", "I'd like to get culture news in my daily email", ("культуры", "culture"), True),
        ("включи раздел экономика в дайджест новостей", "include the economics section in the news digest", ("экономика", "economics"), True),
        ("присылай мне дайджест без новостей моды", "send me the news digest without fashion news", ("моды", "fashion"), False),
        ("перестань включать политику в ежедневную рассылку", "stop including politics in the daily newsletter", ("политику", "politics"), False),
        ("верни в рассылку рубрику технологии", "put the technology section back in the newsletter", ("технологии", "technology"), True),
        ("перешли вчерашнюю рассылку с новостями спорта", "forward yesterday's newsletter with the sports news"),
        ("есть ли в моей рассылке раздел экономика", "does my newsletter include the economics section"),
        ("включи срочные уведомления о новостях науки", "turn on breaking news alerts for science"),
        ("поменяй время отправки ежедневной рассылки новостей", "change the delivery time of the daily news email"),
        ("добавь политику в рассылку погоди я передумал", "add politics to the newsletter wait I changed my mind"),
        ("не убирай культуру из ежедневного дайджеста", "don't remove culture from the daily digest"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel33/menus-v1")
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
