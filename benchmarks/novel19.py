"""Paired RU/EN requests held out from experiment 19 development."""
import random

from benchmarks.catalog19 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "show_intercom_video": (
        ("покажи видео с домофона", "show the intercom video"),
        ("кто у двери выведи картинку с домофона", "who's at the door show the intercom feed"),
        ("открой прямую трансляцию с видеодомофона", "open the live video doorbell feed"),
        ("хочу видеть кто сейчас у входа через домофон", "let me see who's at the entrance on the intercom"),
        ("на экран изображение с домофона пожалуйста", "put the door intercom picture on screen please"),
        ("посмотрим что там у двери включи видео домофона", "let's see the front door bring up the intercom video"),
        ("покажи что видит камера домофона", "show what the intercom camera sees"),
        ("дай взглянуть в видеоглазок", "let me look through the video doorbell"),
        ("сохрани снимок с домофона", "save a snapshot from the intercom"),
        ("покажи вчерашние записи домофона", "show yesterday's intercom recordings"),
        ("выключи видео с домофона", "hide the door intercom video"),
        ("увеличь картинку с домофона", "zoom in on the intercom picture"),
        ("покажи домофон нет я сам посмотрю", "show the intercom feed no I'll look myself"),
        ("не выводи видео с домофона", "don't show the door intercom video"),
    ),
    "start_intercom_talk": (
        ("включи голосовую связь по домофону", "turn on voice chat over the intercom"),
        ("дай поговорить с тем кто у двери", "let me talk to whoever's at the door"),
        ("ответь на домофон хочу поговорить", "answer the intercom so I can talk"),
        ("соедини меня по домофону с посетителем", "connect me to the visitor over the intercom"),
        ("начни разговор по домофону", "start a conversation on the door intercom"),
        ("включи двустороннюю связь у входной двери", "enable two way talk at the front door"),
        ("подними трубку домофона", "pick up the intercom"),
        ("хочу сказать пару слов курьеру через домофон", "I want to speak to the courier over the intercom"),
        ("закончи разговор по домофону", "end the intercom call"),
        ("открой подъездную дверь через домофон", "buzz the visitor in through the intercom"),
        ("прибавь громкость домофона", "turn up the intercom volume"),
        ("отключи звонок домофона", "silence the intercom chime"),
        ("ответь на домофон а нет не надо", "answer the intercom actually never mind"),
        ("не включай разговор по домофону", "don't start talking over the intercom"),
    ),
    "save_parking_spot": (
        ("запомни где я припарковался", "remember where I parked"),
        ("сохрани это место как парковку", "save this as my parking spot"),
        ("отметь здесь на карте мою машину", "mark my car right here on the map"),
        ("я оставляю машину тут запомни точку", "I'm leaving the car here save the location"),
        ("поставь метку парковки где мы сейчас", "drop a parking pin where we are"),
        ("машину поставили запиши координаты парковки", "we've parked record the parking coordinates"),
        ("здесь стоит мой автомобиль сохрани место", "my car is here save the spot"),
        ("пометь текущую позицию как место стоянки", "mark my current position as where I parked"),
        ("удали отметку парковки", "delete my parking marker"),
        ("найди поблизости бесплатную парковку", "find free parking nearby"),
        ("оплати час парковки", "pay for an hour of parking"),
        ("запомни номер места на парковке 42", "remember parking bay number 42"),
        ("запомни парковку стой я перееду", "save the parking spot wait I'm moving"),
        ("не сохраняй место где я припарковался", "don't save where I parked"),
    ),
    "show_parking_spot": (
        ("покажи где я припарковался", "show where I parked"),
        ("где на карте моя припаркованная машина", "where is my parked car on the map"),
        ("найди сохранённую метку парковки", "find my saved parking pin"),
        ("напомни где мы оставили машину", "remind me where we left the car"),
        ("открой на карте место моей стоянки", "bring up my parking spot on the map"),
        ("я забыл где припарковался покажи точку", "I forgot where I parked show me the pin"),
        ("хочу увидеть сохранённое место парковки автомобиля", "I'd like to see the saved car parking location"),
        ("куда я поставил машину покажи на карте", "where did I leave my car show me on the map"),
        ("сколько времени я уже стою на парковке", "how long have I been parked"),
        ("построй маршрут до припаркованной машины", "get directions to my parked car"),
        ("отправь другу место моей парковки", "send my parking location to a friend"),
        ("покажи историю всех мест парковки", "show my entire parking history"),
        ("покажи место стоянки нет вижу машину", "show my parking spot never mind I see the car"),
        ("не показывай где оставили машину", "don't show where we left the car"),
    ),
    "find_concerts": (
        ("покажи афишу концертов в Казани", "show concert listings in Kazan", ("казани", "kazan")),
        ("какие концерты скоро будут в Берлине", "what concerts are coming up in Berlin", ("берлине", "berlin")),
        ("найди живые выступления музыкантов в Вене", "find live music performances in Vienna", ("вене", "vienna")),
        ("кто даёт концерты в Праге", "who's playing concerts in Prague", ("праге", "prague")),
        ("хочу сходить на концерт в Туле что есть", "I want to catch a concert in Tula what's on", ("туле", "tula")),
        ("выведи расписание ближайших концертов в Риме", "bring up the upcoming concert schedule in Rome", ("риме", "rome")),
        ("где послушать живую музыку в Перми покажи концерты", "show me concerts with live music in Perm", ("перми", "perm")),
        ("поищи концертные выступления в Париже", "look for concerts in Paris", ("париже", "paris")),
        ("найди концертные залы в Вене", "find concert halls in Vienna"),
        ("купи два билета на концерт в Берлине", "buy two concert tickets in Berlin"),
        ("покажи концерты в Риме за прошлый год", "show last year's concerts in Rome"),
        ("найди только бесплатные концерты в Париже", "find only free concerts in Paris"),
        ("покажи концерты в Перми нет передумала", "show concerts in Perm actually I changed my mind"),
        ("не ищи концерты в Казани", "don't look for concerts in Kazan"),
    ),
    "find_plays": (
        ("найди спектакли в Париже", "find plays in Paris", ("париже", "paris")),
        ("что сейчас идёт в театрах Перми", "what plays are on in Perm theaters", ("перми", "perm")),
        ("покажи театральную афишу Берлина", "show the theater listings for Berlin", ("берлина", "berlin")),
        ("какие постановки можно посмотреть в Туле", "what stage productions can I see in Tula", ("туле", "tula")),
        ("хочу в театр в Казани какие есть спектакли", "I'd like to see a play in Kazan what's on", ("казани", "kazan")),
        ("посмотри ближайшие театральные представления в Вене", "look up upcoming theater performances in Vienna", ("вене", "vienna")),
        ("дай расписание спектаклей в Праге", "give me the schedule of plays in Prague", ("праге", "prague")),
        ("что ставят на театральных сценах Рима", "what plays are being staged in Rome", ("рима", "rome")),
        ("покажи карту театров Праги", "show a map of theaters in Prague"),
        ("отмени билеты на спектакль в Перми", "cancel my tickets to a play in Perm"),
        ("найди театральные курсы в Туле", "find acting classes in Tula"),
        ("покажи только детские спектакли в Казани", "show only children's plays in Kazan"),
        ("поищи спектакли в Вене нет забудь", "look for plays in Vienna no forget it"),
        ("не открывай театральную афишу Парижа", "don't open the Paris theater listings"),
    ),
    "locate_parcel": (
        ("где сейчас посылка Книги", "where is my Books parcel now", ("книги", "books")),
        ("посмотри куда доехал заказ Обувь", "see how far my Shoes order has gotten", ("обувь", "shoes")),
        ("проверь местоположение посылки Подарок", "check the location of the Gift package", ("подарок", "gift")),
        ("отследи где находится отправление Запчасти", "track down the current location of my Parts shipment", ("запчасти", "parts")),
        ("какой последний пункт прошла посылка Игрушки", "where was the Toys parcel last scanned", ("игрушки", "toys")),
        ("найди где застрял заказ Лампа", "find out where my Lamp order is stuck", ("лампа", "lamp")),
        ("покажи в доставке где посылка Чай", "show where the Tea parcel is in delivery tracking", ("чай", "tea")),
        ("мой заказ Семена сейчас где", "where's my Seeds shipment right now", ("семена", "seeds")),
        ("куда должна прийти посылка Чай", "what's the destination address for my Tea parcel"),
        ("покажи весь путь посылки Подарок", "show the full tracking history for Gift"),
        ("найди номер отслеживания заказа Обувь", "find the tracking number for my Shoes order"),
        ("измени адрес доставки заказа Книги", "change the delivery address on my Books order"),
        ("найди где посылка Игрушки ой нет уже вижу", "locate the Toys package wait I can see it"),
        ("не отслеживай посылку Семена", "don't track the Seeds shipment"),
    ),
    "parcel_delivery_time": (
        ("когда доставят посылку Чай", "when is my Tea parcel due", ("чай", "tea")),
        ("скажи срок доставки заказа Игрушки", "tell me when the Toys order should arrive", ("игрушки", "toys")),
        ("на какое число ожидается посылка Книги", "what date is my Books parcel expected", ("книги", "books")),
        ("во сколько привезут заказ Лампа", "what time will the Lamp order be delivered", ("лампа", "lamp")),
        ("проверь прогноз доставки отправления Семена", "check the delivery estimate for my Seeds shipment", ("семена", "seeds")),
        ("посылка Запчасти когда должна прийти", "when should the Parts package get here", ("запчасти", "parts")),
        ("покажи ожидаемую дату доставки заказа Обувь", "show the expected arrival date for my Shoes order", ("обувь", "shoes")),
        ("когда ждать посылку Подарок", "when can I expect the Gift parcel", ("подарок", "gift")),
        ("перенеси доставку заказа Лампа на пятницу", "move delivery of the Lamp order to Friday"),
        ("отмени доставку посылки Чай", "cancel delivery of the Tea package"),
        ("сколько стоит доставка заказа Обувь", "what's the delivery fee on my Shoes order"),
        ("пришли уведомление после доставки посылки Книги", "notify me when the Books parcel gets delivered"),
        ("проверь когда привезут заказ Семена нет отбой", "check when the Seeds order is due actually cancel that"),
        ("не узнавай дату доставки посылки Игрушки", "don't check the delivery date for the Toys package"),
    ),
    "set_screen_dim_delay": (
        ("пусть экран планшета тускнеет через 30 секунд", "dim the tablet screen after 30 seconds of inactivity", 30),
        ("выставь задержку затемнения экрана на сорок секунд", "set the screen dimming delay to forty seconds", 40),
        ("приглушай экран планшета после 15 секунд бездействия", "reduce tablet screen brightness after 15 idle seconds", 15),
        ("до снижения яркости экрана планшета поставь 60 секунд", "wait 60 seconds before dimming the tablet display", 60),
        ("настрой автозатемнение планшета через двадцать секунд", "set auto dim on the tablet to twenty seconds", 20),
        ("если планшет не трогаю 45 секунд убавляй яркость", "lower the brightness if I leave the tablet alone for 45 seconds", 45),
        ("затемнение дисплея после простоя поставь на десять секунд", "make the idle display dimming timeout ten seconds", 10),
        ("увеличь паузу до затемнения экрана планшета до 90 секунд", "raise the tablet screen dim delay to 90 seconds", 90),
        ("сделай экран планшета темнее прямо сейчас", "dim the tablet display right now"),
        ("снижай яркость планшета на 30 процентов", "reduce tablet brightness by 30 percent"),
        ("выключи автозатемнение экрана", "disable automatic screen dimming"),
        ("как быстро тускнеет экран планшета", "how long before the tablet screen dims"),
        ("затемняй экран после 20 секунд нет оставь как есть", "dim after 20 seconds wait leave it alone"),
        ("не ставь задержку затемнения экрана на 30 секунд", "don't set the screen dimming delay to 30 seconds"),
    ),
    "set_tablet_lock_delay": (
        ("поставь автоблокировку планшета через 60 секунд", "set tablet auto lock to 60 seconds", 60),
        ("блокируй планшет после 30 секунд бездействия", "lock the tablet after 30 idle seconds", 30),
        ("пусть планшет сам блокируется через 45 секунд", "have the tablet lock itself after 45 seconds", 45),
        ("для блокировки планшета выбери паузу двадцать секунд", "choose a twenty second delay before the tablet locks", 20),
        ("если планшет не трогают 90 секунд включай блокировку", "lock the tablet if nobody touches it for 90 seconds", 90),
        ("время до автоблокировки планшета сделай 120 секунд", "make the tablet auto lock timeout 120 seconds", 120),
        ("на планшете задержку блокировки поменяй на пятнадцать секунд", "change the tablet lock delay to fifteen seconds", 15),
        ("настрой автоматическую блокировку после 40 секунд простоя планшета", "turn on automatic locking after 40 seconds of tablet inactivity", 40),
        ("заблокируй планшет сейчас", "lock the tablet now"),
        ("поменяй обои экрана блокировки планшета", "change the tablet lock screen wallpaper"),
        ("увеличь задержку автоблокировки ещё на 30 секунд", "increase the auto lock delay by 30 seconds"),
        ("проверь включена ли автоблокировка планшета", "check if the tablet locks automatically"),
        ("автоблокировку планшета на 60 секунд нет забудь", "set tablet auto lock to 60 seconds no forget that"),
        ("не меняй задержку блокировки планшета на 20 секунд", "don't change the tablet lock delay to 20 seconds"),
    ),
    "save_seated_desk_height": (
        ("сохрани высоту стола для работы сидя 72 сантиметра", "save 72 centimeters as my sitting desk height", 72),
        ("на столе запомни 68 сантиметров для положения сидя", "remember 68 centimeters on the desk for sitting", 68),
        ("поменяй настройку стола сидя на 75 сантиметров", "change the seated desk preset to 75 centimeters", 75),
        ("для работы в кресле задай столу высоту 70 сантиметров", "set the desk height for working seated to 70 centimeters", 70),
        ("в режиме сидя выставь высоту стола 74 сантиметра", "set the desk sitting mode to 74 centimeters", 74),
        ("запиши в память стола для работы сидя 65 сантиметров", "store 65 centimeters in the desk memory for sitting", 65),
        ("пусть для положения сидя стол запомнит 73 сантиметра", "have the desk remember 73 centimeters as the seated position", 73),
        ("настрой высоту стола под кресло на 71 сантиметр", "set the seated height preset on my desk to 71 centimeters", 71),
        ("переведи стол в сохранённое положение сидя", "move my desk to its saved sitting position"),
        ("опусти сиденье кресла на 5 сантиметров", "lower the chair seat by 5 centimeters"),
        ("какая высота стола записана для работы сидя", "what desk height is saved for sitting"),
        ("сбрось настройки стола для положения сидя", "reset the sitting preset on the desk"),
        ("запомни высоту стола сидя 68 сантиметров нет подожди", "save 68 centimeters for sitting at the desk no wait"),
        ("не меняй высоту стола для работы сидя на 75 сантиметров", "don't change the sitting desk preset to 75 centimeters"),
    ),
    "save_standing_desk_height": (
        ("запомни высоту стола для работы стоя 110 сантиметров", "remember 110 centimeters as my standing desk height", 110),
        ("для стола в положении стоя сохрани 105 сантиметров", "save 105 centimeters on my desk for standing", 105),
        ("выставь для работы стоя высоту столешницы 115 сантиметров", "set the desk height for standing work to 115 centimeters", 115),
        ("в настройках стола для работы стоя укажи 98 сантиметров", "set 98 centimeters in the desk settings for standing", 98),
        ("поменяй режим стола стоя на 112 сантиметров", "change the standing desk preset to 112 centimeters", 112),
        ("в память стола занеси 108 сантиметров для положения стоя", "store 108 centimeters in the desk memory for standing", 108),
        ("для работы на ногах пусть стол запомнит 102 сантиметра", "have the desk remember 102 centimeters for working on my feet", 102),
        ("настрой стол в режиме стоя на 120 сантиметров", "set my desk standing mode to 120 centimeters", 120),
        ("подними стол до сохранённой высоты для работы стоя", "raise the desk to its saved standing position"),
        ("прибавь к высоте стола стоя 3 сантиметра", "add 3 centimeters to the standing desk preset"),
        ("напомни через час поработать стоя", "remind me in an hour to work standing up"),
        ("останови подъём стола", "stop the desk from rising"),
        ("сохрани высоту стола стоя 110 сантиметров нет отбой", "save 110 centimeters as my standing desk height actually cancel that"),
        ("не ставь высоту стола для работы стоя 105 сантиметров", "don't set my standing desk preset to 105 centimeters"),
    ),
    "food_calories": (
        ("сколько калорий в 100 граммах тофу", "how many calories in 100 grams of tofu", ("тофу", "tofu"), 100),
        ("посчитай калорийность 150 граммов риса", "calculate the calories in 150 grams of rice", ("риса", "rice"), 150),
        ("у меня 200 граммов йогурта сколько это килокалорий", "I have 200 grams of yogurt how many calories is that", ("йогурта", "yogurt"), 200),
        ("узнай калорийность порции лосося весом 120 граммов", "check the calories in a 120 gram serving of salmon", ("лосося", "salmon"), 120),
        ("проверь сколько калорий дают 80 граммов овсянки", "see how many calories 80 grams of oatmeal provides", ("овсянки", "oatmeal"), 80),
        ("какая энергетическая ценность у 30 граммов миндаля", "what's the calorie content of 30 grams of almonds", ("миндаля", "almonds"), 30),
        ("банан весит 90 граммов скажи калорийность", "my banana weighs 90 grams tell me the calories", ("банан", "banana"), 90),
        ("для порции чечевицы 180 граммов найди число калорий", "find the calorie count for 180 grams of lentils", ("чечевицы", "lentils"), 180),
        ("сколько жиров в 30 граммах миндаля", "how much fat is in 30 grams of almonds"),
        ("запиши что я съел 200 граммов йогурта", "log that I ate 200 grams of yogurt"),
        ("сколько граммов риса на 150 калорий", "how many grams of rice make 150 calories"),
        ("сравни калорийность риса и чечевицы", "compare the calorie content of rice and lentils"),
        ("посчитай калории в 120 граммах лосося нет забудь", "count calories in 120 grams of salmon no forget it"),
        ("не считай калории в 80 граммах овсянки", "don't count calories in 80 grams of oatmeal"),
    ),
    "food_protein": (
        ("сколько белка в 120 граммах лосося", "how much protein in 120 grams of salmon", ("лосося", "salmon"), 120),
        ("узнай содержание белка в 180 граммах чечевицы", "check the protein content of 180 grams of lentils", ("чечевицы", "lentils"), 180),
        ("посчитай белок на 30 граммов миндаля", "calculate protein for 30 grams of almonds", ("миндаля", "almonds"), 30),
        ("в порции тофу 100 граммов сколько там белка", "how much protein is in a 100 gram serving of tofu", ("тофу", "tofu"), 100),
        ("у меня 150 граммов риса сколько это граммов белка", "I have 150 grams of rice how many grams of protein is that", ("риса", "rice"), 150),
        ("проверь сколько протеина в 200 граммах йогурта", "look up protein in 200 grams of yogurt", ("йогурта", "yogurt"), 200),
        ("банан на 90 граммов скажи сколько в нём белка", "tell me how much protein a 90 gram banana has", ("банан", "banana"), 90),
        ("сколько белка дают 80 граммов овсянки", "how much protein does 80 grams of oatmeal provide", ("овсянки", "oatmeal"), 80),
        ("сколько углеводов в 150 граммах риса", "how many carbs in 150 grams of rice"),
        ("сколько надо лосося чтобы получить 30 граммов белка", "how much salmon provides 30 grams of protein"),
        ("где больше белка в тофу или йогурте", "which has more protein tofu or yogurt"),
        ("покажи продукты с высоким содержанием белка", "show foods high in protein"),
        ("узнай сколько белка в 30 граммах миндаля нет не надо", "check protein in 30 grams of almonds wait never mind"),
        ("не считай белок в 180 граммах чечевицы", "don't calculate the protein in 180 grams of lentils"),
    ),
    "plant_watering_reminders": (
        ("включи напоминания о поливе фикуса", "enable watering reminders for the ficus", ("фикуса", "ficus"), True),
        ("отключи уведомления о поливе кактуса", "turn off watering alerts for the cactus", ("кактуса", "cactus"), False),
        ("напоминай мне поливать орхидею", "remind me to water the orchid", ("орхидею", "orchid"), True),
        ("перестань напоминать про полив пальмы", "stop reminding me to water the palm", ("пальмы", "palm"), False),
        ("хочу получать напоминания когда пора полить алоэ", "I'd like reminders when the aloe needs water", ("алоэ", "aloe"), True),
        ("убери напоминания о поливе герани", "disable reminders to water the geranium", ("герани", "geranium"), False),
        ("сообщай когда нужно поливать папоротник", "let me know whenever the fern needs watering", ("папоротник", "fern"), True),
        ("выключи оповещения о поливе фиалки", "switch off watering notifications for the violet", ("фиалки", "violet"), False),
        ("когда последний раз поливали фикус", "when was the ficus last watered"),
        ("отметь что я полил кактус", "log that I watered the cactus"),
        ("напоминай поливать орхидею по пятницам", "remind me to water the orchid on Fridays"),
        ("включи автоматический полив пальмы", "enable automatic watering for the palm"),
        ("включи напоминания о поливе алоэ стой передумал", "enable watering reminders for aloe wait I changed my mind"),
        ("не отключай напоминания про полив герани", "don't disable watering reminders for the geranium"),
    ),
    "plant_fertilizer_reminders": (
        ("напоминай мне удобрять пальму", "remind me to fertilize the palm", ("пальму", "palm"), True),
        ("отключи напоминания о подкормке орхидеи", "disable feeding reminders for the orchid", ("орхидеи", "orchid"), False),
        ("включи уведомления когда пора подкормить герань", "enable notifications when the geranium needs fertilizer", ("герань", "geranium"), True),
        ("перестань сообщать что пора удобрять фикус", "stop reminding me to fertilize the ficus", ("фикус", "ficus"), False),
        ("хочу напоминания о внесении удобрений для кактуса", "I'd like fertilizer reminders for the cactus", ("кактуса", "cactus"), True),
        ("убери оповещения о подкормке папоротника", "turn off alerts to feed the fern", ("папоротника", "fern"), False),
        ("присылай напоминания когда фиалке нужна подкормка", "send reminders whenever the violet needs feeding", ("фиалке", "violet"), True),
        ("выключи напоминания про удобрения для алоэ", "switch off fertilizer notifications for the aloe", ("алоэ", "aloe"), False),
        ("какое удобрение нужно фикусу", "what fertilizer does the ficus need"),
        ("запиши что я подкормил герань", "record that I fed the geranium"),
        ("проверь включены ли напоминания про подкормку пальмы", "check if fertilizer reminders are on for the palm"),
        ("напомни завтра утром удобрить алоэ", "remind me tomorrow morning to fertilize the aloe"),
        ("отключи напоминания о подкормке кактуса нет оставь", "turn off fertilizer reminders for the cactus actually leave them on"),
        ("не включай напоминания об удобрении орхидеи", "don't enable fertilizer reminders for the orchid"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel19/menus-v1")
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
