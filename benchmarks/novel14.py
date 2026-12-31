"""Paired RU/EN requests held out from experiment 14 development."""
import random

from benchmarks.catalog14 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "tare_kitchen_scale": (
        ("обнули кухонные весы вместе с миской", "zero the kitchen scale with the bowl on it"),
        ("я поставила чашку на весы вычти её вес", "the cup is on the scale now subtract its weight"),
        ("нажми тару на кухонных весах", "press tare on my kitchen scale"),
        ("сбрось вес тарелки до нуля", "reset the plate weight to zero"),
        ("весы должны показывать ноль вместе с кастрюлей", "make the scale read zero with the pot on it"),
        ("учти этот контейнер как тару на весах", "tare the scale for this container"),
        ("давай взвесим без веса миски выставь ноль", "zero out the scale so we can leave the bowl out of the weight"),
        ("на кухонных весах сейчас пустая банка обнули их", "there's an empty jar on the kitchen scale zero it out"),
        ("отмени последнее обнуление кухонных весов", "undo the last tare on the kitchen scale"),
        ("сохрани вес этой миски как тару на будущее", "save this bowl weight as a tare preset for next time"),
        ("откалибруй кухонные весы", "calibrate my kitchen scale"),
        ("переключи кухонные весы на унции", "switch the kitchen scale to ounces"),
        ("вычти вес чашки ой нет оставь как есть", "tare the cup wait leave it as it is"),
        ("не обнуляй весы с миской", "don't zero the scale with the bowl on it"),
    ),
    "read_kitchen_scale": (
        ("скажи какой вес сейчас на кухонных весах", "tell me the weight on the kitchen scale right now"),
        ("что показывают весы на кухне", "what does the scale in the kitchen say"),
        ("озвучь показание кухонных весов", "read the kitchen scale out loud"),
        ("сколько там на весах я с тестом в руках", "how much is on the scale my hands are full of dough"),
        ("прочитай мне цифры с кухонных весов", "read me the numbers on the kitchen scale"),
        ("я за миской не вижу дисплей весов скажи вес", "the bowl is blocking the display tell me the weight on the scale"),
        ("назови вес того что сейчас на кухонных весах", "how heavy is what's on the kitchen scale now"),
        ("на кухне у весов погасла подсветка озвучь вес", "the kitchen scale backlight went out read me the weight"),
        ("скажи сколько было на весах до обнуления", "tell me the weight on the scale before I hit tare"),
        ("запомни этот вес с кухонных весов", "save this reading from the kitchen scale"),
        ("пусть весы говорят когда наберётся 200 граммов", "have the scale tell me when I reach 200 grams"),
        ("выключи голос на кухонных весах", "turn off the voice on the kitchen scale"),
        ("прочитай вес вслух нет я уже вижу", "read the weight out loud actually I can see it now"),
        ("не произноси показания кухонных весов", "don't say the kitchen scale reading out loud"),
    ),
    "select_front_camera": (
        ("переключи телефон на переднюю камеру", "switch my phone to the front camera"),
        ("мне нужна камера для селфи", "I want the selfie camera"),
        ("перейди на фронталку", "swap over to the front facing camera"),
        ("поверни камеру на меня я хочу себя видеть", "flip the camera to face me so I can see myself"),
        ("на телефоне выбери камеру со стороны экрана", "choose the camera on the screen side of my phone"),
        ("давай лучше через фронтальную камеру", "let's use the front camera instead"),
        ("поменяй основную камеру на переднюю", "switch from the rear camera to the front one"),
        ("хочу сделать селфи переключи камеру на меня", "I'd like a selfie flip the camera toward me"),
        ("сделай селфи через три секунды", "take a selfie in three seconds"),
        ("убери зеркальное отражение на передней камере", "turn off mirroring for the front camera"),
        ("проверь разрешение фронталки", "check the resolution of my selfie camera"),
        ("включи вспышку для селфи", "turn the selfie flash on"),
        ("давай на переднюю камеру а нет не надо", "switch to the front camera oh never mind"),
        ("не переключай на камеру для селфи", "don't switch to the selfie camera"),
    ),
    "select_rear_camera": (
        ("перейди на заднюю камеру телефона", "switch to the rear camera on my phone"),
        ("выбери основную камеру вместо фронтальной", "use the main camera instead of the selfie one"),
        ("покажи что передо мной переключись на заднюю камеру", "show what's in front of me flip to the back camera"),
        ("давай теперь снимать на основную камеру", "let's use the main rear camera now"),
        ("переключись с фронталки на заднюю", "swap from the front camera to the rear one"),
        ("мне нужна камера на обратной стороне телефона", "I need the camera on the back of my phone"),
        ("переверни камеру от меня на улицу", "flip the camera away from me toward the street"),
        ("верни на телефоне основную камеру", "put my phone back on the main camera"),
        ("включи широкий угол на задней камере", "select the wide angle lens on the rear camera"),
        ("запиши видео с основной камеры", "record a video with the back camera"),
        ("снимай на обе камеры одновременно", "use both cameras at the same time"),
        ("отключи сетку на задней камере", "hide the grid on my rear camera"),
        ("переключи на основную камеру стой отбой", "switch to the main camera wait cancel that"),
        ("не переходи на заднюю камеру телефона", "don't change to the phone's rear camera"),
    ),
    "find_audiobooks_by_author": (
        ("поищи аудиокниги Дюма", "find audiobooks by Dumas", ("дюма", "dumas")),
        ("какие книги Кристи есть в аудиоформате", "which books by Christie are available in audio", ("кристи", "christie")),
        ("найди в библиотеке аудиокниги где автор Толстой", "search my audiobook library for titles by Tolstoy", ("толстой", "tolstoy")),
        ("покажи что написал Гюго из того что можно послушать", "show me works written by Hugo that I can listen to", ("гюго", "hugo")),
        ("хочу послушать что-нибудь из того что написал Кинг поищи аудиокниги", "I'd like to hear something King wrote find me some audiobooks", ("кинг", "king")),
        ("есть в аудиотеке произведения Брэдбери", "are there any works by Bradbury in my audiobook library", ("брэдбери", "bradbury")),
        ("выведи список аудиокниг за авторством Остин", "list the audiobooks authored by Austen", ("остин", "austen")),
        ("в разделе аудиокниг выбери фильтр по автору Чехов", "in audiobooks filter by author Chekhov", ("чехов", "chekhov")),
        ("покажи электронные книги Дюма в текстовом виде", "show me ebooks by Dumas that I can read as text"),
        ("отсортируй все аудиокниги по фамилии автора", "sort all the audiobooks by author surname"),
        ("какую аудиокнигу Кристи я слушал последней", "which Christie audiobook did I listen to last"),
        ("покажи биографию писателя Гюго", "show me a biography of the writer Hugo"),
        ("найди аудиокниги Остин хотя нет передумала", "find audiobooks by Austen actually I've changed my mind"),
        ("не ищи аудиокниги по автору Кинг", "don't search for audiobooks by King"),
    ),
    "find_audiobooks_by_narrator": (
        ("найди аудиокниги которые читает Орлов", "find audiobooks read by Orlov", ("орлов", "orlov")),
        ("что в нашей аудиотеке озвучила Смирнова", "what has Smirnova narrated in our audiobook library", ("смирнова", "smirnova")),
        ("хочу послушать книги в исполнении Ли покажи варианты", "show me some audiobooks narrated by Lee", ("ли", "lee")),
        ("в аудиокнигах поставь фильтр по чтецу Морозов", "filter audiobooks by narrator Morozov", ("морозов", "morozov")),
        ("покажи список аудиокниг где диктор Соколова", "list the audiobooks with Sokolova as the reader", ("соколова", "sokolova")),
        ("есть книги в озвучке Ким", "do we have any books voiced by Kim", ("ким", "kim")),
        ("поищи в библиотеке аудиокниги где чтец Волков", "search the library for audiobooks with Volkov narrating", ("волков", "volkov")),
        ("какие аудиокниги начитал Белов", "which audiobooks has Belov recorded as a narrator", ("белов", "belov")),
        ("кто озвучивает эту аудиокнигу", "who narrates this audiobook"),
        ("включи отрывок из книги которую читает Орлов", "play a sample of a book read by Orlov"),
        ("покажи всех чтецов в библиотеке аудиокниг", "list all the narrators in my audiobook library"),
        ("подпишись на новые книги которые читает Волков", "subscribe to new recordings by the narrator Volkov"),
        ("поищи книги которые озвучила Ким нет забудь", "look for books narrated by Kim no forget that"),
        ("не ищи аудиокниги где читает Белов", "don't look for audiobooks narrated by Belov"),
    ),
    "walking_directions": (
        ("проложи пеший маршрут в музей", "give me walking directions to the museum", ("музей", "museum")),
        ("как отсюда дойти в парк", "how do I walk to the park from here", ("парк", "park")),
        ("покажи дорогу на вокзал пешком", "show me the way to the station on foot", ("вокзал", "station")),
        ("давай в центр пешком построй маршрут", "let's walk downtown get me directions", ("центр", "downtown")),
        ("мне в банк подскажи как пройти", "I'm heading to the bank tell me how to get there on foot", ("банк", "bank")),
        ("на карте найди пешеходный маршрут на пляж", "map out a walking route to the beach", ("пляж", "beach")),
        ("веди меня в театр я иду пешком", "guide me to the theater I'm walking", ("театр", "theater")),
        ("хочу прогуляться на рынок как туда попасть", "I'd like to walk to the market which way should I go", ("рынок", "market")),
        ("построй веломаршрут в парк", "map a cycling route to the park"),
        ("проложи пеший маршрут из театра в музей", "get walking directions from the theater to the museum"),
        ("сколько шагов я прошёл по дороге на пляж", "how many steps did I take walking to the beach"),
        ("проложи пеший маршрут в банк через рынок", "give me walking directions to the bank via the market"),
        ("подскажи как дойти в театр а нет уже нашёл", "tell me how to walk to the theater never mind I found it"),
        ("не строй пеший маршрут на вокзал", "don't plan a walking route to the station"),
    ),
    "driving_directions": (
        ("построй маршрут в банк на машине", "get me driving directions to the bank", ("банк", "bank")),
        ("как отсюда доехать на машине на рынок", "how do I drive to the market from here", ("рынок", "market")),
        ("за рулём еду в музей подскажи дорогу", "I'm driving to the museum show me the way", ("музей", "museum")),
        ("включи автомобильную навигацию в центр", "start driving navigation downtown", ("центр", "downtown")),
        ("проложи в навигаторе маршрут на пляж для автомобиля", "plot a route to the beach by car in the navigation app", ("пляж", "beach")),
        ("в парк поедем на машине веди", "we're going to the park by car guide us there", ("парк", "park")),
        ("хочу на машине в театр как проехать", "I'd like to drive to the theater which way do I go", ("театр", "theater")),
        ("покажи на карте как добраться на вокзал за рулём", "show me on the map how to drive to the station", ("вокзал", "station")),
        ("как доехать до театра на автобусе", "how do I get to the theater by bus"),
        ("отправь маршрут до музея на телефон", "send the driving route to the museum to my phone"),
        ("добавь рынок как остановку по пути в центр", "add the market as a stop on the drive downtown"),
        ("найди парковку у вокзала", "find parking near the station"),
        ("проложи путь в парк на машине нет отмени", "map a drive to the park no cancel that"),
        ("не включай автомобильную навигацию на пляж", "don't start driving navigation to the beach"),
    ),
    "set_oven_temperature": (
        ("поставь духовку на 180 градусов", "set the oven to 180 degrees Celsius", 180),
        ("для выпечки выбери 200 градусов в духовке", "choose 200 degrees Celsius for baking in the oven", 200),
        ("мне в духовке нужно 160 градусов", "I need the oven at 160 degrees", 160),
        ("выставь температуру духового шкафа 220 градусов", "set the oven temperature to 220 degrees", 220),
        ("пусть в духовке будет 190", "make it 190 degrees in the oven", 190),
        ("убавь нагрев духовки до 140 градусов", "bring the oven heat down to 140 degrees", 140),
        ("на духовке подними температуру до 210", "turn the oven up to 210", 210),
        ("вместо 180 поставь в духовке 170 градусов", "set the oven to 170 degrees instead of 180", 170),
        ("сколько градусов сейчас в духовке", "how hot is the oven right now"),
        ("прибавь в духовке 15 градусов", "raise the oven temperature by 15 degrees"),
        ("сообщи когда духовка нагреется до 200 градусов", "let me know when the oven gets to 200 degrees"),
        ("переключи духовку на режим с конвекцией", "switch the oven to convection mode"),
        ("выставь духовку на 190 градусов хотя нет забудь", "set the oven to 190 degrees actually forget it"),
        ("не поднимай температуру духовки до 220", "don't turn the oven up to 220"),
    ),
    "set_oven_cook_time": (
        ("поставь время выпечки в духовке на 25 минут", "set the oven baking time to 25 minutes", 25),
        ("в духовке будем готовить сорок минут выставь время", "we'll cook this in the oven for forty minutes set the cook time", 40),
        ("выбери на духовке длительность приготовления 35 минут", "choose a cooking time of 35 minutes on the oven", 35),
        ("пусть духовка печёт двадцать минут", "have the oven bake for twenty minutes", 20),
        ("на духовом шкафу задай время готовки 45 минут", "program the oven for 45 minutes of cooking", 45),
        ("выставь на духовке пятнадцать минут на выпечку", "give me fifteen minutes of baking time on the oven", 15),
        ("поменяй время запекания в духовке на 50 минут", "change the oven roasting time to 50 minutes", 50),
        ("мне нужно чтобы духовка работала десять минут", "I want the oven to cook for ten minutes", 10),
        ("через двадцать минут включи духовку", "start the oven in twenty minutes"),
        ("продли запекание в духовке на 5 минут", "add 5 minutes to the oven cooking time"),
        ("сколько времени осталось до отключения духовки", "how much time is left before the oven turns off"),
        ("поставь на микроволновке время готовки десять минут", "set the microwave cooking time to ten minutes"),
        ("давай в духовке 35 минут запекать стоп я передумал", "set the oven to bake for 35 minutes wait I changed my mind"),
        ("не меняй время выпечки в духовке на 40 минут", "don't change the oven bake time to 40 minutes"),
    ),
    "set_daily_step_goal": (
        ("установи дневную цель 8000 шагов", "set my daily goal to 8000 steps", 8000),
        ("хочу проходить 10000 шагов в день запиши как цель", "make it my goal to walk 10000 steps a day", 10000),
        ("на браслете выбери норму 7500 шагов за сутки", "set a target of 7500 steps per day on my fitness band", 7500),
        ("подними цель по шагам до 9000 в день", "raise my daily step goal to 9000", 9000),
        ("в шагомере поменяй цель на 6000 шагов в день", "change the pedometer target to 6000 steps a day", 6000),
        ("пусть моя дневная норма будет 5000 шагов", "make 5000 steps my daily target", 5000),
        ("поставь в трекере 12000 шагов в качестве цели на день", "on my tracker use 12000 as the daily step target", 12000),
        ("давай снизим план на день до 6500 шагов", "let's lower my goal to 6500 steps a day", 6500),
        ("сколько шагов осталось до дневной цели", "how many steps do I have left to meet my daily goal"),
        ("установи недельную цель 50000 шагов", "set my weekly step goal to 50000"),
        ("запиши что я прошёл 8000 шагов", "log that I walked 8000 steps"),
        ("уведомляй когда я пройду 10000 шагов", "notify me when I reach 10000 steps"),
        ("поменяй норму на 9000 шагов в день ой оставь прежнюю", "change my goal to 9000 steps a day actually keep the old one"),
        ("не ставь цель 7500 шагов на день", "don't set a daily goal of 7500 steps"),
    ),
    "set_daily_activity_goal": (
        ("сделай целью тридцать минут активности в день", "make thirty active minutes my goal each day", 30),
        ("поставь на браслете дневную норму активности 45 минут", "set a daily target of 45 active minutes on my band", 45),
        ("хочу двигаться по сорок минут в день задай такую цель", "set my goal to forty minutes of movement per day", 40),
        ("увеличь дневную цель по активным минутам до 60", "raise the daily active minutes goal to 60", 60),
        ("в фитнес-трекере выбери цель двадцать минут активности ежедневно", "choose a target of twenty active minutes a day in my fitness tracker", 20),
        ("давай по 35 минут активности в день поменяй план", "let's change my target to 35 minutes of activity each day", 35),
        ("для активных минут укажи дневную цель 50", "for active minutes set my daily goal at 50", 50),
        ("снизь норму активности за день до 15 минут", "lower my daily activity goal to 15 minutes", 15),
        ("сколько минут активности у меня за сегодня", "how many active minutes do I have today"),
        ("добавь десять минут к моей цели по активности", "add ten minutes to my activity goal"),
        ("поставь цель по активности на неделю 150 минут", "set my weekly activity target to 150 minutes"),
        ("запиши за вчера 45 минут активности", "log 45 active minutes for yesterday"),
        ("поставь цель 30 активных минут в день нет отбой", "set my goal to 30 active minutes a day no scratch that"),
        ("не меняй дневную норму активности на 50 минут", "don't change my daily activity goal to 50 minutes"),
    ),
    "dispense_pet_food": (
        ("насыпь Лаки 30 граммов корма", "dispense 30 grams of food for Lucky", ("лаки", "lucky"), 30),
        ("выдай сейчас Молли порцию корма 25 граммов", "give Molly a 25 gram serving of food now", ("молли", "molly"), 25),
        ("из кормушки насыпь Тедди сорок граммов", "drop forty grams from the feeder for Teddy", ("тедди", "teddy"), 40),
        ("покорми Рокки сейчас дай 50 граммов", "feed Rocky 50 grams right now", ("рокки", "rocky"), 50),
        ("для Бонни одну порцию на двадцать граммов пожалуйста", "one twenty gram portion of food for Bonnie please", ("бонни", "bonnie"), 20),
        ("пусть кормушка отсыплет Чарли 35 граммов", "have the feeder give Charlie 35 grams", ("чарли", "charlie"), 35),
        ("добавь пятнадцать граммов корма в миску Долли", "put fifteen grams of food in Dolly's bowl", ("долли", "dolly"), 15),
        ("Китти проголодалась выдай ей 10 граммов корма", "Kitty is hungry give her 10 grams of food", ("китти", "kitty"), 10),
        ("насыпь Лаки 30 граммов корма через час", "feed Lucky 30 grams in an hour"),
        ("сколько граммов кормушка только что выдала Молли", "how many grams did the feeder just dispense for Molly"),
        ("налей Тедди 100 миллилитров воды", "pour 100 milliliters of water for Teddy"),
        ("запиши что Рокки съел 50 граммов корма", "log that Rocky ate 50 grams of food"),
        ("выдай Бонни 20 граммов корма нет погоди не надо", "feed Bonnie 20 grams wait never mind"),
        ("не насыпай Чарли 35 граммов корма", "don't give Charlie 35 grams of food"),
    ),
    "set_daily_pet_ration": (
        ("задай Молли суточную норму корма 70 граммов", "set Molly's daily food allowance to 70 grams", ("молли", "molly"), 70),
        ("для Китти поставь в кормушке 60 граммов в день", "set the feeder to 60 grams a day for Kitty", ("китти", "kitty"), 60),
        ("пусть Лаки получает в общей сложности 150 граммов корма за сутки", "have Lucky get a total of 150 grams of food per day", ("лаки", "lucky"), 150),
        ("измени дневной рацион Чарли на 120 граммов", "change the daily ration for Charlie to 120 grams", ("чарли", "charlie"), 120),
        ("настрой кормушку чтобы она выдавала Тедди по 90 граммов в день", "program the feeder to give Teddy 90 grams every day", ("тедди", "teddy"), 90),
        ("снизь суточный объём корма для Рокки до 180 граммов", "lower Rocky's daily food allowance to 180 grams", ("рокки", "rocky"), 180),
        ("в кормушке выбери для Бонни дневную порцию 55 граммов", "on the feeder choose 55 grams as the daily ration for Bonnie", ("бонни", "bonnie"), 55),
        ("Долли теперь нужно восемьдесят граммов корма в день поменяй норму", "Dolly needs eighty grams of food a day update the allowance", ("долли", "dolly"), 80),
        ("проверь суточную норму корма Молли", "check the daily food allowance for Molly"),
        ("увеличь рацион Лаки на 15 граммов в сутки", "increase the daily ration for Lucky by 15 grams"),
        ("раздели дневной корм Тедди на четыре порции", "divide Teddy's daily ration into four meals"),
        ("перенеси утреннее кормление Китти на восемь часов", "move Kitty's morning feed to eight o'clock"),
        ("измени норму Рокки на 180 граммов в день нет оставь прежнюю", "set Rocky's allowance to 180 grams a day actually leave it alone"),
        ("не ставь Бонни дневную норму 55 граммов корма", "don't set a daily food allowance of 55 grams for Bonnie"),
    ),
    "set_kickoff_alerts": (
        ("включи уведомления о начале матчей Челси", "turn on kickoff alerts for Chelsea", ("челси", "chelsea"), True),
        ("отключи оповещения о старте игр Динамо", "disable alerts when Dynamo games start", ("динамо", "dynamo"), False),
        ("сообщай когда Наполи начинает играть", "let me know whenever Napoli kick off", ("наполи", "napoli"), True),
        ("перестань присылать уведомления о начале матчей Монако", "stop sending me notifications when Monaco matches begin", ("монако", "monaco"), False),
        ("хочу получать оповещения о стартовом свистке в матчах Порту", "I'd like an alert at the opening whistle of each Porto match", ("порту", "porto"), True),
        ("убери у Лацио уведомления о начале игры", "switch off match start notifications for Lazio", ("лацио", "lazio"), False),
        ("подпиши меня на уведомления о старте матчей Торино", "sign me up for Torino kickoff notifications", ("торино", "torino"), True),
        ("отпиши меня от оповещений о начале матчей Бордо", "unsubscribe me from Bordeaux kickoff alerts", ("бордо", "bordeaux"), False),
        ("предупреждай за час до начала каждого матча Динамо", "warn me an hour before every Dynamo match"),
        ("когда начнётся следующая игра Челси", "when is kickoff for the next Chelsea match"),
        ("присылай стартовые составы Наполи", "send me the starting lineups for Napoli"),
        ("включи прямую трансляцию матча Порту", "start a live stream of the Porto match"),
        ("включи оповещения о начале игр Монако стой передумал", "enable Monaco kickoff alerts wait I changed my mind"),
        ("не отключай уведомления о начале матчей Торино", "don't disable kickoff notifications for Torino"),
    ),
    "set_final_score_alerts": (
        ("присылай итоговый счёт каждого матча Динамо", "send me the final score of every Dynamo game", ("динамо", "dynamo"), True),
        ("выключи уведомления с результатами игр Челси", "turn off match result alerts for Chelsea", ("челси", "chelsea"), False),
        ("сообщай с каким счётом сыграл Порту после каждой игры", "tell me the score after each Porto match ends", ("порту", "porto"), True),
        ("отпиши меня от рассылки итоговых счетов Наполи", "unsubscribe me from Napoli final score notifications", ("наполи", "napoli"), False),
        ("включи для Монако оповещения с финальным счётом", "enable final score alerts for Monaco", ("монако", "monaco"), True),
        ("перестань сообщать мне результаты матчей Торино", "stop notifying me about Torino match results", ("торино", "torino"), False),
        ("хочу узнавать счёт по окончании каждого матча Лацио", "I'd like to get the score at full time for every Lazio match", ("лацио", "lazio"), True),
        ("убери уведомления с итогами игр Бордо", "switch off alerts with the results of Bordeaux games", ("бордо", "bordeaux"), False),
        ("как вчера сыграл Порту", "what was the final score in the Porto game yesterday"),
        ("сообщай о каждом голе Челси", "notify me every time Chelsea score a goal"),
        ("показывай результат Наполи после первого тайма", "show me the halftime score for Napoli"),
        ("присылай видеообзоры матчей Монако", "send me video highlights of Monaco games"),
        ("убери уведомления с результатами Динамо хотя нет оставь", "turn off Dynamo result alerts on second thought leave them on"),
        ("не включай оповещения об итоговом счёте игр Лацио", "don't turn on final score alerts for Lazio"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel14/menus-v1")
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
