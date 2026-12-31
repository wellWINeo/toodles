"""Paired RU/EN requests held out from experiment 29 development."""
import random

from benchmarks.catalog29 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "open_stage_curtain": (
        ("открой главный занавес на сцене", "open the main stage curtain"),
        ("раздвинь театральный занавес до конца", "pull the theater curtains all the way open"),
        ("подними занавес перед спектаклем", "raise the curtain for the show"),
        ("сцена готова открывай занавес", "the stage is ready open the curtain"),
        ("пусть главный занавес поднимется", "bring up the main curtain"),
        ("пора начинать раздвигай занавес", "time to start draw the curtain back"),
        ("открой всю сцену подними занавес", "reveal the whole stage raise the curtain"),
        ("занавес в зале открой полностью", "open the auditorium curtain all the way"),
        ("приоткрой занавес до середины", "open the stage curtain halfway"),
        ("проверь открыт ли занавес на сцене", "check if the stage curtain is open"),
        ("подними декорации на сцене", "raise the scenery on stage"),
        ("раздвинь шторы в гримёрной", "open the curtains in the dressing room"),
        ("открой занавес стой ещё рано", "open the curtain wait it's too early"),
        ("не поднимай главный занавес", "don't raise the main curtain"),
    ),
    "close_stage_curtain": (
        ("закрой занавес на сцене", "close the stage curtain"),
        ("опусти главный занавес", "lower the main curtain"),
        ("спектакль окончен задвинь занавес", "the show is over draw the curtain shut"),
        ("занавес в театре закрой до конца", "close the theater curtains all the way"),
        ("скрой сцену за занавесом", "hide the stage behind the curtain"),
        ("сведи обе половины главного занавеса", "bring both sides of the main curtain together"),
        ("давай опускай занавес перед сценой", "go ahead and bring the stage curtain down"),
        ("пора на антракт закрывай занавес", "time for intermission close the curtain"),
        ("опусти занавес на метр", "lower the stage curtain by a meter"),
        ("закрой боковые кулисы", "close the side curtains"),
        ("останови движение главного занавеса", "stop the main curtain from moving"),
        ("погаси свет на сцене", "turn off the stage lights"),
        ("опускай занавес хотя нет подожди", "bring the curtain down actually hold on"),
        ("не закрывай занавес на сцене", "don't close the stage curtain"),
    ),
    "game_quick_save": (
        ("сделай быстрое сохранение игры", "make a quick save of the game"),
        ("быстро сохрани мой прогресс в игре", "quick save my game progress"),
        ("в игре нажми быстрое сохранение", "hit quick save in the game"),
        ("запиши игру в слот быстрого сохранения", "save the game to the quick save slot"),
        ("перед боссом сделай квиксейв", "do a quick save before the boss"),
        ("давай здесь быстро сохранимся в игре", "let's quick save the game here"),
        ("обнови быстрое сохранение этой игры", "update the quick save for this game"),
        ("хочу сделать квиксейв на этом месте", "I'd like to quick save at this spot"),
        ("запиши игру в третий слот", "save the game in the third slot"),
        ("включи автосохранение в игре", "turn on autosave in the game"),
        ("покажи время последнего быстрого сохранения", "show the time of the last quick save"),
        ("скопируй сохранения игры в облако", "copy my game saves to the cloud"),
        ("сделай квиксейв нет погоди", "make a quick save no wait"),
        ("не перезаписывай быстрое сохранение игры", "don't overwrite the quick save"),
    ),
    "game_quick_load": (
        ("загрузи последний квиксейв", "load the latest quick save"),
        ("верни меня к быстрому сохранению в игре", "take me back to my quick save in the game"),
        ("в игре нажми быструю загрузку", "press quick load in the game"),
        ("продолжим игру с последнего быстрого сохранения", "let's resume the game from the last quick save"),
        ("загрузи игру из слота быстрого сохранения", "load the game from the quick save slot"),
        ("откати игру до квиксейва", "roll the game back to my quick save"),
        ("я проиграл давай быструю загрузку", "I lost let's do a quick load"),
        ("восстанови игру из последнего быстрого сохранения", "restore my game from the most recent quick save"),
        ("загрузи последнее автосохранение игры", "load the last autosave of the game"),
        ("начни уровень игры заново", "restart this game level"),
        ("удали последний квиксейв", "delete the latest quick save"),
        ("открой меню загрузки игры", "open the load game menu"),
        ("загрузи квиксейв хотя нет продолжаем", "load my quick save actually keep playing"),
        ("не загружай быстрое сохранение", "don't load the quick save"),
    ),
    "river_source": (
        ("где начинается Волга", "where does the Volga start", ("волга", "volga")),
        ("покажи исток реки Миссисипи", "show me the source of the Mississippi River", ("миссисипи", "mississippi")),
        ("откуда берёт начало Дунай", "where does the Danube originate", ("дунай", "danube")),
        ("скажи где исток Темзы", "tell me where the source of the Thames is", ("темзы", "thames")),
        ("в каком месте начинается Рейн", "where exactly does the Rhine begin", ("рейн", "rhine")),
        ("найди начало реки Ангары", "find the start of the Angara River", ("ангары", "angara")),
        ("откуда течёт Нева", "where does the Neva flow from", ("нева", "neva")),
        ("хочу узнать где берёт начало Сена", "I'd like to know where the Seine rises", ("сена", "seine")),
        ("какая высота истока Волги", "what's the elevation of the source of the Volga"),
        ("сколько километров в длину Дунай", "how many kilometers long is the Danube"),
        ("построй маршрут к истоку Темзы", "get directions to the source of the Thames"),
        ("через какие страны течёт Рейн", "which countries does the Rhine flow through"),
        ("найди исток Невы стоп не надо", "find the source of the Neva wait never mind"),
        ("не показывай где начинается Ангара", "don't show where the Angara starts"),
    ),
    "river_mouth": (
        ("куда впадает Дунай", "what does the Danube flow into", ("дунай", "danube")),
        ("найди устье Волги", "find the mouth of the Volga", ("волги", "volga")),
        ("где заканчивается река Ангара", "where does the Angara River end", ("ангара", "angara")),
        ("в какое море впадает Темза", "which sea does the Thames empty into", ("темза", "thames")),
        ("покажи где у Рейна устье", "show me where the Rhine meets the sea", ("рейна", "rhine")),
        ("куда несёт свои воды Сена", "where does the Seine empty", ("сена", "seine")),
        ("скажи где устье реки Миссисипи", "tell me where the mouth of the Mississippi is", ("миссисипи", "mississippi")),
        ("в какой залив впадает Нева", "which gulf does the Neva flow into", ("нева", "neva")),
        ("какие реки впадают в Волгу", "which rivers flow into the Volga"),
        ("какая ширина устья Невы", "how wide is the mouth of the Neva"),
        ("покажи фотографии дельты Миссисипи", "show photos of the Mississippi delta"),
        ("сколько мостов через Темзу", "how many bridges cross the Thames"),
        ("где устье Сены а нет забудь", "where's the mouth of the Seine actually forget it"),
        ("не ищи куда впадает Рейн", "don't look up where the Rhine empties"),
    ),
    "film_director": (
        ("кто снял фильм Начало", "who directed the film Inception", ("начало", "inception")),
        ("назови режиссёра Титаника", "name the director of Titanic", ("титаника", "titanic")),
        ("чей фильм Солярис кто режиссёр", "who's the director of the movie Solaris", ("солярис", "solaris")),
        ("найди кто поставил фильм Аватар", "find out who directed Avatar", ("аватар", "avatar")),
        ("кто режиссёр фильма Довод", "who's the director of Tenet", ("довод", "tenet")),
        ("скажи кто режиссёр Интерстеллара", "tell me who directed Interstellar", ("интерстеллара", "interstellar")),
        ("как зовут режиссёра фильма Амели", "what's the name of the director of Amelie", ("амели", "amelie")),
        ("посмотри кто снял фильм Гравитация", "check who directed the movie Gravity", ("гравитация", "gravity")),
        ("кто продюсер фильма Начало", "who produced Inception"),
        ("какие ещё фильмы снял режиссёр Титаника", "what other movies did the director of Titanic make"),
        ("кто играет главную роль в фильме Амели", "who plays the lead in Amelie"),
        ("назови сценариста фильма Довод", "name the screenwriter of Tenet"),
        ("найди режиссёра Аватара нет отбой", "find the director of Avatar no cancel that"),
        ("не говори кто снял Интерстеллар", "don't tell me who directed Interstellar"),
    ),
    "film_runtime": (
        ("сколько идёт фильм Довод", "how long is the movie Tenet", ("довод", "tenet")),
        ("какая продолжительность у Титаника", "what's the runtime of Titanic", ("титаника", "titanic")),
        ("скажи сколько длится фильм Начало", "tell me how long Inception runs", ("начало", "inception")),
        ("узнай хронометраж фильма Амели", "look up the running time of Amelie", ("амели", "amelie")),
        ("сколько времени займёт просмотр Интерстеллара", "how long will it take to watch Interstellar", ("интерстеллара", "interstellar")),
        ("сколько минут в фильме Гравитация", "how many minutes long is Gravity", ("гравитация", "gravity")),
        ("посмотри как долго идёт Солярис", "check how long Solaris is", ("солярис", "solaris")),
        ("мне нужна длительность фильма Аватар", "I need the runtime of Avatar", ("аватар", "avatar")),
        ("когда закончится ближайший сеанс Титаника", "when does the next showing of Titanic end"),
        ("сколько снимали фильм Начало", "how long did it take to shoot Inception"),
        ("в каком году вышел Довод", "what year did Tenet come out"),
        ("сколько осталось до конца фильма Амели", "how much time is left in Amelie"),
        ("посмотри сколько идёт Аватар хотя нет не надо", "check how long Avatar is actually never mind"),
        ("не ищи хронометраж фильма Солярис", "don't look up the runtime of Solaris"),
    ),
    "aquarium_day_light": (
        ("поставь дневной свет в аквариуме на 65 процентов", "set the aquarium day lights to 65 percent", 65),
        ("яркость аквариума днём сделай 40 процентов", "set the aquarium brightness to 40 percent during the day", 40),
        ("днём пусть аквариум светится на 80 процентов", "run the fish tank lights at 80 percent in the daytime", 80),
        ("для дневного режима аквариума выставь яркость 30 процентов", "set the brightness in aquarium day mode to 30 percent", 30),
        ("хочу 70 процентов дневной подсветки в аквариуме", "I want the daytime aquarium light at 70 percent", 70),
        ("убавь дневное освещение аквариума до 55 процентов", "dim the aquarium daytime lighting to 55 percent", 55),
        ("добавь света рыбкам днём до 90 процентов", "turn the daytime lights up to 90 percent for the fish", 90),
        ("в аквариуме настрой дневную яркость на 75 процентов", "adjust the fish tank's daytime brightness to 75 percent", 75),
        ("какая сейчас дневная яркость в аквариуме", "what's the current daytime brightness in the aquarium"),
        ("продли световой день в аквариуме до 10 часов", "extend the aquarium daylight period to 10 hours"),
        ("поменяй цвет дневной подсветки аквариума на белый", "change the daytime aquarium lighting to white"),
        ("поставь фильтр аквариума на 70 процентов", "set the aquarium filter to 70 percent"),
        ("дневной свет в аквариуме на 80 процентов нет оставь как есть", "aquarium day lights to 80 percent no leave them alone"),
        ("не ставь дневную яркость в аквариуме на 40 процентов", "don't set the aquarium daytime brightness to 40 percent"),
    ),
    "aquarium_night_light": (
        ("приглуши ночной свет в аквариуме до 5 процентов", "dim the aquarium night light to 5 percent", 5),
        ("выставь в аквариуме ночную яркость 12 процентов", "set the nighttime brightness in the tank to 12 percent", 12),
        ("ночью подсвечивай аквариум на 8 процентов", "light the aquarium at 8 percent at night", 8),
        ("сделай ночник в аквариуме на 15 процентов", "put the fish tank night light at 15 percent", 15),
        ("в ночном режиме аквариума нужна яркость 3 процента", "I need 3 percent brightness in aquarium night mode", 3),
        ("пусть ночью свет у рыбок будет на 10 процентов", "keep the lights at 10 percent for the fish at night", 10),
        ("настрой ночное освещение аквариума на 6 процентов", "adjust the aquarium night lighting to 6 percent", 6),
        ("прибавь ночную подсветку аквариума до 20 процентов", "turn the fish tank night light up to 20 percent", 20),
        ("когда включается ночной свет в аквариуме", "when does the aquarium night light come on"),
        ("сделай ночную подсветку аквариума синей", "make the aquarium night light blue"),
        ("запусти ночной режим аквариума в 9 вечера", "start aquarium night mode at 9 pm"),
        ("настрой ночник в спальне на 15 процентов", "set the bedroom night light to 15 percent"),
        ("поставь ночной свет рыбкам на 5 процентов хотя нет забудь", "set the fish tank night light to 5 percent actually forget it"),
        ("не меняй ночную яркость аквариума на 10 процентов", "don't change the aquarium night brightness to 10 percent"),
    ),
    "miles_to_kilometers": (
        ("переведи 12 миль в километры", "convert 12 miles to kilometers", 12),
        ("сколько километров в 5 милях", "how many kilometers are in 5 miles", 5),
        ("80 миль это сколько в километрах", "what's 80 miles in kilometers", 80),
        ("покажи расстояние в 35 миль в километрах", "show a distance of 35 miles in kilometers", 35),
        ("вырази 100 миль в километрах", "express 100 miles in kilometers", 100),
        ("если проехать 60 миль сколько это километров", "if I drive 60 miles how many kilometers is that", 60),
        ("пересчитай мне 8 миль в километры", "work out how many kilometers 8 miles is", 8),
        ("до города 24 мили скажи сколько километров", "it's 24 miles to town tell me how many kilometers that is", 24),
        ("сколько километров в 5 морских милях", "how many kilometers are in 5 nautical miles"),
        ("переведи 12 миль в метры", "convert 12 miles to meters"),
        ("сколько километров в час будет 60 миль в час", "what's 60 miles per hour in kilometers per hour"),
        ("как перевести мили в километры в уме", "how do I convert miles to kilometers in my head"),
        ("переведи 35 миль в километры а нет отмена", "convert 35 miles to kilometers no cancel that"),
        ("не переводи 8 миль в километры", "don't convert 8 miles to kilometers"),
    ),
    "kilometers_to_miles": (
        ("сколько миль в 100 километрах", "how many miles are in 100 kilometers", 100),
        ("переведи 35 километров в мили", "convert 35 kilometers to miles", 35),
        ("бегу 5 километров сколько это миль", "I'm running 5 kilometers how many miles is that", 5),
        ("12 километров это сколько в милях", "what's 12 kilometers in miles", 12),
        ("дай расстояние в 80 километров в милях", "give me the distance of 80 kilometers in miles", 80),
        ("вырази в милях 24 километра", "express 24 kilometers in miles", 24),
        ("сколько получится миль если проехать 60 километров", "how many miles would I cover if I drove 60 kilometers", 60),
        ("до дома 8 километров пересчитай в мили", "it's 8 kilometers home convert that to miles", 8),
        ("переведи 12 километров в морские мили", "convert 12 kilometers to nautical miles"),
        ("скажи сколько футов в 5 километрах", "tell me how many feet are in 5 kilometers"),
        ("какая формула перевода километров в мили", "what's the formula for converting kilometers to miles"),
        ("поменяй километры на мили в навигаторе", "switch from kilometers to miles in the navigation app"),
        ("посчитай сколько миль в 80 километрах нет передумал", "work out 80 kilometers in miles no I changed my mind"),
        ("не пересчитывай 24 километра в мили", "don't convert 24 kilometers to miles"),
    ),
    "shorten_garment": (
        ("укороти юбку на выкройке на 5 сантиметров", "shorten the skirt in the pattern by 5 centimeters", ("юбку", "skirt"), 5),
        ("сделай платье на 7 сантиметров короче", "make the dress 7 centimeters shorter", ("платье", "dress"), 7),
        ("убери у брюк 3 сантиметра длины", "take 3 centimeters off the length of the trousers", ("брюк", "trousers"), 3),
        ("на выкройке уменьши длину пальто на 8 сантиметров", "reduce the coat length in the pattern by 8 centimeters", ("пальто", "coat"), 8),
        ("хочу укоротить тунику на 4 сантиметра", "I'd like to shorten the tunic by 4 centimeters", ("тунику", "tunic"), 4),
        ("рубашку сделай покороче на 2 сантиметра", "make the shirt shorter by 2 centimeters", ("рубашку", "shirt"), 2),
        ("сними 6 сантиметров с длины плаща", "take 6 centimeters off the length of the raincoat", ("плаща", "raincoat"), 6),
        ("на этой выкройке укороти шорты на 10 сантиметров", "shorten the shorts by 10 centimeters on this pattern", ("шорты", "shorts"), 10),
        ("сделай юбку длиной 60 сантиметров", "make the skirt 60 centimeters long"),
        ("укороти рукава рубашки на 2 сантиметра", "shorten the shirt sleeves by 2 centimeters"),
        ("уменьши ширину брюк на 3 сантиметра", "reduce the width of the trousers by 3 centimeters"),
        ("на сколько сантиметров можно укоротить пальто", "how many centimeters can I shorten the coat by"),
        ("укороти плащ на 6 сантиметров нет оставь", "shorten the raincoat by 6 centimeters no leave it"),
        ("не укорачивай платье на 7 сантиметров", "don't shorten the dress by 7 centimeters"),
    ),
    "lengthen_garment": (
        ("удлини платье на 6 сантиметров", "lengthen the dress by 6 centimeters", ("платье", "dress"), 6),
        ("на выкройке добавь юбке 10 сантиметров длины", "add 10 centimeters to the skirt length in the pattern", ("юбке", "skirt"), 10),
        ("сделай пальто на 4 сантиметра длиннее", "make the coat 4 centimeters longer", ("пальто", "coat"), 4),
        ("увеличь длину рубашки на 5 сантиметров", "increase the shirt length by 5 centimeters", ("рубашки", "shirt"), 5),
        ("прибавь к длине брюк 2 сантиметра", "add 2 centimeters to the length of the trousers", ("брюк", "trousers"), 2),
        ("нужно удлинить плащ на 8 сантиметров", "I need the raincoat lengthened by 8 centimeters", ("плащ", "raincoat"), 8),
        ("пусть шорты будут на 3 сантиметра длиннее", "let's make the shorts 3 centimeters longer", ("шорты", "shorts"), 3),
        ("в редакторе выкроек удлини тунику на 7 сантиметров", "extend the tunic by 7 centimeters in the pattern editor", ("тунику", "tunic"), 7),
        ("удлини платье до 95 сантиметров", "lengthen the dress to 95 centimeters"),
        ("сделай воротник рубашки длиннее на 2 сантиметра", "make the shirt collar 2 centimeters longer"),
        ("добавь юбке 5 сантиметров в талии", "add 5 centimeters to the skirt waist"),
        ("какая сейчас длина плаща на выкройке", "what's the current length of the raincoat in the pattern"),
        ("удлини тунику на 7 сантиметров стой не надо", "lengthen the tunic by 7 centimeters wait never mind"),
        ("не добавляй к длине брюк 2 сантиметра", "don't add 2 centimeters to the length of the trousers"),
    ),
    "channel_subtitles": (
        ("включи субтитры на канале Спорт", "turn on subtitles on the Sports channel", ("спорт", "sports"), True),
        ("отключи субтитры для телеканала Мир", "turn off subtitles for the World channel", ("мир", "world"), False),
        ("на канале История показывай субтитры", "show subtitles on the History channel", ("история", "history"), True),
        ("убери субтитры на канале Кино", "remove subtitles on the Movies channel", ("кино", "movies"), False),
        ("хочу смотреть канал Природа с субтитрами", "I want to watch the Nature channel with subtitles", ("природа", "nature"), True),
        ("на канале Наука скрой субтитры", "hide the subtitles on the Science channel", ("наука", "science"), False),
        ("добавь субтитры к передачам канала Мода", "enable captions for shows on the Fashion channel", ("мода", "fashion"), True),
        ("канал Новости давай без субтитров", "let's watch the News channel without subtitles", ("новости", "news"), False),
        ("увеличь шрифт субтитров на канале Спорт", "make the subtitles larger on the Sports channel"),
        ("на каком языке субтитры на канале Мир", "what language are the subtitles on the World channel"),
        ("включи субтитры на всех каналах", "enable subtitles on all channels"),
        ("сдвинь субтитры на канале Кино на секунду", "shift subtitles by a second on the Movies channel"),
        ("включи субтитры на канале Мода нет передумала", "turn on subtitles on the Fashion channel no I changed my mind"),
        ("не отключай субтитры на канале Наука", "don't disable subtitles on the Science channel"),
    ),
    "channel_audio_description": (
        ("включи тифлокомментарий на канале История", "enable audio description on the History channel", ("история", "history"), True),
        ("убери звуковое описание на канале Природа", "turn off audio description on the Nature channel", ("природа", "nature"), False),
        ("описывай вслух что происходит на канале Кино", "describe what's happening on screen on the Movies channel", ("кино", "movies"), True),
        ("отключи тифлокомментарий для канала Спорт", "disable audio description for the Sports channel", ("спорт", "sports"), False),
        ("хочу смотреть телеканал Мир с тифлокомментарием", "I want to watch the World channel with audio description", ("мир", "world"), True),
        ("на канале Мода выключи описание происходящего на экране", "switch off the description of the action on the Fashion channel", ("мода", "fashion"), False),
        ("добавь аудиоописание на канале Наука", "switch on descriptive audio on the Science channel", ("наука", "science"), True),
        ("давай канал Новости без тифлокомментария", "let's watch the News channel without audio description", ("новости", "news"), False),
        ("есть ли тифлокомментарий на канале История", "is audio description available on the History channel"),
        ("сделай тифлокомментарий на канале Кино громче", "turn up the audio description on the Movies channel"),
        ("включи дубляж на канале Природа", "turn on dubbing on the Nature channel"),
        ("найди передачи с аудиоописанием на канале Наука", "find shows with audio description on the Science channel"),
        ("выключи тифлокомментарий на канале Спорт хотя нет оставь", "turn off audio description on the Sports channel actually leave it on"),
        ("не включай звуковое описание на канале Мир", "don't turn on audio description on the World channel"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel29/menus-v1")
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
