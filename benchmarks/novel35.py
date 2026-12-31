"""Paired RU/EN requests held out from experiment 35 development."""
import random

from benchmarks.catalog35 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "simulator_retract_gear": (
        ("убери шасси в авиасимуляторе", "retract the landing gear in the flight simulator"),
        ("мы взлетели подними шасси", "we're airborne bring the gear up"),
        ("спрячь колёса самолёта в ниши", "tuck the plane's wheels into the wheel wells"),
        ("в симуляторе дай команду на уборку шасси", "give the gear up command in the simulator"),
        ("переведи рычаг шасси вверх", "move the landing gear lever up"),
        ("шасси убрать", "gear up"),
        ("уже набираем высоту пора втянуть шасси", "we're climbing now pull the landing gear in"),
        ("проследи чтобы шасси самолёта было убрано", "make sure the plane's landing gear is retracted"),
        ("проверь убрано ли шасси самолёта", "check if the aircraft's landing gear is up"),
        ("в авиасимуляторе убери закрылки", "retract the flaps in the flight simulator"),
        ("какой кнопкой убрать шасси в симуляторе", "which button retracts the gear in the simulator"),
        ("покажи повтор уборки шасси после взлёта", "show a replay of the gear retracting after takeoff"),
        ("убери шасси хотя нет пока оставь как есть", "gear up actually leave it as it is for now"),
        ("пока не поднимай шасси самолёта", "don't raise the landing gear yet"),
    ),
    "simulator_extend_gear": (
        ("выпусти шасси самолёта", "extend the plane's landing gear"),
        ("заходим на посадку шасси вниз", "we're on final gear down"),
        ("опусти шасси в симуляторе", "lower the landing gear in the simulator"),
        ("рычаг шасси в нижнее положение пожалуйста", "put the gear lever in the down position please"),
        ("в авиасимуляторе выпусти колёса для посадки", "put the wheels down for landing in the flight simulator"),
        ("давай уже выпускать шасси", "let's get the landing gear down now"),
        ("хочу чтобы у самолёта было выпущено шасси", "I want the aircraft's landing gear extended"),
        ("дай команду на выпуск шасси", "give the command to lower the gear"),
        ("горит ли индикатор выпуска шасси", "is the gear down indicator lit"),
        ("выпусти закрылки на самолёте", "extend the flaps on the plane"),
        ("напомни мне выпустить шасси перед посадкой", "remind me to lower the gear before landing"),
        ("покажи шасси самолёта крупным планом", "show a close up of the landing gear"),
        ("опусти шасси погоди я передумал", "lower the gear hold on I changed my mind"),
        ("не выпускай шасси в симуляторе", "don't extend the landing gear in the simulator"),
    ),
    "center_paragraph": (
        ("выровняй этот абзац по центру", "center this paragraph"),
        ("сделай выравнивание по центру в текущем абзаце", "use center alignment for the current paragraph"),
        ("расположи строки этого абзаца по центру страницы", "center the lines of this paragraph across the page"),
        ("отцентруй абзац где стоит курсор", "center the paragraph where my cursor is"),
        ("для этого абзаца выбери выравнивание по центру", "choose centered alignment for this paragraph"),
        ("хочу чтобы текст в абзаце шёл по центру", "I want the text in the paragraph centered"),
        ("поставь абзац посередине между полями", "place the paragraph midway between the margins"),
        ("текущий абзац давай по центру", "let's center the paragraph I'm in"),
        ("выровняй по центру все абзацы документа", "center every paragraph in the document"),
        ("отцентруй рисунок под абзацем", "center the picture below the paragraph"),
        ("покажи как включить выравнивание абзаца по центру", "show me how to center a paragraph"),
        ("выровняй этот абзац по левому краю", "align this paragraph to the left"),
        ("отцентруй этот абзац ой нет отбой", "center this paragraph oh no cancel that"),
        ("не выравнивай текущий абзац по центру", "don't center the current paragraph"),
    ),
    "justify_paragraph": (
        ("растяни этот абзац по ширине страницы", "justify this paragraph across the page"),
        ("выровняй текущий абзац по обоим краям", "align the current paragraph with both margins"),
        ("для абзаца под курсором включи выравнивание по ширине", "justify the paragraph at the cursor"),
        ("пусть у этого абзаца будут ровными и левый край и правый", "make both the left and right edges of this paragraph even"),
        ("абзац в котором я сейчас выровняй по ширине", "apply justified alignment to the paragraph I'm in"),
        ("хочу выровнять текст этого абзаца от поля до поля", "I want this paragraph justified from margin to margin"),
        ("выбери для абзаца полное выравнивание", "choose full justification for the paragraph"),
        ("сделай абзац ровным с обеих сторон", "line up the paragraph on both sides"),
        ("убери выравнивание по ширине в этом абзаце", "turn off justification for this paragraph"),
        ("выровняй весь документ по ширине", "justify the whole document"),
        ("увеличь отступ справа у текущего абзаца", "increase the right indent of the current paragraph"),
        ("почему при выравнивании абзаца по ширине такие большие пробелы", "why are the spaces so wide in a justified paragraph"),
        ("выровняй абзац по ширине нет оставь как было", "justify the paragraph no leave it the way it was"),
        ("не растягивай этот абзац по ширине страницы", "don't justify this paragraph across the page"),
    ),
    "lake_surface_area": (
        ("какая площадь у озера Байкал", "what's the surface area of Lake Baikal", ("байкал", "baikal")),
        ("сколько квадратных километров занимает озеро Виктория", "how many square kilometers does Lake Victoria cover", ("виктория", "victoria")),
        ("найди площадь водной поверхности Балхаша", "find the surface area of Balkhash", ("балхаша", "balkhash")),
        ("подскажи площадь озера Чад", "tell me the area of Lake Chad", ("чад", "chad")),
        ("озеро Титикака какое оно по площади", "how large is Lake Titicaca in terms of area", ("титикака", "titicaca")),
        ("хочу узнать площадь водного зеркала озера Танганьика", "I'd like to know the surface area of Lake Tanganyika", ("танганьика", "tanganyika")),
        ("какую площадь покрывает озеро Эри", "what area does Lake Erie cover", ("эри", "erie")),
        ("площадь озера Онтарио в квадратных километрах пожалуйста", "the area of Lake Ontario in square kilometers please", ("онтарио", "ontario")),
        ("какова площадь бассейна озера Байкал", "how big is Lake Baikal's drainage basin"),
        ("покажи контур озера Балхаш на карте", "show the outline of Lake Balkhash on a map"),
        ("на сколько сократилась площадь озера Чад за год", "how much has the area of Lake Chad shrunk in a year"),
        ("какая длина береговой линии озера Виктория", "how long is the shoreline of Lake Victoria"),
        ("назови площадь озера Эри хотя ладно забудь", "tell me the area of Lake Erie actually never mind"),
        ("не ищи площадь озера Титикака", "don't look up the area of Lake Titicaca"),
    ),
    "lake_maximum_depth": (
        ("какая максимальная глубина озера Титикака", "what's the maximum depth of Lake Titicaca", ("титикака", "titicaca")),
        ("сколько метров в самой глубокой точке Байкала", "how deep is Baikal at its deepest point", ("байкала", "baikal")),
        ("назови наибольшую глубину озера Онтарио", "tell me the greatest depth of Lake Ontario", ("онтарио", "ontario")),
        ("сколько метров до дна в самом глубоком месте озера Чад", "how many meters deep is Lake Chad at its deepest", ("чад", "chad")),
        ("до какой глубины доходит озеро Танганьика", "how deep does Lake Tanganyika get", ("танганьика", "tanganyika")),
        ("узнай максимальную глубину Балхаша", "look up the maximum depth of Balkhash", ("балхаша", "balkhash")),
        ("озеро Виктория какая там самая большая глубина", "what's the deepest Lake Victoria gets", ("виктория", "victoria")),
        ("хочу знать максимальную глубину озера Эри в метрах", "give me the maximum depth of Lake Erie in meters", ("эри", "erie")),
        ("какая средняя глубина Байкала", "what's the average depth of Baikal"),
        ("где находится самое глубокое место озера Онтарио", "where is the deepest point of Lake Ontario"),
        ("открой карту глубин озера Эри", "open a depth chart of Lake Erie"),
        ("какой объём воды в озере Танганьика", "how much water is in Lake Tanganyika"),
        ("найди максимальную глубину озера Чад нет уже не нужно", "find the maximum depth of Lake Chad no forget it"),
        ("не называй наибольшую глубину Балхаша", "don't tell me the greatest depth of Balkhash"),
    ),
    "classifieds_by_seller": (
        ("покажи объявления продавца Злата", "show me listings from the seller Zlata", ("злата", "zlata")),
        ("что выставил на продажу Арсен", "what has Arsen put up for sale", ("арсен", "arsen")),
        ("найди на барахолке все предложения от Эльвиры", "find all the marketplace listings from Elvira", ("эльвиры", "elvira")),
        ("хочу посмотреть что продаёт Леон", "let me see what Leon is selling", ("леон", "leon")),
        ("отбери объявления по имени продавца Майя", "filter the ads by seller name Maya", ("майя", "maya")),
        ("есть на доске объявлений что-нибудь от Эмиля", "any listings on the classifieds board from Emil", ("эмиля", "emil")),
        ("поищи товары которые продаёт Сабина", "look for items being sold by Sabina", ("сабина", "sabina")),
        ("из всех объявлений о продаже оставь только те что разместил Тимур", "only show for sale ads posted by Timur", ("тимур", "timur")),
        ("напиши продавцу Злате по поводу объявления", "message the seller Zlata about the listing"),
        ("покажи отзывы о продавце Леоне", "show me reviews of the seller Leon"),
        ("скрой все объявления от Майи", "hide all listings from Maya"),
        ("подпишись на новые объявления Тимура", "subscribe to new ads from Timur"),
        ("найди объявления Арсена хотя нет уже нашёл", "find listings from Arsen actually I've found them myself"),
        ("не ищи объявления продавца Сабина", "don't search for ads from the seller Sabina"),
    ),
    "classifieds_by_category": (
        ("покажи объявления в категории мебель", "show the listings in the furniture category", ("мебель", "furniture")),
        ("найди велосипеды на доске объявлений", "search the classifieds for bicycles", ("велосипеды", "bicycles")),
        ("что продают на барахолке в разделе электроника", "what's for sale in the electronics section of the marketplace", ("электроника", "electronics")),
        ("из объявлений о продаже меня интересует только обувь", "only show me the classified ads for shoes", ("обувь", "shoes")),
        ("есть объявления о продаже игрушек", "are there any listings for toys", ("игрушек", "toys")),
        ("на сайте объявлений выбери категорию инструменты", "select the tools category on the classifieds site", ("инструменты", "tools")),
        ("поищи на барахолке объявления с посудой", "look for marketplace listings for dishes", ("посудой", "dishes")),
        ("хочу просмотреть раздел одежда на доске объявлений", "I'd like to browse the clothing section of the classifieds", ("одежда", "clothing")),
        ("размести объявление о продаже мебели", "post a classified ad for furniture"),
        ("какая категория объявлений самая популярная", "which category of classified ads is the most popular"),
        ("добавь это объявление в раздел игрушки", "put this listing in the toys category"),
        ("убери фильтр по категории в объявлениях", "clear the category filter on the listings"),
        ("покажи объявления о продаже обуви стой пока не надо", "show me the listings for shoes wait not now"),
        ("не открывай раздел электроника на доске объявлений", "don't open the electronics section of the classifieds"),
    ),
    "museum_play_commentary": (
        ("включи аудиогид для экспоната номер 23", "play the audio guide for exhibit number 23", 23),
        ("дай послушать рассказ про экспонат 8", "let me hear the commentary on exhibit 8", 8),
        ("что говорит аудиогид об экспонате 45 включи пожалуйста", "play what the audio guide says about exhibit 45 please", 45),
        ("в музее запусти аудиозапись к экспонату 16", "start the museum recording for exhibit 16", 16),
        ("хочу услышать рассказ экскурсовода об экспонате 32", "I want to hear the guide talk about exhibit 32", 32),
        ("поставь в аудиогиде номер 7", "put on number 7 in the audio guide", 7),
        ("я у экспоната номер 50 включи мне голосовой комментарий", "I'm at exhibit number 50 play the audio commentary for me", 50),
        ("воспроизведи в аудиогиде рассказ про экспонат под номером 12", "play the narration for exhibit number 12 on the audio guide", 12),
        ("скачай запись аудиогида для экспоната 23", "download the audio guide recording for exhibit 23"),
        ("пропусти в аудиогиде рассказ про экспонат 7", "skip the commentary for exhibit 7 in the audio guide"),
        ("покажи текст рассказа экскурсовода об экспонате 16", "show the transcript of the guide's talk on exhibit 16"),
        ("сколько длится запись об экспонате 45", "how long is the recording for exhibit 45"),
        ("включи аудиогид к экспонату 8 нет отбой", "play the audio guide for exhibit 8 no cancel that"),
        ("не запускай рассказ об экспонате номер 32", "don't play the commentary on exhibit number 32"),
    ),
    "museum_show_photo": (
        ("покажи фотографию экспоната номер 16", "show me a photo of exhibit number 16", 16),
        ("открой в каталоге музея снимок экспоната 50", "open the photo of exhibit 50 in the museum catalog", 50),
        ("хочу увидеть на фото экспонат 12", "I'd like to see exhibit 12 in a photograph", 12),
        ("выведи на экран фото музейного экспоната под номером 7", "bring up a photo of museum exhibit number 7 on the screen", 7),
        ("дай посмотреть снимок экспоната 23", "let me see a picture of exhibit 23", 23),
        ("можно фото экспоната номер 32", "can I see a photo of exhibit number 32", 32),
        ("как выглядит экспонат 8 покажи на снимке", "what does exhibit 8 look like show me a photo", 8),
        ("открой изображение экспоната 45 из музейной коллекции", "pull up the image of exhibit 45 from the museum collection", 45),
        ("сфотографируй экспонат номер 12", "take a picture of exhibit number 12"),
        ("найди экспонат 7 на плане музея", "locate exhibit 7 on the museum floor plan"),
        ("кто автор фотографии экспоната 23", "who took the photograph of exhibit 23"),
        ("отправь мне фото экспоната 50 по почте", "email me the photo of exhibit 50"),
        ("открой снимок экспоната 45 погоди я передумала", "open the photo of exhibit 45 wait I changed my mind"),
        ("не показывай фото музейного экспоната 16", "don't show a photo of museum exhibit 16"),
    ),
    "scoreboard_home": (
        ("поставь на табло хозяевам 14 очков", "set the home score to 14 on the scoreboard", 14),
        ("у хозяев теперь 21 очко исправь табло", "the home team has 21 points now correct the scoreboard", 21),
        ("в графе хозяева выставь 9", "put 9 in the home column on the scoreboard", 9),
        ("на табло должно быть 36 у домашней команды", "the home side should have 36 on the board", 36),
        ("поменяй счёт хозяев на 28", "change the home team's score to 28", 28),
        ("пускай у хозяев на табло будет 17 очков", "make it 17 points on the board for the home team", 17),
        ("установи счёт домашней команды на 12 очков", "set the home team's total to 12 points", 12),
        ("хозяева набрали 30 отрази это на табло", "the home team is on 30 update the scoreboard", 30),
        ("сколько очков у хозяев на табло", "how many points are on the board for the home team"),
        ("прибавь хозяевам 3 очка на табло", "add 3 points to the home score on the scoreboard"),
        ("поставь на табло 4 фола у хозяев", "set the home foul count to 4 on the scoreboard"),
        ("покажи на табло состав домашней команды", "display the home lineup on the scoreboard"),
        ("исправь счёт хозяев на 21 нет пока ничего не меняй", "change the home score to 21 no don't change anything yet"),
        ("не ставь хозяевам на табло 30 очков", "don't set the home score to 30 on the board"),
    ),
    "scoreboard_away": (
        ("у гостей на табло поставь 28", "set the away score on the board to 28", 28),
        ("выставь команде гостей счёт 12 очков", "set the visiting team's score to 12 points", 12),
        ("на табло напротив гостей впиши 17", "put 17 next to visitors on the scoreboard", 17),
        ("гости уже набрали 36 очков обнови табло", "the visitors have 36 points now update the board", 36),
        ("исправь счёт гостей на 14 очков", "correct the away team's score to 14 points", 14),
        ("пусть на табло у приезжей команды будет 30", "make it 30 on the scoreboard for the visiting team", 30),
        ("9 очков у гостей так и запиши на табло", "9 points for the away team put that total on the board", 9),
        ("в графе гости замени текущее значение на 21", "replace the current score in the away column with 21", 21),
        ("вычти у гостей 2 очка на табло", "subtract 2 points from the away score on the board"),
        ("покажи на табло название команды гостей", "show the visiting team's name on the scoreboard"),
        ("сколько очков гости набрали за последнюю четверть", "how many points did the away team score in the last quarter"),
        ("поставь гостям на табло 3 оставшихся таймаута", "set the visitors' remaining timeouts to 3 on the scoreboard"),
        ("поставь гостям на табло 17 хотя нет оставь прежний счёт", "set the away score to 17 actually keep the previous score"),
        ("не меняй счёт гостей на 28", "don't change the away score to 28"),
    ),
    "log_reading_pages": (
        ("запиши что я прочитала 24 страницы Дюны", "log that I read 24 pages of Dune", ("дюны", "dune"), 24),
        ("в дневник чтения добавь 15 страниц романа Солярис", "add 15 pages of Solaris to my reading journal", ("солярис", "solaris"), 15),
        ("отметь в дневнике что прочитал за раз 32 страницы Хоббита", "note in my journal that I read 32 pages of The Hobbit in one sitting", ("хоббита", "hobbit"), 32),
        ("по книге Шогун запиши 18 прочитанных страниц", "log 18 pages read for the book Shogun", ("шогун", "shogun"), 18),
        ("за этот сеанс я прочла 40 страниц Франкенштейна внеси в журнал", "I read 40 pages of Frankenstein this session put that in the log", ("франкенштейна", "frankenstein"), 40),
        ("внеси в дневник чтения Одиссея прочитано 12 страниц", "record in my reading diary The Odyssey 12 pages read", ("одиссея", "odyssey"), 12),
        ("зачти мне 27 страниц романа Дракула за этот раз", "put me down for 27 pages of Dracula this time", ("дракула", "dracula"), 27),
        ("запиши в журнал что осилил ещё 20 страниц Айвенго", "log that I got through another 20 pages of Ivanhoe", ("айвенго", "ivanhoe"), 20),
        ("на какой странице Дюны я остановилась", "what page of Dune did I stop on"),
        ("открой Хоббита на странице 32", "open The Hobbit at page 32"),
        ("поставь цель читать по 15 страниц Соляриса в день", "set a goal of reading 15 pages of Solaris a day"),
        ("убери из журнала запись о 27 страницах Дракулы", "delete the entry for 27 pages of Dracula from my log"),
        ("запиши 12 страниц Одиссеи хотя нет я ещё читаю", "log 12 pages of The Odyssey actually hold on I'm still reading"),
        ("не записывай эти 20 страниц Айвенго в дневник чтения", "don't log these 20 pages of Ivanhoe in my reading diary"),
    ),
    "log_reading_time": (
        ("я читал Айвенго 32 минуты внеси в дневник", "I read Ivanhoe for 32 minutes enter that in the journal", ("айвенго", "ivanhoe"), 32),
        ("запиши 20 минут чтения Дюны", "log 20 minutes of reading Dune", ("дюны", "dune"), 20),
        ("добавь в дневник сеанс чтения Дракулы на 15 минут", "add a 15 minute reading session for Dracula to my journal", ("дракулы", "dracula"), 15),
        ("отметь что на чтение Одиссеи ушло 40 минут", "record that I spent 40 minutes reading The Odyssey", ("одиссеи", "odyssey"), 40),
        ("в журнал чтения запиши Солярис 27 минут", "put Solaris down for 27 minutes in my reading log", ("солярис", "solaris"), 27),
        ("за Хоббитом я провёл 18 минут запиши пожалуйста", "please log the 18 minutes I spent reading The Hobbit", ("хоббитом", "hobbit"), 18),
        ("учти в дневнике 12 минут за книгой Шогун", "count 12 minutes spent reading Shogun in my diary", ("шогун", "shogun"), 12),
        ("занеси в журнал время чтения Франкенштейна за этот раз 24 минуты", "log my reading time for Frankenstein this session 24 minutes", ("франкенштейна", "frankenstein"), 24),
        ("сколько времени я уже потратил на чтение Айвенго", "how much time have I spent reading Ivanhoe so far"),
        ("запусти таймер на 20 минут для чтения Дюны", "start a 20 minute timer for reading Dune"),
        ("за сколько минут можно прочитать главу Хоббита", "how many minutes does it take to read a chapter of The Hobbit"),
        ("покажи график времени чтения Одиссеи по дням", "chart my reading time for The Odyssey by day"),
        ("запиши 15 минут чтения Дракулы ой нет я уже записал", "log 15 minutes of reading Dracula oh wait I already did that"),
        ("не добавляй в журнал 27 минут чтения Соляриса", "don't log the 27 minutes I spent reading Solaris"),
    ),
    "pizza_extra_cheese": (
        ("добавь ещё сыра на пиццу Маргарита", "add extra cheese to the Margherita pizza", ("маргарита", "margherita"), True),
        ("убери дополнительный сыр с пиццы Пепперони", "remove the extra cheese from the Pepperoni pizza", ("пепперони", "pepperoni"), False),
        ("мне Гавайскую с двойным сыром", "I'll have double cheese on the Hawaiian", ("гавайскую", "hawaiian"), True),
        ("для пиццы Неаполитана оставь обычную порцию сыра", "go back to the regular amount of cheese on the Napoletana pizza", ("неаполитана", "napoletana"), False),
        ("на пиццу Карбонара положи сыра побольше", "put more cheese on the Carbonara pizza", ("карбонара", "carbonara"), True),
        ("сделай Диабло без добавочной порции сыра", "make the Diablo without the extra serving of cheese", ("диабло", "diablo"), False),
        ("к пицце Капричоза хочу заказать сыр дополнительно", "I'd like to order extra cheese for the Capricciosa pizza", ("капричоза", "capricciosa"), True),
        ("в заказе на пиццу Вегетарианская сними галочку двойной сыр", "uncheck double cheese for the Vegetarian pizza in my order", ("вегетарианская", "vegetarian"), False),
        ("сколько стоит дополнительный сыр на Маргарите", "how much is extra cheese on a Margherita"),
        ("убери весь сыр с пиццы Пепперони", "remove all the cheese from the Pepperoni pizza"),
        ("добавь к Гавайской пицце сырный соус", "add cheese sauce to the Hawaiian pizza"),
        ("какой сыр кладут на пиццу Диабло", "what kind of cheese goes on the Diablo pizza"),
        ("добавь двойной сыр на Карбонару стой я передумал", "put double cheese on the Carbonara wait I changed my mind"),
        ("не убирай дополнительный сыр с пиццы Капричоза", "don't remove the extra cheese from the Capricciosa pizza"),
    ),
    "pizza_hot_sauce": (
        ("убери острый соус с пиццы Диабло", "take the hot sauce off the Diablo pizza", ("диабло", "diablo"), False),
        ("добавь острый соус на пиццу Карбонара", "add hot sauce to the Carbonara pizza", ("карбонара", "carbonara"), True),
        ("хочу Гавайскую без острого соуса", "I'd like the Hawaiian without hot sauce", ("гавайскую", "hawaiian"), False),
        ("полей пиццу Пепперони соусом чили", "drizzle chili sauce on the Pepperoni pizza", ("пепперони", "pepperoni"), True),
        ("в заказе для пиццы Неаполитана сними галочку острый соус", "uncheck hot sauce for the Napoletana pizza in my order", ("неаполитана", "napoletana"), False),
        ("пусть пицца Вегетарианская будет с острым соусом", "make the Vegetarian pizza with hot sauce", ("вегетарианская", "vegetarian"), True),
        ("сделай пиццу Маргарита без соуса чили", "make my Margherita pizza without chili sauce", ("маргарита", "margherita"), False),
        ("для Капричозы выбери добавку острый соус", "select the hot sauce option for the Capricciosa", ("капричозы", "capricciosa"), True),
        ("есть ли острый соус в пицце Диабло", "does the Diablo pizza come with hot sauce"),
        ("добавь острый перец на пиццу Карбонара", "add hot peppers to the Carbonara pizza"),
        ("убери томатный соус с Маргариты", "remove tomato sauce from the Margherita"),
        ("пришли состав острого соуса для пиццы Пепперони", "send me the ingredients in the hot sauce for the Pepperoni pizza"),
        ("убери острый соус с Гавайской хотя нет ничего не меняй", "take the hot sauce off the Hawaiian actually leave it as it is"),
        ("не добавляй острый соус на пиццу Неаполитана", "don't add hot sauce to the Napoletana pizza"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel35/menus-v1")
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
