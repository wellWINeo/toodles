"""Paired RU/EN requests held out from experiment 15 development."""
import random

from benchmarks.catalog15 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "open_garage_door": (
        ("открой ворота гаража", "open the garage door"),
        ("я подъезжаю подними гаражные ворота", "I'm pulling up raise the garage door"),
        ("открой гараж полностью", "open up the garage all the way"),
        ("мне пора выезжать открой гараж", "I'm heading out get the garage open"),
        ("подними ворота в гараже до конца", "lift the garage door as far as it goes"),
        ("заезжаю в гараж открывай ворота", "I'm pulling into the garage open the door"),
        ("можешь открыть гаражные ворота", "can you open the garage door for me"),
        ("пусть ворота гаража поднимутся", "send the garage door up"),
        ("открой гараж наполовину", "open the garage door halfway"),
        ("проверь открыты ли ворота гаража", "see if the garage door is open"),
        ("открой въездные ворота во двор", "open the driveway gate"),
        ("открывай гараж при моём приближении", "open the garage whenever I approach"),
        ("открой гаражные ворота нет погоди отбой", "open the garage door wait scratch that"),
        ("не поднимай ворота гаража", "don't raise the garage door"),
    ),
    "close_garage_door": (
        ("закрой гаражные ворота", "close the garage door"),
        ("я уже выехал опусти ворота гаража", "I'm out now lower the garage door"),
        ("закрой за мной гараж", "shut the garage behind me"),
        ("опусти гаражные ворота до самого низа", "bring the garage door all the way down"),
        ("машина внутри закрывай гараж", "the car is inside go ahead and close the garage"),
        ("убедись что гараж закрыт опусти ворота", "make sure the garage is shut pull the door down"),
        ("гараж пора закрывать опускай ворота", "time to shut the garage send the door down"),
        ("закрой пожалуйста ворота в гараже до конца", "please shut the garage door completely"),
        ("закрой гараж через десять минут", "close the garage in ten minutes"),
        ("запри замок на гаражных воротах", "lock the garage door"),
        ("останови опускание гаражных ворот", "stop the garage door from coming down"),
        ("когда последний раз закрывали гараж", "when was the garage last closed"),
        ("опусти ворота гаража а нет оставь открытыми", "lower the garage door actually leave it open"),
        ("не закрывай за мной гараж", "don't shut the garage behind me"),
    ),
    "fill_bathtub": (
        ("набери мне ванну", "run me a bath"),
        ("начни наполнять ванну водой", "start filling the bathtub with water"),
        ("приготовь мне ванну как обычно", "draw my usual bath"),
        ("хочу полежать в ванне набери воды", "I want a soak fill up the tub"),
        ("включи автоматический набор ванны", "start the automatic bath filler"),
        ("пусть ванна наполнится как всегда", "fill the bath like you usually do"),
        ("сделай мне ванну с обычными настройками", "run a bath with my regular settings"),
        ("набери воды в ванну до привычного уровня", "fill the tub to my usual level"),
        ("набери ванну к девяти вечера", "run a bath for nine tonight"),
        ("поменяй температуру воды в ванне", "change the bath water temperature"),
        ("набери только половину ванны", "fill the bathtub only halfway"),
        ("останови наполнение ванны", "stop filling the tub"),
        ("набери ванну ой нет я лучше в душ", "run a bath actually I'll take a shower instead"),
        ("не набирай мне ванну", "don't run me a bath"),
    ),
    "drain_bathtub": (
        ("спусти воду из ванны", "drain the bathtub"),
        ("открой слив в ванне", "open the bathtub drain"),
        ("я помылся сливай ванну", "I'm done bathing empty the tub"),
        ("выпусти всю воду из ванны", "let all the water out of the bath"),
        ("вытащи пробку из ванны", "pull the plug in the bathtub"),
        ("пусть вода из ванны уйдёт", "let the bath water drain away"),
        ("включи слив воды в ванне", "start draining the bath"),
        ("ванну можно уже опустошить", "you can empty the bathtub now"),
        ("закрой слив ванны", "close the bath drain"),
        ("слей треть воды из ванны", "drain a third of the bath water"),
        ("открой слив в раковине", "open the sink drain"),
        ("проверь ушла ли вода из ванны", "check if the tub has drained"),
        ("спусти воду в ванне нет оставь её", "drain the bath no leave the water in"),
        ("не открывай слив в ванне", "don't open the bathtub drain"),
    ),
    "find_synonyms": (
        ("подбери синоним к слову быстрый", "find a synonym for fast", ("быстрый", "fast")),
        ("как ещё сказать красивый", "what's another word for beautiful", ("красивый", "beautiful")),
        ("каким словом можно заменить грустный", "what word can I use instead of sad", ("грустный", "sad")),
        ("мне нужно что-то похожее по смыслу на слово храбрый", "I need words similar in meaning to brave", ("храбрый", "brave")),
        ("как сказать по-другому громко", "what's another way to say loudly", ("громко", "loudly")),
        ("поищи в словаре синонимы слова радость", "look up synonyms for joy in the dictionary", ("радость", "joy")),
        ("что значит то же самое что холодный", "what means the same as cold", ("холодный", "cold")),
        ("маленький дай мне пару синонимов", "small give me a couple of synonyms", ("маленький", "small")),
        ("подбери рифму к слову радость", "find a rhyme for joy"),
        ("как правильно пишется красивый", "how do you spell beautiful"),
        ("переведи слово быстрый на испанский", "translate fast into Spanish"),
        ("прочитай пример со словом громко", "read an example using loudly"),
        ("найди синоним слова храбрый нет уже вспомнил", "find a synonym for brave never mind I remember"),
        ("не подбирай синонимы к слову грустный", "don't look for synonyms for sad"),
    ),
    "find_antonyms": (
        ("назови антоним к слову холодный", "give me an antonym for cold", ("холодный", "cold")),
        ("что противоположно слову маленький", "what's the opposite of small", ("маленький", "small")),
        ("подбери слово обратное по смыслу слову красивый", "find a word opposite in meaning to beautiful", ("красивый", "beautiful")),
        ("как сказать наоборот громко", "how do you say the opposite of loudly", ("громко", "loudly")),
        ("радость какие у этого слова антонимы", "joy what are its antonyms", ("радость", "joy")),
        ("мне нужна полная противоположность слова храбрый", "I need the exact opposite of brave", ("храбрый", "brave")),
        ("в словаре найди антонимы слова грустный", "check the dictionary for antonyms of sad", ("грустный", "sad")),
        ("быстрый а как будет наоборот", "which word means the reverse of fast", ("быстрый", "fast")),
        ("прочитай слово быстрый задом наперёд", "say the word fast backwards"),
        ("объясни что такое антоним", "explain what an antonym is"),
        ("покажи однокоренные слова к слову холодный", "show words with the same root as cold"),
        ("какая часть речи слово громко", "what part of speech is loudly"),
        ("подбери антоним к слову радость а нет забудь", "look up an antonym for joy actually forget it"),
        ("не ищи антоним к слову маленький", "don't look up the opposite of small"),
    ),
    "store_opening_time": (
        ("во сколько сегодня открывается магазин Маяк", "when does Beacon open today", ("маяк", "beacon")),
        ("со скольки работает книжный Глобус", "what time does the Globe bookstore open", ("глобус", "globe")),
        ("узнай время открытия магазина Весна", "check the opening time for the Spring store", ("весна", "spring")),
        ("когда утром начинает работать супермаркет Лотос", "when does Lotus supermarket open this morning", ("лотос", "lotus")),
        ("с какого часа можно зайти в магазин Радуга", "how early can I shop at Rainbow", ("радуга", "rainbow")),
        ("во сколько бутик Жасмин открывает двери", "when does Jasmine boutique open its doors", ("жасмин", "jasmine")),
        ("магазин Орбита сегодня со скольки", "what's today's opening time for Orbit", ("орбита", "orbit")),
        ("скажи к какому часу приходить на открытие магазина Клевер", "what time should I arrive for Clover to open", ("клевер", "clover")),
        ("когда откроется Маяк в воскресенье", "when does Beacon open on Sundays"),
        ("магазин Лотос уже открыт", "is Lotus open right now"),
        ("как доехать до магазина Весна", "how do I get to the Spring store"),
        ("найди ближайший открытый книжный магазин", "find the nearest open bookstore"),
        ("проверь во сколько открывается Клевер нет уже знаю", "check when Clover opens never mind I know"),
        ("не ищи время открытия магазина Радуга", "don't check the opening time for Rainbow"),
    ),
    "store_closing_time": (
        ("до скольки сегодня работает магазин Радуга", "how late is Rainbow open today", ("радуга", "rainbow")),
        ("во сколько закрывается супермаркет Лотос", "when does Lotus supermarket close", ("лотос", "lotus")),
        ("узнай время закрытия магазина Орбита", "look up the closing time for Orbit", ("орбита", "orbit")),
        ("когда заканчивается рабочий день у магазина Маяк", "when does Beacon close for the day", ("маяк", "beacon")),
        ("до какого часа можно зайти в книжный Глобус", "how late can I shop at the Globe bookstore", ("глобус", "globe")),
        ("магазин Клевер сегодня до скольки", "what time is Clover open until today", ("клевер", "clover")),
        ("проверь когда вечером закрывается бутик Жасмин", "check when Jasmine boutique shuts this evening", ("жасмин", "jasmine")),
        ("подскажи до которого часа открыт магазин Весна", "tell me how late the Spring store stays open", ("весна", "spring")),
        ("до скольки работает Клевер по субботам", "how late is Clover open on Saturdays"),
        ("предупреди за полчаса до закрытия магазина Маяк", "remind me half an hour before Beacon closes"),
        ("покажи недельное расписание магазина Весна", "show the weekly hours for the Spring store"),
        ("магазин Орбита закрылся навсегда", "has Orbit closed permanently"),
        ("когда закрывается Лотос ой нет уже вижу", "when does Lotus close actually I can see it"),
        ("не узнавай до скольки работает книжный Глобус", "don't look up when the Globe bookstore closes"),
    ),
    "request_hotel_towels": (
        ("принесите в номер два полотенца", "bring two towels to my room", 2),
        ("попроси у горничной ещё 3 полотенца", "ask housekeeping for 3 extra towels", 3),
        ("нам в номер нужно четыре дополнительных полотенца", "we need four more towels in our room", 4),
        ("закажи на ресепшене ещё одно полотенце", "request one more towel from reception", 1),
        ("можно нам пять полотенец в номер", "could we get five towels sent up", 5),
        ("пусть в отеле принесут ещё 2 полотенца", "have the hotel send up 2 extra towels", 2),
        ("не хватает полотенец закажи ещё 3", "I'm short on towels order 3 more", 3),
        ("позови горничную пусть принесёт одно полотенце", "have housekeeping bring one towel", 1),
        ("заберите из номера два мокрых полотенца", "collect two wet towels from my room"),
        ("принесите в номер три халата", "send three robes up to my room"),
        ("сколько стоит дополнительное полотенце", "how much is an extra towel"),
        ("пришлите два полотенца завтра утром", "send two towels up tomorrow morning"),
        ("закажи в номер два полотенца нет мы нашли", "order two towels for the room never mind we found some"),
        ("не заказывай три лишних полотенца в номер", "don't order three extra towels for my room"),
    ),
    "request_hotel_pillows": (
        ("попроси принести в номер ещё одну подушку", "ask for one more pillow for my room", 1),
        ("на ресепшене запроси 2 дополнительные подушки", "request 2 extra pillows from the front desk", 2),
        ("можно нам три подушки в номер", "could we have three pillows sent up", 3),
        ("пусть горничная принесёт четыре подушки", "have housekeeping bring four pillows", 4),
        ("нужна ещё 1 подушка в гостиничный номер", "I need 1 more pillow in my hotel room", 1),
        ("закажи у отеля ещё пять подушек", "order five more pillows from the hotel", 5),
        ("пришлите к нам в номер две подушки пожалуйста", "please send two pillows up to our room", 2),
        ("нам мало подушек попроси ещё 3 у горничной", "we're short on pillows ask housekeeping for 3 more", 3),
        ("поменяйте наволочки на двух подушках", "change the pillowcases on two pillows"),
        ("заберите лишнюю подушку из номера", "take the extra pillow out of my room"),
        ("принесите в номер одно одеяло", "bring one blanket to the room"),
        ("есть в отеле ортопедические подушки", "does the hotel have orthopedic pillows"),
        ("пришлите в номер три подушки нет уже не нужно", "send three pillows to the room actually never mind"),
        ("не проси у горничной две дополнительные подушки", "don't ask housekeeping for two more pillows"),
    ),
    "set_bed_head_angle": (
        ("подними изголовье кровати до 30 градусов", "raise the head of the bed to 30 degrees", 30),
        ("выставь наклон спинки кровати сорок градусов", "set the bed backrest to forty degrees", 40),
        ("хочу чтобы изголовье было под углом 25 градусов", "I want the head of my bed at 25 degrees", 25),
        ("на кровати сделай угол под спиной двадцать градусов", "set the bed angle under my back to twenty degrees", 20),
        ("для чтения поставь спинку кровати на 45 градусов", "for reading put the bed backrest at 45 degrees", 45),
        ("опусти изголовье до 15 градусов", "lower the head of my bed to 15 degrees", 15),
        ("выбери угол наклона изголовья пятьдесят градусов", "choose a fifty degree angle for the head of the bed", 50),
        ("настрой верхнюю часть кровати на 35 градусов", "adjust the upper section of the bed to 35 degrees", 35),
        ("приподними изголовье ещё на десять градусов", "raise the head of my bed another ten degrees"),
        ("сохрани этот наклон спинки кровати для чтения", "save this backrest position for reading in bed"),
        ("какой сейчас угол у изголовья", "what angle is the head of the bed at now"),
        ("подними всю кровать на 15 сантиметров", "lift the whole bed by 15 centimeters"),
        ("поставь изголовье на 25 градусов стоп не надо", "set the bed head to 25 degrees stop forget it"),
        ("не поднимай спинку кровати до 45 градусов", "don't raise the bed backrest to 45 degrees"),
    ),
    "set_bed_foot_angle": (
        ("подними кровать в ногах до 15 градусов", "raise the foot of the bed to 15 degrees", 15),
        ("выставь на кровати угол под ногами двадцать градусов", "set the angle under my legs on the bed to twenty degrees", 20),
        ("пусть ножная секция кровати будет под углом 25 градусов", "put the leg section of my bed at 25 degrees", 25),
        ("опусти нижнюю часть кровати до 10 градусов", "lower the foot end of my bed to 10 degrees", 10),
        ("сделай наклон кровати со стороны ног тридцать градусов", "set the foot section of the bed to thirty degrees", 30),
        ("для ног выбери на кровати наклон 12 градусов", "choose a 12 degree angle for my legs on the bed", 12),
        ("настрой секцию для ног на пять градусов", "adjust the bed leg rest to five degrees", 5),
        ("хочу угол 18 градусов в ногах у кровати", "I want the foot of the bed at 18 degrees", 18),
        ("уменьши наклон ножной секции на пять градусов", "reduce the angle of the bed leg rest by five degrees"),
        ("включи массаж ног на кровати", "start the foot massage on the bed"),
        ("измени угол подножки кресла на 20 градусов", "set the recliner footrest to 20 degrees"),
        ("проверь угол кровати со стороны ног", "check the angle at the foot of the bed"),
        ("подними ноги на кровати до 20 градусов нет отбой", "raise the bed leg rest to 20 degrees no cancel that"),
        ("не опускай ножную секцию кровати до 10 градусов", "don't lower the foot end of the bed to 10 degrees"),
    ),
    "log_expense": (
        ("запиши расход 350 на такси", "log an expense of 350 for taxis", ("такси", "taxis"), 350),
        ("потратил 1200 на продукты внеси в бюджет", "I spent 1200 on groceries put it in my budget", ("продукты", "groceries"), 1200),
        ("в категорию одежда добавь покупку на 600", "record a purchase of 600 under clothing", ("одежда", "clothing"), 600),
        ("внеси 180 в расходы на кофе", "add 180 to my expenses for coffee", ("кофе", "coffee"), 180),
        ("за кино отдал 450 отметь трату", "I paid 450 for movies log that expense", ("кино", "movies"), 450),
        ("запиши в траты на транспорт 90", "put down 90 as a transport expense", ("транспорт", "transport"), 90),
        ("в расходах укажи 700 за книги", "enter 700 for books in my expenses", ("книги", "books"), 700),
        ("учти покупку на 250 по категории подарки", "record a purchase of 250 in the gifts category", ("подарки", "gifts"), 250),
        ("удали последний расход на одежду", "delete the latest clothing expense"),
        ("сколько я потратил на такси сегодня", "how much have I spent on taxis today"),
        ("отметь возврат 600 за одежду", "record a refund of 600 for clothing"),
        ("перенеси расход 700 из категории книги в подарки", "move the 700 expense from books to gifts"),
        ("запиши 350 за такси нет уже внесли", "log 350 for taxis no that's already recorded"),
        ("не записывай трату 180 на кофе", "don't record the expense of 180 for coffee"),
    ),
    "set_monthly_budget": (
        ("на продукты поставь лимит 9000 в месяц", "limit my spending on groceries to 9000 a month", ("продукты", "groceries"), 9000),
        ("установи месячный бюджет на такси 3000", "set a monthly budget of 3000 for taxis", ("такси", "taxis"), 3000),
        ("хочу тратить на кофе максимум 800 в месяц", "I want to spend at most 800 a month on coffee", ("кофе", "coffee"), 800),
        ("выдели для категории одежда 2400 в месяц", "budget 2400 per month for clothing", ("одежда", "clothing"), 2400),
        ("пусть лимит на кино будет 1500 ежемесячно", "make the movies limit 1500 per month", ("кино", "movies"), 1500),
        ("поменяй бюджет на транспорт на 2100 в месяц", "change the monthly transport budget to 2100", ("транспорт", "transport"), 2100),
        ("для категории книги снизь месячный лимит до 1000", "lower the monthly limit for books to 1000", ("книги", "books"), 1000),
        ("в месяц на подарки заложи 5000", "allow 5000 for gifts every month", ("подарки", "gifts"), 5000),
        ("отмени лимит на такси", "remove the spending cap on taxis"),
        ("на кофе задай недельный бюджет 300", "set a weekly budget of 300 for coffee"),
        ("подними месячный лимит на книги на 500", "increase the monthly budget for books by 500"),
        ("сколько осталось в бюджете на подарки", "how much is left in my gifts budget"),
        ("выдели 1500 на кино в месяц хотя нет забудь", "budget 1500 a month for movies actually forget it"),
        ("не ставь месячный лимит 9000 на продукты", "don't set a monthly cap of 9000 on groceries"),
    ),
    "wifi_auto_join": (
        ("включи автоподключение к сети Мята", "enable auto join for the Mint network", ("мята", "mint"), True),
        ("отключи автоматическое подключение к вайфаю Луна", "turn off automatic connection to Moon wifi", ("луна", "moon"), False),
        ("подключайся к сети Кофе сам когда она доступна", "join the Coffee network automatically whenever it's available", ("кофе", "coffee"), True),
        ("перестань сам подключаться к вайфаю Берег", "stop connecting to Shore wifi automatically", ("берег", "shore"), False),
        ("пусть телефон автоматически выбирает сеть Дача", "have my phone automatically join Cottage wifi", ("дача", "cottage"), True),
        ("для сети Сосна убери автоподключение", "disable auto join on Pine wifi", ("сосна", "pine"), False),
        ("разреши телефону подключаться к сети Студия без моего участия", "let my phone join Studio wifi on its own", ("студия", "studio"), True),
        ("к сети Мост подключаться только вручную", "make joining the Bridge network manual only", ("мост", "bridge"), False),
        ("подключись к сети Луна прямо сейчас", "connect to Moon wifi right now"),
        ("забудь сохранённую сеть Мята", "forget the saved Mint network"),
        ("проверь работает ли автоподключение к сети Мост", "check if auto join is enabled for Bridge"),
        ("выключи вайфай на телефоне", "turn off wifi on the phone"),
        ("включи автоподключение к сети Дача нет я передумал", "enable auto join for Cottage no I changed my mind"),
        ("не отключай автоподключение к сети Берег", "don't disable auto join for Shore wifi"),
    ),
    "wifi_low_data_mode": (
        ("экономь трафик в сети Луна", "save data when using Moon wifi", ("луна", "moon"), True),
        ("отключи экономию данных для вайфая Мята", "disable low data mode for Mint wifi", ("мята", "mint"), False),
        ("для сети Студия включи режим экономии трафика", "turn on data saver for the Studio network", ("студия", "studio"), True),
        ("перестань экономить трафик в сети Дача", "stop saving data on Cottage wifi", ("дача", "cottage"), False),
        ("на телефоне активируй экономию данных для сети Берег", "activate low data mode on my phone for Shore wifi", ("берег", "shore"), True),
        ("убери у сети Мост режим экономии трафика", "switch off data saver on the Bridge network", ("мост", "bridge"), False),
        ("пусть телефон экономит данные через вайфай Сосна", "have the phone use less data on Pine wifi", ("сосна", "pine"), True),
        ("выключи экономию трафика когда телефон в сети Кофе", "turn off low data mode for Coffee wifi on my phone", ("кофе", "coffee"), False),
        ("покажи расход трафика в сети Луна", "show data usage on Moon wifi"),
        ("ограничь трафик сети Берег двумя гигабайтами", "set a two gigabyte data cap for Shore wifi"),
        ("включи экономию мобильных данных", "enable low data mode for cellular data"),
        ("сколько трафика сэкономили в сети Мята", "how much data have we saved on Mint wifi"),
        ("включи экономию данных для сети Кофе нет отбой", "turn on data saver for Coffee wifi no cancel that"),
        ("не выключай экономию трафика в сети Мост", "don't switch off data saver for Bridge wifi"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel15/menus-v1")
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
