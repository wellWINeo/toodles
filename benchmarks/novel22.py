"""Paired RU/EN requests held out from experiment 22 development."""
import random

from benchmarks.catalog22 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "fold_side_mirrors": (
        ("сложи боковые зеркала машины", "fold in the car's side mirrors"),
        ("прижми зеркала к дверям", "bring the mirrors in against the doors"),
        ("тут тесно убери наружные зеркала", "it's tight here tuck in the wing mirrors"),
        ("сверни оба зеркала на автомобиле", "fold both mirrors in on the car"),
        ("пусть зеркала сложатся как на парковке", "have the mirrors fold in like they do when parked"),
        ("хочу сложить зеркала заднего вида по бокам", "I want to fold the side view mirrors in"),
        ("паркуемся складывай боковые зеркала", "we're parking pull the side mirrors in"),
        ("переведи наружные зеркала в сложенное положение", "put the outside mirrors in the folded position"),
        ("сложи только правое зеркало", "fold just the right mirror in"),
        ("включи автоматическое складывание зеркал при запирании", "enable automatic mirror folding when I lock the car"),
        ("включи обогрев боковых зеркал", "turn on the side mirror heaters"),
        ("проверь сложены ли зеркала у машины", "check if the car mirrors are folded in"),
        ("сложи зеркала нет подожди оставь их", "fold in the mirrors no wait leave them"),
        ("не складывай наружные зеркала", "don't fold the outside mirrors in"),
    ),
    "unfold_side_mirrors": (
        ("разложи боковые зеркала", "unfold the side mirrors"),
        ("верни зеркала машины в рабочее положение", "put the car mirrors back in driving position"),
        ("раскрой оба наружных зеркала", "open out both wing mirrors"),
        ("собираюсь ехать разверни зеркала", "I'm about to drive extend the mirrors"),
        ("отведи зеркала от дверей обратно", "swing the mirrors back out from the doors"),
        ("можешь расправить боковые зеркала у машины", "can you fold the car's side mirrors out"),
        ("пусть зеркала разложатся для поездки", "move the mirrors out for driving"),
        ("открой мне зеркала по бокам автомобиля", "open up the mirrors on the sides of the car"),
        ("разложи зеркало со стороны водителя", "unfold the mirror on the driver's side"),
        ("отрегулируй наружные зеркала под мой рост", "adjust the side mirrors for my height"),
        ("опусти боковые зеркала для парковки", "tilt the side mirrors down for parking"),
        ("при запуске двигателя всегда раскладывай зеркала", "always unfold the mirrors when I start the engine"),
        ("раскрой боковые зеркала а нет я ещё постою", "unfold the side mirrors actually I'll stay parked"),
        ("не разворачивай зеркала машины", "don't extend the car mirrors"),
    ),
    "sum_selected_cells": (
        ("сложи числа в выделенных ячейках", "add up the numbers in the selected cells"),
        ("чему равна сумма выделенного диапазона", "what's the sum of the highlighted range"),
        ("посчитай общий итог для выбранных ячеек", "calculate the grand total of the selected cells"),
        ("сколько всего получается в выделении", "how much does the selection add up to"),
        ("просуммируй то что я выделил в таблице", "sum what I highlighted in the spreadsheet"),
        ("дай итог по этим ячейкам", "give me the total for these cells"),
        ("прибавь друг к другу все выделенные значения", "add all the highlighted values together"),
        ("таблица покажи сумму выбранных чисел", "spreadsheet show the sum of the selected numbers"),
        ("посчитай сколько ячеек выделено", "count how many cells are selected"),
        ("сложи только положительные числа в выделении", "add only the positive numbers in the selection"),
        ("очисти выделенные ячейки таблицы", "clear the selected spreadsheet cells"),
        ("покажи сумму всего столбца", "show the total for the whole column"),
        ("просуммируй выделенные числа нет не нужно", "sum the numbers I selected actually don't bother"),
        ("не складывай значения выбранных ячеек", "don't add up the values in the selected cells"),
    ),
    "average_selected_cells": (
        ("вычисли среднее выделенных чисел", "calculate the average of the highlighted numbers"),
        ("найди среднее арифметическое в этих ячейках", "find the arithmetic mean of these cells"),
        ("что получается в среднем по выделенному диапазону", "what's the average over the selected range"),
        ("усредни выбранные мной значения в таблице", "average the values I selected in the spreadsheet"),
        ("скажи мне среднее по этим клеткам таблицы", "tell me the mean for these spreadsheet cells"),
        ("какое среднее значение у выделения", "what's the mean value of the selection"),
        ("по выделенным ячейкам посчитай среднее пожалуйста", "take the average across the highlighted cells please"),
        ("покажи чему в среднем равны эти числа", "show me what these numbers average out to"),
        ("найди медиану выделенных значений", "find the median of the selected values"),
        ("покажи максимум в этих ячейках", "show the maximum in these cells"),
        ("усредни выделенные значения без нулей", "average the selected values ignoring zeros"),
        ("подсвети числа выше среднего", "highlight numbers above the mean"),
        ("посчитай среднее выделенных ячеек стоп отмена", "average the selected cells stop cancel that"),
        ("не вычисляй среднее по выделенному диапазону", "don't calculate the average over the highlighted range"),
    ),
    "recipe_ingredients": (
        ("что нужно для приготовления лазаньи", "what ingredients do I need for lasagna", ("лазаньи", "lasagna")),
        ("перечисли продукты для борща", "list the ingredients for borscht", ("борща", "borscht")),
        ("покажи состав блюда Паэлья", "show me what goes into paella", ("паэлья", "paella")),
        ("из чего делают хумус", "what's hummus made of", ("хумус", "hummus")),
        ("хочу сварить рамен какие продукты взять", "I'd like to make ramen what do I need", ("рамен", "ramen")),
        ("по рецепту ризотто назови ингредиенты", "read out the ingredients in the risotto recipe", ("ризотто", "risotto")),
        ("скажи что купить чтобы испечь брауни", "tell me what to buy to bake brownies", ("брауни", "brownies")),
        ("для омлета дай список продуктов", "give me a list of ingredients for an omelet", ("омлета", "omelet")),
        ("добавь продукты для лазаньи в список покупок", "add the lasagna ingredients to my shopping list"),
        ("есть ли в хумусе чеснок", "does hummus contain garlic"),
        ("чем заменить сыр в ризотто", "what can I use instead of cheese in risotto"),
        ("сколько стоят продукты для борща", "what do the ingredients for borscht cost"),
        ("назови ингредиенты паэльи нет забудь", "tell me the paella ingredients no forget that"),
        ("не перечисляй продукты для омлета", "don't list the ingredients for an omelet"),
    ),
    "recipe_directions": (
        ("объясни как приготовить омлет", "explain how to make an omelet", ("омлет", "omelet")),
        ("дай пошаговую инструкцию по приготовлению лазаньи", "give me step by step instructions for lasagna", ("лазаньи", "lasagna")),
        ("как правильно варить борщ", "how do I cook borscht properly", ("борщ", "borscht")),
        ("расскажи по порядку как делают хумус", "walk me through making hummus", ("хумус", "hummus")),
        ("покажи все этапы приготовления ризотто", "show all the steps for cooking risotto", ("ризотто", "risotto")),
        ("научи меня печь брауни", "teach me to bake brownies", ("брауни", "brownies")),
        ("давай по шагам готовить паэлью", "let's cook paella one step at a time", ("паэлью", "paella")),
        ("хочу сварить рамен подскажи как это делается", "I want to make ramen tell me how it's done", ("рамен", "ramen")),
        ("сколько времени готовить лазанью", "how long does it take to cook lasagna"),
        ("прочитай только последний шаг рецепта ризотто", "read just the last step of the risotto recipe"),
        ("найди видео как готовят рамен", "find a video on making ramen"),
        ("сохрани рецепт омлета", "save the omelet recipe"),
        ("покажи как приготовить хумус нет передумала", "show me how to make hummus actually I changed my mind"),
        ("не объясняй как печь брауни", "don't explain how to bake brownies"),
    ),
    "next_train_departure": (
        ("во сколько ближайший поезд в Тулу", "when's the next train to York", ("тулу", "york")),
        ("когда отсюда отправляется следующий поезд до Казани", "when does the next train leave here for Bristol", ("казани", "bristol")),
        ("посмотри ближайшее отправление по железной дороге в Рим", "look up the next rail departure to Rome", ("рим", "rome")),
        ("на поезде в Самару когда можно уехать", "how soon can I catch a train to Leeds", ("самару", "leeds")),
        ("проверь во сколько уходит ближайший состав на Омск", "check what time the next train for Oxford leaves", ("омск", "oxford")),
        ("подскажи время следующего поезда до Вены", "tell me the time of the next train to Vienna", ("вены", "vienna")),
        ("до Праги следующий поезд когда отходит", "for Prague when's the next train out", ("праги", "prague")),
        ("хочу уехать в Пермь назови ближайшее время отправления поезда", "I want to go to Bath give me the next train departure time", ("пермь", "bath")),
        ("когда прибывает поезд из Вены", "when does the train from Vienna arrive"),
        ("купи билет на ближайший поезд до Праги", "buy a ticket on the next train to Prague"),
        ("во сколько последний поезд в Казань сегодня", "when's the last train to Bristol today"),
        ("с какого пути отправляется поезд в Рим", "what platform does the train to Rome leave from"),
        ("проверь ближайший поезд в Омск хотя нет не надо", "check the next train to Oxford actually never mind"),
        ("не ищи когда следующий поезд до Тулы", "don't look up the next train to York"),
    ),
    "next_coach_departure": (
        ("когда следующий автобус до Самары", "when's the next bus to Leeds", ("самары", "leeds")),
        ("во сколько отсюда уезжает ближайший автобус в Вену", "what time does the next coach leave here for Vienna", ("вену", "vienna")),
        ("узнай время следующего автобусного рейса в Казань", "find the next bus departure time for Bristol", ("казань", "bristol")),
        ("хочу в Пермь когда ближайший междугородний автобус", "I want to get to Bath when's the next intercity bus", ("пермь", "bath")),
        ("глянь ближайшее отправление с автовокзала на Тулу", "check the next departure from the coach station to York", ("тулу", "york")),
        ("на автобусе до Праги когда можно уехать", "how soon can I leave for Prague by bus", ("праги", "prague")),
        ("назови время отправления ближайшего автобуса в Рим", "tell me when the next coach to Rome departs", ("рим", "rome")),
        ("автобус на Омск следующий во сколько", "next bus headed to Oxford what time is it", ("омск", "oxford")),
        ("сколько стоит автобус до Тулы", "how much is a bus ticket to York"),
        ("во сколько приходит автобус из Праги", "what time does the coach from Prague get in"),
        ("сколько ехать до Вены автобусом", "how long is the bus ride to Vienna"),
        ("покажи все автобусы до Рима на завтра", "show all buses to Rome tomorrow"),
        ("найди ближайший автобус в Казань нет отмена", "find the next bus to Bristol no cancel that"),
        ("не проверяй отправление автобуса в Самару", "don't check the bus departure to Leeds"),
    ),
    "configure_shutter_delay": (
        ("поставь автоспуск камеры на 5 секунд", "set the camera self timer to 5 seconds", 5),
        ("сделай задержку перед снимком 3 секунды", "set a 3 second delay before the photo", 3),
        ("пусть фотоаппарат ждёт 10 секунд перед спуском", "have the camera wait 10 seconds before releasing the shutter", 10),
        ("хочу таймер перед фото на 8 секунд", "I want an 8 second timer before the picture", 8),
        ("на камере выставь задержку срабатывания затвора 2 секунды", "put the camera shutter delay at 2 seconds", 2),
        ("настрой отсчёт до снимка на 6 секунд", "change the countdown before taking a picture to 6 seconds", 6),
        ("для селфи нужен автоспуск через 4 секунды", "I need a 4 second self timer for selfies", 4),
        ("задай таймер съёмки на 15 секунд", "set the photo countdown timer to 15 seconds", 15),
        ("отключи автоспуск камеры", "disable the camera self timer"),
        ("сколько секунд сейчас на таймере перед снимком", "how many seconds is the photo timer set to now"),
        ("добавь ещё 3 секунды к задержке перед снимком", "add 3 seconds to the delay before taking a photo"),
        ("пусть камера начнёт запись видео через 5 секунд", "have the camera start recording video in 5 seconds"),
        ("поставь задержку снимка 10 секунд нет отбой", "set a 10 second shutter delay no cancel that"),
        ("не ставь автоспуск на 3 секунды", "don't set the camera timer to 3 seconds"),
    ),
    "configure_capture_interval": (
        ("интервал между снимками задай 10 секунд", "set the interval between photos to 10 seconds", 10),
        ("выставь в камере съёмку каждые 5 секунд", "set the camera to take a picture every 5 seconds", 5),
        ("настрой промежуток между кадрами в 3 секунды", "configure a 3 second gap between shots", 3),
        ("пусть в интервальной съёмке будет по 6 секунд между фото", "allow 6 seconds between photos in interval mode", 6),
        ("хочу по снимку раз в 15 секунд", "I want one shot every 15 seconds", 15),
        ("для серии фото поставь шаг в 8 секунд", "space the photos in the series 8 seconds apart", 8),
        ("нужна пауза между фотографиями в 4 секунды", "I need a 4 second pause between pictures", 4),
        ("измени период съёмки на камере на 2 секунды", "change the shooting interval on the camera to 2 seconds", 2),
        ("сделай серию из 10 снимков", "take a series of 10 pictures"),
        ("проверь какой промежуток между фото на камере", "check how far apart the camera shots are"),
        ("останови интервальную съёмку", "stop interval shooting"),
        ("поставь выдержку 2 секунды на камере", "set the camera exposure time to 2 seconds"),
        ("снимай раз в 5 секунд хотя нет оставь как есть", "shoot every 5 seconds actually leave it as it is"),
        ("не меняй интервал между снимками на 8 секунд", "don't change the interval between photos to 8 seconds"),
    ),
    "training_active_duration": (
        ("сделай каждое упражнение по 30 секунд", "make each exercise last 30 seconds", 30),
        ("поставь активную фазу тренировки на 45 секунд", "set the active phase of my workout to 45 seconds", 45),
        ("хочу работать по 20 секунд в каждом подходе", "I want 20 seconds of work in each set", 20),
        ("в интервальной тренировке задай нагрузку по 60 секунд", "set the effort periods in interval training to 60 seconds", 60),
        ("на упражнения выдели по 15 секунд", "allow 15 seconds per exercise", 15),
        ("время работы на таймере тренировки 40 секунд", "set work time on the workout timer to 40 seconds", 40),
        ("пусть активные интервалы идут по 25 секунд", "let the active intervals run for 25 seconds each", 25),
        ("поменяй длительность каждого упражнения на 50 секунд", "change each exercise duration to 50 seconds", 50),
        ("запусти тренировку из 15 упражнений", "start a workout with 15 exercises"),
        ("продли текущее упражнение на 20 секунд", "extend the current exercise by 20 seconds"),
        ("сколько длится активная фаза тренировки", "how long is the active part of the workout"),
        ("задай разминку 60 секунд", "set the warmup to 60 seconds"),
        ("выставь работу по 30 секунд нет погоди", "set work periods to 30 seconds no wait"),
        ("не ставь активный интервал 45 секунд", "don't set the active interval to 45 seconds"),
    ),
    "training_break_duration": (
        ("поставь отдых между упражнениями 20 секунд", "set the rest between exercises to 20 seconds", 20),
        ("пусть паузы на тренировке идут по 30 секунд", "make the workout breaks last 30 seconds each", 30),
        ("хочу отдыхать по 45 секунд между подходами", "I want to rest for 45 seconds between sets", 45),
        ("задай время передышки в интервальной тренировке 15 секунд", "set recovery time in interval training to 15 seconds", 15),
        ("после каждого упражнения дай мне 40 секунд на отдых", "give me 40 seconds to rest after each exercise", 40),
        ("измени продолжительность перерывов на 60 секунд", "change the length of the breaks to 60 seconds", 60),
        ("в таймере тренировки выставь отдых по 50 секунд", "on the workout timer set rest periods to 50 seconds", 50),
        ("между упражнениями нужна пауза в 25 секунд", "I need a 25 second break between exercises", 25),
        ("пропусти отдых между этими упражнениями", "skip the rest between these exercises"),
        ("поставь всю тренировку на паузу на 30 секунд", "pause the entire workout for 30 seconds"),
        ("сколько осталось отдыхать до следующего упражнения", "how much rest time is left before the next exercise"),
        ("напомни отдохнуть после тренировки", "remind me to rest after training"),
        ("задай перерывы по 20 секунд нет передумал", "make the breaks 20 seconds no I changed my mind"),
        ("не меняй время отдыха на 60 секунд", "don't change the rest time to 60 seconds"),
    ),
    "book_adult_admission": (
        ("забронируй 2 взрослых билета в зоопарк", "reserve 2 adult tickets to the zoo", ("зоопарк", "zoo"), 2),
        ("нужна бронь в музей на 4 взрослых", "I need a reservation for 4 adults at the museum", ("музей", "museum"), 4),
        ("отложи в аквапарк 3 билета для взрослых", "hold 3 adult tickets for the waterpark", ("аквапарк", "waterpark"), 3),
        ("хочу заказать 5 взрослых билетов в океанариум", "I'd like to book 5 adult passes to the aquarium", ("океанариум", "aquarium"), 5),
        ("в планетарий забронируй вход для 6 взрослых", "book admission to the planetarium for 6 adults", ("планетарий", "planetarium"), 6),
        ("оформи бронь на 8 билетов для взрослых в галерею", "make a booking for 8 adult tickets to the gallery", ("галерею", "gallery"), 8),
        ("для 7 взрослых зарезервируй билеты в дельфинарий", "put aside tickets to the dolphinarium for 7 adults", ("дельфинарий", "dolphinarium"), 7),
        ("в заповедник хочу бронь на 9 взрослых посетителей", "reserve entry to the sanctuary for 9 adult visitors", ("заповедник", "sanctuary"), 9),
        ("сколько стоят 2 взрослых билета в музей", "how much are 2 adult tickets to the museum"),
        ("отмени бронь на 3 взрослых билета в зоопарк", "cancel my booking for 3 adult zoo tickets"),
        ("есть в аквапарк 4 взрослых билета", "are 4 adult waterpark tickets available"),
        ("забронируй взрослые билеты в галерею", "reserve adult tickets to the gallery"),
        ("оформи 5 взрослых билетов в планетарий стоп не надо", "book 5 adult tickets to the planetarium stop never mind"),
        ("не бронируй 2 взрослых билета в океанариум", "don't reserve 2 adult tickets to the aquarium"),
    ),
    "book_child_admission": (
        ("закажи 3 детских билета в музей", "book 3 children's tickets to the museum", ("музей", "museum"), 3),
        ("забронируй в океанариум вход для 2 детей", "reserve entry to the aquarium for 2 kids", ("океанариум", "aquarium"), 2),
        ("для 5 ребят нужны детские билеты в зоопарк забронируй", "reserve zoo tickets for 5 children", ("зоопарк", "zoo"), 5),
        ("оставь в брони 6 детских билетов в заповедник", "put 6 child tickets to the sanctuary on hold", ("заповедник", "sanctuary"), 6),
        ("хочу бронь в галерею на 4 детей", "I'd like a reservation for 4 children at the gallery", ("галерею", "gallery"), 4),
        ("в аквапарк зарезервируй 7 билетов для детей", "for the waterpark save me 7 tickets for kids", ("аквапарк", "waterpark"), 7),
        ("оформи бронь на 9 детских билетов в планетарий", "make a booking for 9 children's tickets to the planetarium", ("планетарий", "planetarium"), 9),
        ("забронируй места в дельфинарий для 8 детей", "book passes to the dolphinarium for 8 kids", ("дельфинарий", "dolphinarium"), 8),
        ("какая цена на детский билет в зоопарк", "how much is a child ticket at the zoo"),
        ("верни 2 детских билета в галерею", "return 2 children's tickets to the gallery"),
        ("до какого возраста в аквапарке детский билет", "what's the age limit for a child ticket at the waterpark"),
        ("забронируй 3 детских билета в музей на субботу", "book 3 children's museum tickets for Saturday"),
        ("закажи 4 детских билета в океанариум погоди отмена", "book 4 child tickets to the aquarium wait cancel that"),
        ("не резервируй в планетарий 5 детских билетов", "don't reserve 5 children's tickets to the planetarium"),
    ),
    "contact_online_visibility": (
        ("показывай Анне когда я в сети", "show Anna when I'm online", ("анне", "anna"), True),
        ("скрой от Бориса мой статус в сети", "hide my online status from Boris", ("бориса", "boris"), False),
        ("пусть Лена видит что я онлайн", "let Helen see that I'm online", ("лена", "helen"), True),
        ("выключи видимость моего онлайна для Максима", "turn off my online visibility for Max", ("максима", "max"), False),
        ("разреши Олегу видеть когда я сижу в мессенджере", "allow Oleg to see when I'm on the messaging app", ("олегу", "oleg"), True),
        ("запрети Маше смотреть мой статус в сети", "block Mary from seeing my online status", ("маше", "mary"), False),
        ("сделай статус в сети видимым для Ивана", "make my online status visible to Ivan", ("ивана", "ivan"), True),
        ("отключи показ моей активности в сети для Нины", "disable showing Nina that I'm online", ("нины", "nina"), False),
        ("скажи Анна сейчас в сети", "tell me if Anna is online now"),
        ("сообщи когда Борис появится в сети", "tell me when Boris comes online"),
        ("скрой от Лены мою фотографию", "hide my profile picture from Helen"),
        ("проверь видит ли Максим мой статус в сети", "check if Max can see my online status"),
        ("покажи Олегу мой онлайн хотя нет оставь как было", "show Oleg my online status actually leave it as it was"),
        ("не скрывай мой статус в сети от Маши", "don't hide my online status from Mary"),
    ),
    "contact_read_receipts": (
        ("включи для Нины отчёты о прочтении", "enable read receipts for Nina", ("нины", "nina"), True),
        ("отключи отправку отметок о прочтении Ивану", "stop sending read receipts to Ivan", ("ивану", "ivan"), False),
        ("пусть Максим видит когда я читаю его сообщения", "let Max see when I read his messages", ("максим", "max"), True),
        ("убери у Анны подтверждения что я прочитал сообщение", "turn off confirmations to Anna that I've read her message", ("анны", "anna"), False),
        ("отправляй Борису отметку что его сообщения прочитаны", "send Boris a receipt when I've read his messages", ("борису", "boris"), True),
        ("скрой от Лены что я читаю её сообщения", "hide the fact that I read Helen's messages from her", ("лены", "helen"), False),
        ("показывай Маше галочки о прочтении сообщений", "show Mary the ticks when I read messages", ("маше", "mary"), True),
        ("выключи отчёты о прочтении в чате с Олегом", "switch off read receipts in my chat with Oleg", ("олегом", "oleg"), False),
        ("прочитала ли Нина моё сообщение", "has Nina read my message"),
        ("пометь переписку с Иваном как прочитанную", "mark the conversation with Ivan as read"),
        ("покажи когда Максим прочитал сообщение", "show me when Max read the message"),
        ("включи отчёты о прочтении для всех", "turn on read receipts for everyone"),
        ("выключи отметки о прочтении для Анны нет забудь", "disable read receipts for Anna no forget it"),
        ("не включай отчёты о прочтении для Бориса", "don't turn on read receipts for Boris"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel22/menus-v1")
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
