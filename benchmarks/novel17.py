"""Paired RU/EN requests held out from experiment 17 development."""
import random

from benchmarks.catalog17 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "brew_espresso": (
        ("свари мне эспрессо", "brew me an espresso"),
        ("один эспрессо пожалуйста", "one espresso please"),
        ("сделай в кофемашине чашку эспрессо", "make a cup of espresso in the coffee machine"),
        ("хочу обычный эспрессо приготовь", "I'd like a regular espresso make one for me"),
        ("налей порцию эспрессо", "pour a shot of espresso"),
        ("запусти приготовление эспрессо", "start brewing an espresso"),
        ("кофемашина сделай мне эспрессо", "coffee machine make me an espresso"),
        ("мне пожалуйста чашечку эспрессо", "I'll have a cup of espresso"),
        ("приготовь двойной эспрессо", "make a double espresso"),
        ("добавь воды в эспрессо", "add water to my espresso"),
        ("выбери крепость эспрессо", "set the espresso strength"),
        ("свари эспрессо завтра утром", "brew an espresso tomorrow morning"),
        ("сделай эспрессо подожди я передумал", "make an espresso wait I changed my mind"),
        ("не вари мне эспрессо", "don't brew me an espresso"),
    ),
    "brew_cappuccino": (
        ("приготовь мне капучино", "make me a cappuccino"),
        ("на кофемашине запусти капучино", "start a cappuccino on the coffee machine"),
        ("можно чашку капучино", "could I have a cup of cappuccino"),
        ("налей один капучино пожалуйста", "pour one cappuccino please"),
        ("я бы выпил капучино сделай", "I could use a cappuccino make me one"),
        ("давай мне обычный капучино", "I'll take a regular cappuccino"),
        ("свари чашечку капучино", "brew a cup of cappuccino"),
        ("пусть кофемашина сделает порцию капучино", "have the machine prepare a cappuccino"),
        ("сделай два капучино", "make two cappuccinos"),
        ("взбей молоко для капучино", "froth the milk for a cappuccino"),
        ("промой капучинатор", "rinse the milk frother"),
        ("хочу латте вместо капучино", "I'd like a latte instead of a cappuccino"),
        ("налей капучино нет пока не надо", "pour a cappuccino no never mind"),
        ("не готовь капучино", "don't make a cappuccino"),
    ),
    "call_elevator_up": (
        ("вызови лифт наверх", "call the elevator to go up"),
        ("мне подниматься позови лифт", "I'm going up get me a lift"),
        ("нажми стрелку вверх у лифта", "press the up arrow outside the elevator"),
        ("пришли сюда лифт для подъёма", "send an elevator here for a ride upstairs"),
        ("хочу уехать выше вызови кабину", "call a lift for me I'm heading upstairs"),
        ("нам на верхние этажи вызывай лифт", "we're going to a higher floor call the elevator"),
        ("позови лифт на наш этаж едем вверх", "get a lift to this floor we're going up"),
        ("закажи лифт в направлении вверх", "request an up elevator"),
        ("подними лифт на пятый этаж", "send the elevator up to floor five"),
        ("придержи двери лифта", "hold the elevator doors"),
        ("где ближайший лифт", "where is the nearest elevator"),
        ("вызови грузовой лифт для подъёма мебели", "call the freight elevator to move furniture upstairs"),
        ("вызови лифт наверх нет я по лестнице", "call the up elevator no I'll take the stairs"),
        ("не нажимай вызов лифта вверх", "don't press the elevator up button"),
    ),
    "call_elevator_down": (
        ("вызови лифт вниз", "call the elevator to go down"),
        ("я спускаюсь позови лифт", "I'm heading down get me an elevator"),
        ("нажми кнопку вниз у лифта", "press the down button outside the lift"),
        ("пришли лифт сюда мне на нижний этаж", "send a lift here I'm going to a lower floor"),
        ("хотим спуститься вызови кабину", "we want to go downstairs call the elevator"),
        ("для спуска нужен лифт позови его", "I need a lift going down call one"),
        ("на наш этаж вызови лифт едем вниз", "get an elevator to our floor we're going down"),
        ("у лифта выбери стрелочку вниз", "hit the down arrow by the elevator"),
        ("опусти лифт в подвал", "send the elevator down to the basement"),
        ("закрой двери лифта", "close the lift doors"),
        ("сколько ещё ждать лифт вниз", "how long until the down elevator arrives"),
        ("вызови лифт вниз через пять минут", "call a down elevator in five minutes"),
        ("позови лифт вниз хотя нет отбой", "call a lift to go down actually cancel that"),
        ("не вызывай лифт для спуска", "don't call the elevator to go down"),
    ),
    "todays_horoscope": (
        ("гороскоп на сегодня для Овна", "today's horoscope for Aries", ("овна", "aries")),
        ("что сегодня звёзды обещают Львам", "what do the stars have for Leo today", ("львам", "leo")),
        ("прочитай сегодняшний гороскоп для Рыб", "read the Pisces horoscope for today", ("рыб", "pisces")),
        ("я Телец что там по гороскопу сегодня", "I'm a Taurus what's my horoscope today", ("телец", "taurus")),
        ("какой сегодня астрологический прогноз у Весов", "what's today's astrological forecast for Libra", ("весов", "libra")),
        ("расскажи что ждёт Деву сегодня по звёздам", "tell me what the stars predict for Virgo today", ("деву", "virgo")),
        ("хочу услышать гороскоп на этот день для Рака", "I'd like to hear today's Cancer horoscope", ("рака", "cancer")),
        ("Близнецы дай прогноз звёзд на сегодня", "Gemini give me the star forecast for today", ("близнецы", "gemini")),
        ("дай вчерашний гороскоп для Рыб", "give me yesterday's Pisces horoscope"),
        ("прочитай гороскоп на неделю для Овна", "read the weekly horoscope for Aries"),
        ("проверь совместимость Весов и Рака", "check compatibility between Libra and Cancer"),
        ("какие даты у знака Телец", "what dates fall under Taurus"),
        ("гороскоп Льва на сегодня нет передумала", "today's horoscope for Leo no I changed my mind"),
        ("не читай гороскоп Девы на сегодня", "don't read today's Virgo horoscope"),
    ),
    "tomorrows_horoscope": (
        ("прочитай гороскоп на завтра для Рака", "read tomorrow's Cancer horoscope", ("рака", "cancer")),
        ("что завтра по звёздам у Рыб", "what do the stars say for Pisces tomorrow", ("рыб", "pisces")),
        ("я Телец расскажи мой завтрашний гороскоп", "I'm a Taurus tell me my horoscope for tomorrow", ("телец", "taurus")),
        ("каким будет завтрашний день для Львов по гороскопу", "what does tomorrow look like for Leo according to the horoscope", ("львов", "leo")),
        ("покажи астрологический прогноз на завтра для Овна", "show tomorrow's astrological forecast for Aries", ("овна", "aries")),
        ("мне бы завтрашний гороскоп для Весов", "I'd like tomorrow's horoscope for Libra", ("весов", "libra")),
        ("Близнецы что обещают звёзды завтра", "Gemini what's in the stars for tomorrow", ("близнецы", "gemini")),
        ("узнай что ждёт Деву завтра по гороскопу", "find out what's in the horoscope for Virgo tomorrow", ("деву", "virgo")),
        ("дай гороскоп на послезавтра для Рака", "give me the Cancer horoscope for the day after tomorrow"),
        ("присылай каждый вечер гороскоп Овна на завтра", "send me tomorrow's Aries horoscope every evening"),
        ("расскажи про характер Львов", "tell me about Leo personality traits"),
        ("покажи гороскоп на следующий месяц для Весов", "show me next month's horoscope for Libra"),
        ("расскажи завтрашний гороскоп для Рыб стой забудь", "read tomorrow's horoscope for Pisces wait forget it"),
        ("не показывай гороскоп на завтра для Тельца", "don't show tomorrow's horoscope for Taurus"),
    ),
    "subscribe_to_podcast": (
        ("подпиши меня на подкаст Радар", "subscribe me to the Radar podcast", ("радар", "radar")),
        ("добавь подкаст Волна в подписки", "add the Wave podcast to my subscriptions", ("волна", "wave")),
        ("хочу следить за подкастом Вектор", "I want to follow the Vector podcast", ("вектор", "vector")),
        ("оформи подписку на подкаст Компас", "sign me up for the Compass podcast", ("компас", "compass")),
        ("подпишись на новые выпуски подкаста Горизонт", "follow new episodes of the Horizon podcast", ("горизонт", "horizon")),
        ("в подкастах выбери Эхо и нажми подписаться", "in podcasts select Echo and hit follow", ("эхо", "echo")),
        ("включи подписку на подкаст Пульс", "turn on my subscription to the Pulse podcast", ("пульс", "pulse")),
        ("пусть подкаст Кадр будет у меня в подписках", "put the Frame podcast on my following list", ("кадр", "frame")),
        ("включи свежий выпуск подкаста Вектор", "play the latest Vector podcast episode"),
        ("скачай весь подкаст Компас", "download the entire Compass podcast"),
        ("покажи мои подписки на подкасты", "list my podcast subscriptions"),
        ("кто ведёт подкаст Волна", "who hosts the Wave podcast"),
        ("подпиши на подкаст Эхо нет передумал", "follow the Echo podcast wait never mind"),
        ("не подписывайся на подкаст Радар", "don't subscribe to the Radar podcast"),
    ),
    "unsubscribe_from_podcast": (
        ("отпиши меня от подкаста Волна", "unsubscribe me from the Wave podcast", ("волна", "wave")),
        ("удали подкаст Эхо из подписок", "remove the Echo podcast from my subscriptions", ("эхо", "echo")),
        ("перестань следить за подкастом Радар", "stop following the Radar podcast", ("радар", "radar")),
        ("отмени мою подписку на подкаст Кадр", "cancel my subscription to the Frame podcast", ("кадр", "frame")),
        ("подкаст Горизонт больше не нужен отпишись", "I no longer want the Horizon podcast unfollow it", ("горизонт", "horizon")),
        ("выбери подкаст Вектор и нажми отписаться", "in podcasts hit unfollow for Vector", ("вектор", "vector")),
        ("убери из моих подписок подкаст Пульс", "take the Pulse podcast off my following list", ("пульс", "pulse")),
        ("отключи подписку на подкаст Компас", "end my subscription to the Compass podcast", ("компас", "compass")),
        ("выключи уведомления подкаста Эхо", "disable alerts for the Echo podcast"),
        ("удали скачанные выпуски подкаста Кадр", "delete downloaded episodes of the Frame podcast"),
        ("останови воспроизведение подкаста Радар", "stop playing the Radar podcast"),
        ("отпиши меня от всех подкастов", "unsubscribe me from all podcasts"),
        ("отмени подписку на подкаст Компас нет оставь", "unsubscribe from Compass actually keep following it"),
        ("не отписывай меня от подкаста Волна", "don't unfollow the Wave podcast"),
    ),
    "roll_dice": (
        ("брось два кубика", "roll two dice", 2),
        ("кинь за меня 3 игральные кости", "throw 3 dice for me", 3),
        ("подкинь один кубик", "roll one die", 1),
        ("хочу бросить четыре кости сразу", "I want to roll four dice together", 4),
        ("давай бросок на 5 кубиков", "let's roll 5 dice", 5),
        ("брось 6 кубиков и скажи какие числа выпали", "roll 6 dice and tell me what comes up", 6),
        ("брось сразу три кубика", "make a roll with three dice", 3),
        ("нам для игры кинь 2 кубика", "throw 2 dice for our game", 2),
        ("брось одну двадцатигранную кость", "roll one twenty sided die"),
        ("покажи предыдущий бросок кубиков", "show the previous dice roll"),
        ("каков шанс выбросить две шестёрки", "what are the odds of rolling two sixes"),
        ("выбери число от одного до десяти", "pick a number from one to ten"),
        ("брось два кубика нет я сам", "roll two dice no I'll do it"),
        ("не кидай три кубика", "don't roll three dice"),
    ),
    "flip_coins": (
        ("подбрось три монетки", "flip three coins", 3),
        ("кинь за меня 2 монеты", "toss 2 coins for me", 2),
        ("одну монетку подкинь орёл или решка", "flip one coin heads or tails", 1),
        ("давай бросим пять монет сразу", "let's toss five coins at once", 5),
        ("покажи что выпадет на 4 монетах", "show me how 4 coins land", 4),
        ("сделай бросок на шесть монет", "give me a toss of six coins", 6),
        ("для игры подкинь две монетки", "flip two coins for our game", 2),
        ("хочу сыграть в орлянку брось 3 монеты", "let's play heads or tails toss 3 coins", 3),
        ("какая вероятность что выпадет орёл", "what's the probability of getting heads"),
        ("напомни результат прошлого броска монеты", "recall my last coin toss"),
        ("подбрасывай монету пока не выпадет решка", "keep flipping a coin until it lands tails"),
        ("покажи картинку с двумя монетами", "show a picture of two coins"),
        ("подкинь две монеты нет забудь", "toss two coins actually forget it"),
        ("не бросай четыре монетки", "don't flip four coins"),
    ),
    "set_metronome_tempo": (
        ("поставь метроном на 120 ударов в минуту", "set the metronome to 120 beats per minute", 120),
        ("на метрономе выбери темп восемьдесят", "pick eighty for the metronome tempo", 80),
        ("пусть метроном отсчитывает 95 ударов в минуту", "have the metronome tick at 95 beats a minute", 95),
        ("замедли метроном до 60", "slow the metronome to 60", 60),
        ("для метронома нужен темп 100", "I want a metronome tempo of 100", 100),
        ("увеличь скорость метронома до 140 ударов", "speed the metronome up to 140 bpm", 140),
        ("настрой метроном на девяносто ударов в минуту", "give me ninety beats a minute on the metronome", 90),
        ("темп метронома поменяй на 72", "change the tempo on my metronome to 72", 72),
        ("ускорь метроном на 10 ударов в минуту", "increase the metronome tempo by 10 bpm"),
        ("останови метроном", "stop the metronome"),
        ("скажи текущий темп метронома", "tell me the current metronome tempo"),
        ("поменяй звук метронома на щелчок", "change the metronome sound to a click"),
        ("выбери темп метронома 100 нет оставь как есть", "set metronome tempo to 100 no leave it alone"),
        ("не разгоняй метроном до 140", "don't speed the metronome up to 140"),
    ),
    "set_metronome_beats": (
        ("поставь на метрономе три доли в такте", "set the metronome to three beats per bar", 3),
        ("пусть метроном считает по 4 удара в такте", "have the metronome count 4 beats per measure", 4),
        ("выбери две доли на такт у метронома", "choose two beats in each bar on the metronome", 2),
        ("хочу по шесть долей в такте на метрономе", "I want six beats to the bar on my metronome", 6),
        ("в метрономе задай 5 ударов на такт", "give me 5 clicks per bar on the metronome", 5),
        ("поменяй число долей в такте метронома на семь", "change the beats per measure on the metronome to seven", 7),
        ("для метронома сделай такт из 8 долей", "make each metronome bar 8 beats long", 8),
        ("настрой метроном чтобы в каждом такте было 3 доли", "configure the metronome for 3 beats each measure", 3),
        ("добавь ещё одну долю в такт метронома", "add one more beat to each metronome bar"),
        ("сделай первую долю метронома громче", "make the first metronome beat louder"),
        ("выключи метроном через 8 тактов", "turn the metronome off after 8 bars"),
        ("сколько долей в такте сейчас у метронома", "how many beats per bar is the metronome using"),
        ("поставь четыре доли в такте на метрономе нет отбой", "set four beats per bar on the metronome wait cancel that"),
        ("не меняй метроном на пять долей в такте", "don't change the metronome to five beats per bar"),
    ),
    "find_rental_bikes": (
        ("поищи прокатные велосипеды в радиусе 300 метров от вокзала", "find rental bikes within 300 meters of the station", ("вокзала", "station"), 300),
        ("есть велосипеды напрокат в пределах 500 метров от музея", "any bikes for hire within 500 meters of the museum", ("музея", "museum"), 500),
        ("покажи свободные велосипеды не дальше 200 метров от театра", "show available shared bikes no farther than 200 meters from the theater", ("театра", "theater"), 200),
        ("найди где взять велосипед в аренду рядом с парком радиус 400 метров", "find a bike to rent around the park within 400 meters", ("парком", "park"), 400),
        ("в 150 метрах от стадиона или ближе есть прокатные велосипеды", "are there rental bikes 150 meters or closer to the stadium", ("стадиона", "stadium"), 150),
        ("у библиотеки поищи велосипеды напрокат в радиусе 250 метров", "look for bikes to rent within 250 meters of the library", ("библиотеки", "library"), 250),
        ("хочу арендовать велосипед в пределах 600 метров от рынка", "I want a rental bike within 600 meters of the market", ("рынка", "market"), 600),
        ("где свободные велосипеды в прокате до 350 метров от пляжа", "where are the available hire bikes within 350 meters of the beach", ("пляжа", "beach"), 350),
        ("забронируй велосипед у вокзала", "reserve a bike by the station"),
        ("покажи велодорожки в радиусе 500 метров от парка", "show bike paths within 500 meters of the park"),
        ("сколько стоит прокат велосипеда у музея", "how much is bike hire near the museum"),
        ("найди веломастерскую в пределах 300 метров от рынка", "find a bike repair shop within 300 meters of the market"),
        ("найди прокатный велосипед до 200 метров от театра нет отбой", "find a rental bike within 200 meters of the theater never mind"),
        ("не ищи велосипеды напрокат в радиусе 400 метров от парка", "don't look for rental bikes within 400 meters of the park"),
    ),
    "find_rental_scooters": (
        ("найди самокаты напрокат в радиусе 200 метров от театра", "find rental scooters within 200 meters of the theater", ("театра", "theater"), 200),
        ("есть свободный самокат в пределах 300 метров от вокзала", "any available shared scooters within 300 meters of the station", ("вокзала", "station"), 300),
        ("вокруг музея покажи прокатные самокаты радиус 500 метров", "show scooters for rent around the museum within 500 meters", ("музея", "museum"), 500),
        ("где взять самокат не дальше 250 метров от библиотеки", "where can I rent a scooter within 250 meters of the library", ("библиотеки", "library"), 250),
        ("мне нужен самокат в аренду до 350 метров от пляжа", "I need a scooter for hire within 350 meters of the beach", ("пляжа", "beach"), 350),
        ("поищи у рынка свободные самокаты напрокат в радиусе 600 метров", "look for available rental scooters within 600 meters of the market", ("рынка", "market"), 600),
        ("от стадиона в пределах 150 метров есть самокаты напрокат", "are there scooters to hire within 150 meters of the stadium", ("стадиона", "stadium"), 150),
        ("покажи где арендовать самокат в 400 метрах от парка или ближе", "show scooter rentals 400 meters or less from the park", ("парка", "park"), 400),
        ("заверши аренду самоката у театра", "end my scooter rental by the theater"),
        ("где парковка самокатов в пределах 200 метров от рынка", "where is scooter parking within 200 meters of the market"),
        ("забронируй самокат на десять минут у парка", "reserve a scooter for ten minutes by the park"),
        ("покажи тарифы проката самокатов на пляже", "show scooter rental rates at the beach"),
        ("ищи прокатные самокаты до 500 метров от музея хотя нет забудь", "look for rental scooters within 500 meters of the museum actually forget it"),
        ("не ищи самокаты напрокат в пределах 300 метров от вокзала", "don't find scooter rentals within 300 meters of the station"),
    ),
    "allow_game_purchases": (
        ("разреши покупки в играх для профиля Саша", "allow in-game purchases for Sasha", ("саша", "sasha"), True),
        ("запрети покупки внутри игр в профиле Лена", "block in-game purchases on Lena's profile", ("лена", "lena"), False),
        ("в детском профиле Марк включи игровые покупки", "enable in-game purchases for Mark's child account", ("марк", "mark"), True),
        ("отключи возможность покупать в играх для профиля Оля", "turn off buying in games for Olga", ("оля", "olga"), False),
        ("пусть Игорь может покупать предметы в играх", "let Igor buy items in games", ("игорь", "igor"), True),
        ("заблокируй платежи внутри игр в профиле Маша", "block payments inside games for Masha", ("маша", "masha"), False),
        ("верни доступ к покупкам в играх для профиля Макс", "restore access to in-game purchases for Max", ("макс", "max"), True),
        ("в родительском контроле запрети игровые покупки для профиля Аня", "disable in-game purchases for Anna in parental controls", ("аня", "anna"), False),
        ("покажи историю покупок в играх для профиля Макс", "show the in-game purchase history for Max"),
        ("установи лимит на покупки в играх для профиля Лена", "set a spending cap on in-game purchases for Lena"),
        ("разреши покупать игры в магазине для профиля Марк", "allow Mark to buy games from the store"),
        ("запрети покупки в играх всем детям", "block in-game purchases for all children"),
        ("запрети покупки в играх для профиля Маша нет оставь как есть", "block in-game purchases for Masha actually leave it alone"),
        ("не разрешай игровые покупки в профиле Саша", "don't enable in-game purchases for Sasha"),
    ),
    "allow_multiplayer": (
        ("разреши игру по сети в профиле Лена", "allow online multiplayer for Lena", ("лена", "lena"), True),
        ("отключи сетевую игру для профиля Саша", "disable multiplayer online for Sasha", ("саша", "sasha"), False),
        ("пусть Макс может играть с другими по сети", "let Max play online with others", ("макс", "max"), True),
        ("запрети многопользовательский режим по сети в профиле Аня", "block online multiplayer mode for Anna", ("аня", "anna"), False),
        ("включи мультиплеер через интернет для профиля Оля", "enable internet multiplayer on Olga's profile", ("оля", "olga"), True),
        ("в родительском контроле заблокируй сетевые игры для профиля Марк", "block online multiplayer for Mark in parental controls", ("марк", "mark"), False),
        ("верни доступ к игре по сети в профиле Маша", "restore online multiplayer access for Masha", ("маша", "masha"), True),
        ("убери возможность играть с людьми онлайн в профиле Игорь", "stop Igor from playing online with other people", ("игорь", "igor"), False),
        ("разреши сетевую игру только с друзьями для профиля Оля", "let Olga play online only with friends"),
        ("включи голосовой чат в играх для профиля Лена", "enable voice chat in games for Lena"),
        ("проверь разрешён ли мультиплеер в профиле Игорь", "check if multiplayer is allowed for Igor"),
        ("ограничь сетевую игру для профиля Макс одним часом", "limit online multiplayer for Max to one hour"),
        ("разреши сетевую игру в профиле Аня нет отбой", "allow online multiplayer for Anna no cancel that"),
        ("не выключай мультиплеер в профиле Маша", "don't disable multiplayer for Masha"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel17/menus-v1")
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
