"""Paired RU/EN requests held out from experiment 16 development."""
import random

from benchmarks.catalog16 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "record_stopwatch_lap": (
        ("отметь круг на секундомере", "mark a lap on the stopwatch"),
        ("засеки время круга секундомер не останавливай", "record this lap time and keep the stopwatch going"),
        ("нажми круг на секундомере", "hit lap on the stopwatch"),
        ("я пробежал ещё круг зафиксируй время", "I've run another lap log the split"),
        ("поставь отсечку на секундомере", "take a split on my stopwatch"),
        ("запиши промежуточное время без остановки секундомера", "save a split time without stopping the stopwatch"),
        ("на секундомере закончи этот круг и начни следующий", "finish this lap and start the next on the stopwatch"),
        ("нужна ещё одна отметка круга на секундомере", "I need another lap marker on the stopwatch"),
        ("скажи время последнего круга", "tell me my last lap time"),
        ("останови секундомер после этого круга", "stop the stopwatch after this lap"),
        ("отмечай круги автоматически каждые 400 метров", "log a lap automatically every 400 meters"),
        ("сравни время двух последних кругов", "compare my last two lap times"),
        ("поставь отсечку на секундомере нет ещё рано", "take a stopwatch split wait it's too early"),
        ("не отмечай этот круг на секундомере", "don't log this lap on the stopwatch"),
    ),
    "reset_stopwatch": (
        ("обнули показания секундомера", "zero out the stopwatch"),
        ("на секундомере нажми сброс", "press reset on the stopwatch"),
        ("верни секундомер на ноль", "put my stopwatch back to zero"),
        ("сотри замеры и обнули секундомер", "erase the splits and reset the stopwatch"),
        ("хочу чтобы секундомер снова показывал нули", "make the stopwatch read zero again"),
        ("сбрось время на секундомере вместе с кругами", "clear the elapsed time and laps on my stopwatch"),
        ("верни секундомер в исходное состояние", "return the stopwatch to its starting state"),
        ("давай сбросим секундомер перед новым забегом", "let's reset the stopwatch before the next race"),
        ("удали только последний круг с секундомера", "delete just the last lap on the stopwatch"),
        ("приостанови отсчёт на секундомере", "pause my stopwatch"),
        ("покажи все круги на секундомере", "show every lap on the stopwatch"),
        ("поделись результатами секундомера с тренером", "share my stopwatch results with my coach"),
        ("сбрось секундомер стой я ещё не записал", "reset the stopwatch wait I haven't written that down"),
        ("не обнуляй секундомер сейчас", "don't reset the stopwatch right now"),
    ),
    "read_clipboard_aloud": (
        ("прочитай вслух текст из буфера обмена", "read the text on my clipboard aloud"),
        ("скажи что я только что скопировал", "tell me what I just copied"),
        ("озвучь содержимое буфера обмена на телефоне", "read out the contents of my phone clipboard"),
        ("прочти мне то что сейчас в буфере обмена", "read me what's currently on the clipboard"),
        ("хочу услышать скопированный текст", "I'd like to hear the text I copied"),
        ("а что у меня в буфере обмена произнеси вслух", "what's in my clipboard say it out loud"),
        ("на телефоне прочитай мне последний скопированный текст", "read back the last text I copied on my phone"),
        ("зачитай то что скопировано в буфер", "speak the text that was copied to the clipboard"),
        ("переведи текст из буфера обмена на французский", "translate my clipboard text into French"),
        ("прочитай только первую строчку из буфера", "read just the first line from my clipboard"),
        ("покажи историю буфера обмена", "show my clipboard history"),
        ("посчитай слова в скопированном тексте", "count the words in the text I copied"),
        ("озвучь буфер обмена нет забудь тут люди", "read my clipboard out loud actually there are people here forget it"),
        ("не читай вслух то что я скопировал", "don't read what I copied out loud"),
    ),
    "clear_clipboard": (
        ("очисти буфер обмена на телефоне", "clear the clipboard on my phone"),
        ("удали то что сейчас скопировано в буфер", "delete what's currently copied to the clipboard"),
        ("сотри содержимое буфера обмена", "wipe the contents of my clipboard"),
        ("мне больше не нужен скопированный текст убери его из буфера", "I no longer need that copied text remove it from the clipboard"),
        ("сделай буфер обмена пустым", "empty my clipboard"),
        ("убери из буфера обмена последнюю копию", "remove the last thing I copied from my clipboard"),
        ("хочу очистить то что в буфере телефона", "I want to clear what's on the phone clipboard"),
        ("пусть в буфере обмена ничего не останется", "leave nothing on the clipboard"),
        ("очищай буфер автоматически через минуту", "clear the clipboard automatically after a minute"),
        ("вставь текст из буфера в сообщение", "paste the clipboard text into my message"),
        ("отключи синхронизацию буфера обмена", "turn off clipboard sync"),
        ("верни удалённое содержимое буфера", "recover the deleted clipboard contents"),
        ("очисти буфер телефона хотя нет оставь как есть", "empty the phone clipboard actually leave it alone"),
        ("не удаляй текст из буфера обмена", "don't remove the text from my clipboard"),
    ),
    "airport_arrivals": (
        ("покажи табло прилёта Шереметьево", "show the arrivals board for Sheremetyevo", ("шереметьево", "sheremetyevo")),
        ("какие рейсы сейчас прилетают в Хитроу", "what flights are coming into Heathrow now", ("хитроу", "heathrow")),
        ("открой список прибывающих рейсов Внуково", "open the list of flights arriving at Vnukovo", ("внуково", "vnukovo")),
        ("хочу посмотреть прилёты в аэропорту Пулково", "I want to see arrivals at Pulkovo airport", ("пулково", "pulkovo")),
        ("выведи рейсы на посадку в Гатвик", "bring up the flights landing at Gatwick", ("гатвик", "gatwick")),
        ("встречаю друзей дай табло прибытия Домодедово", "I'm meeting friends get me the Domodedovo arrivals board", ("домодедово", "domodedovo")),
        ("что у нас на прилёт в аэропорту Орли", "what's on the inbound flight board at Orly", ("орли", "orly")),
        ("найди онлайн табло прилетающих самолётов в аэропорт Нарита", "find the live arrival board for Narita", ("нарита", "narita")),
        ("где зал прилёта в Шереметьево", "where is the arrivals hall at Sheremetyevo"),
        ("как встретить пассажира в Хитроу", "how do I pick up a passenger at Heathrow"),
        ("покажи только отменённые прилёты во Внуково", "show only canceled flights into Vnukovo"),
        ("найди вчерашнее табло прибытия Пулково", "find yesterday's arrivals board for Pulkovo"),
        ("покажи прилёты в Орли нет отбой", "show Orly arrivals no cancel that"),
        ("не открывай табло прилёта Домодедово", "don't open the Domodedovo arrivals board"),
    ),
    "airport_departures": (
        ("покажи табло вылета Внуково", "show me the Vnukovo departure board", ("внуково", "vnukovo")),
        ("что сейчас вылетает из Домодедово", "what's flying out of Domodedovo now", ("домодедово", "domodedovo")),
        ("открой список отправляющихся рейсов аэропорта Орли", "open the list of flights departing Orly", ("орли", "orly")),
        ("дай посмотреть вылеты из Хитроу", "let me see departures from Heathrow", ("хитроу", "heathrow")),
        ("какие самолёты взлетают сейчас в Шереметьево", "which flights are taking off from Sheremetyevo now", ("шереметьево", "sheremetyevo")),
        ("выведи онлайн табло вылетов Пулково", "pull up the live departures board for Pulkovo", ("пулково", "pulkovo")),
        ("провожаю семью покажи рейсы на вылет из аэропорта Гатвик", "I'm seeing family off show me the outbound flights at Gatwick", ("гатвик", "gatwick")),
        ("хочу глянуть что на табло отправления в аэропорту Нарита", "I'd like to check the departure board at Narita airport", ("нарита", "narita")),
        ("покажи вылеты из Пулково на следующую пятницу", "show departures from Pulkovo next Friday"),
        ("где регистрация на рейс в Орли", "where is flight check in at Orly"),
        ("проверь вылетает ли мой рейс из Хитроу вовремя", "check if my flight from Heathrow is leaving on time"),
        ("покажи только задержанные вылеты из Внуково", "show only delayed departures from Vnukovo"),
        ("открой вылеты из Домодедово ой нет уже нашёл", "open Domodedovo departures never mind I found them"),
        ("не показывай табло вылета Шереметьево", "don't show the Sheremetyevo departures board"),
    ),
    "contact_birthday": (
        ("когда у Николь день рождения", "when is Nicole's birthday", ("николь", "nicole")),
        ("найди дату рождения Лео в контактах", "find Leo's date of birth in my contacts", ("лео", "leo")),
        ("напомни какого числа родилась Мари", "remind me what date Marie was born", ("мари", "marie")),
        ("посмотри в записной книжке день рождения Тони", "check my address book for Tony's birthday", ("тони", "tony")),
        ("скажи мне дату рождения Лили", "tell me Lily's date of birth", ("лили", "lily")),
        ("что стоит у Реми в поле день рождения", "what's listed under birthday for Remy", ("реми", "remy")),
        ("глянь в контактах когда родилась Джесси", "look in my contacts and see when Jessie was born", ("джесси", "jessie")),
        ("у Ким день рождения какого числа", "what date is Kim's birthday", ("ким", "kim")),
        ("сколько лет Николь", "how old is Nicole"),
        ("добавь дату рождения Лео в контакты", "add Leo's birthday to my contacts"),
        ("напомни завтра про день рождения Мари", "remind me tomorrow about Marie's birthday"),
        ("у кого из контактов скоро день рождения", "which of my contacts have birthdays coming up"),
        ("скажи когда родилась Лили нет я вспомнил", "tell me when Lily was born no I remember"),
        ("не ищи дату рождения Тони", "don't look up Tony's birthday"),
    ),
    "contact_phone_number": (
        ("какой номер телефона у Мари", "what's Marie's phone number", ("мари", "marie")),
        ("найди в контактах телефон Тони", "find Tony's number in my contacts", ("тони", "tony")),
        ("подскажи по какому номеру звонить Лили", "what number should I call for Lily", ("лили", "lily")),
        ("покажи номер Лео из телефонной книги", "show Leo's number from the phone book", ("лео", "leo")),
        ("мне нужен телефон Николь посмотри в контактах", "I need Nicole's phone number check my contacts", ("николь", "nicole")),
        ("напомни номер телефона Ким", "remind me of Kim's phone number", ("ким", "kim")),
        ("что за номер записан у Джесси", "which number do I have saved for Jessie", ("джесси", "jessie")),
        ("глянь в адресной книге какой номер у Реми", "look up the number for Remy in my address book", ("реми", "remy")),
        ("набери номер Мари", "dial Marie's number"),
        ("удали телефон Тони из контактов", "remove Tony's number from my contacts"),
        ("пришли Лили мой номер телефона", "send Lily my phone number"),
        ("покажи адрес электронной почты Ким", "show me Kim's email address"),
        ("найди номер Николь подожди уже не нужно", "find Nicole's number wait never mind"),
        ("не показывай номер телефона Джесси", "don't show Jessie's phone number"),
    ),
    "set_cruise_speed": (
        ("поставь круиз на 90 километров в час", "set cruise control to 90 kilometers per hour", 90),
        ("на круиз-контроле выбери скорость восемьдесят", "pick eighty as my cruise speed", 80),
        ("пусть круиз держит 75", "have cruise control hold 75", 75),
        ("выставь на круизе 100 километров в час", "set my cruising speed to 100 kilometers an hour", 100),
        ("машина должна держать на круизе шестьдесят", "make the car maintain sixty on cruise control", 60),
        ("снизь скорость круиз-контроля до 85", "lower the cruise setting to 85", 85),
        ("для круиза задай семьдесят километров в час", "use seventy kilometers per hour for cruise control", 70),
        ("давай на круизе поедем 95", "let's cruise at 95", 95),
        ("прибавь на круизе 5 километров в час", "add 5 kilometers per hour to the cruise speed"),
        ("отключи круиз-контроль", "disable cruise control"),
        ("увеличь дистанцию до машины впереди на круизе", "increase the following distance on adaptive cruise"),
        ("какая скорость сейчас стоит на круизе", "what speed is cruise control set to"),
        ("выставь круиз на 85 а нет оставь как есть", "set cruise to 85 on second thought leave it alone"),
        ("не меняй скорость круиза на 95", "don't change the cruise speed to 95"),
    ),
    "set_speed_warning": (
        ("предупреждай если скорость выше 90 километров в час", "warn me if I go over 90 kilometers per hour", 90),
        ("поставь сигнал превышения скорости на восемьдесят", "set the speed warning to eighty", 80),
        ("дай знать если поеду быстрее 75", "alert me if I drive faster than 75", 75),
        ("порог оповещения о превышении скорости сделай 100", "make 100 my speed alert threshold", 100),
        ("хочу звуковое предупреждение при скорости выше 60", "I want a warning if my speed goes above 60", 60),
        ("пусть машина пищит когда превышаю 85", "have the car beep when I exceed 85", 85),
        ("настрой предупреждение о скорости на семьдесят километров в час", "set a speed alert at seventy kilometers per hour", 70),
        ("измени порог сигнала о превышении на 95", "change the overspeed alarm threshold to 95", 95),
        ("выключи звуковое предупреждение о скорости", "turn off the speed warning sound"),
        ("ограничь скорость машины до 90", "limit the car's speed to 90"),
        ("предупреждай о камерах контроля скорости", "warn me about speed cameras"),
        ("какое здесь ограничение скорости", "what's the speed limit here"),
        ("поставь предупреждение на 75 километров в час нет забудь", "set the speed alert to 75 kilometers an hour no forget it"),
        ("не перенастраивай сигнал превышения скорости на 80", "don't reset the speed warning to 80"),
    ),
    "play_series_episode": (
        ("включи серию номер пять", "play episode five", 5),
        ("поставь 8 серию этого сериала", "put on episode 8 of this show", 8),
        ("хочу посмотреть серию три", "I'd like to watch episode three", 3),
        ("запусти воспроизведение эпизода 12", "start playing episode 12", 12),
        ("давай смотреть серию номер семь", "let's watch episode seven", 7),
        ("в этом сезоне включи эпизод 4", "play episode 4 from this season", 4),
        ("покажи мне 10 серию", "show me episode 10", 10),
        ("начни просмотр серии номер два", "start episode two for me", 2),
        ("включи трейлер к 8 серии", "play the trailer for episode 8"),
        ("покажи краткое содержание серии номер пять", "show a recap of episode five"),
        ("пометь 4 серию как просмотренную", "mark episode 4 as watched"),
        ("включи сразу все серии с 7 по 10", "play episodes 7 through 10 in sequence"),
        ("включи серию три а нет потом посмотрим", "play episode three actually we'll watch later"),
        ("не запускай 12 серию", "don't start episode 12"),
    ),
    "download_series_episode": (
        ("скачай серию номер пять", "download episode five", 5),
        ("сохрани 8 серию для просмотра без сети", "save episode 8 to watch offline", 8),
        ("загрузи на телефон эпизод три", "download episode three to my phone", 3),
        ("хочу смотреть серию 12 без интернета скачай её", "I want to watch episode 12 offline download it", 12),
        ("поставь на скачивание серию номер семь", "queue episode seven for download", 7),
        ("из этого сезона сохрани офлайн эпизод 4", "save episode 4 from this season offline", 4),
        ("сделай 10 серию доступной без подключения к сети", "make episode 10 available without an internet connection", 10),
        ("мне в дорогу скачай серию два", "download episode two for my trip", 2),
        ("удали из загрузок пятую серию", "remove episode five from downloads"),
        ("сколько места займёт серия 8 на телефоне", "how much space will episode 8 take on my phone"),
        ("скачай все серии сезона", "download every episode in the season"),
        ("проверь загрузилась ли 12 серия", "check whether episode 12 has downloaded"),
        ("скачай серию номер семь нет места мало забудь", "download episode seven too little storage never mind"),
        ("не загружай эпизод 4 на телефон", "don't download episode 4 to my phone"),
    ),
    "add_cart_units": (
        ("добавь в корзину две пачки кофе", "add two packs of coffee to my cart", ("кофе", "coffee"), 2),
        ("положи ещё 3 йогурта в корзину", "put 3 more yogurts in my shopping cart", ("йогурта", "yogurts"), 3),
        ("докинь в корзину четыре банана", "toss four more bananas into the cart", ("банана", "bananas"), 4),
        ("можно в корзину ещё одну бутылку сока", "can I get one more bottle of juice in my cart", ("сока", "juice"), 1),
        ("в магазине добавь мне в корзину 6 тарелок", "add 6 plates to my cart in the store", ("тарелок", "plates"), 6),
        ("к тому что в корзине добавь пять яблок", "add five apples to what's in my basket", ("яблок", "apples"), 5),
        ("увеличь количество свечей в корзине на 2", "increase the number of candles in my cart by 2", ("свечей", "candles"), 2),
        ("хочу ещё три кружки положи их в корзину", "I want three more mugs put them in the cart", ("кружки", "mugs"), 3),
        ("положи два йогурта в список желаний", "put two yogurts on my wish list"),
        ("сколько стоят четыре банана", "how much are four bananas"),
        ("добавь в корзину яблоки и кофе", "add apples and coffee to my basket"),
        ("закажи еженедельную доставку двух бутылок сока", "set up weekly delivery of two bottles of juice"),
        ("положи в корзину три кружки нет хватит", "put three mugs in the cart no forget it"),
        ("не добавляй в корзину две пачки кофе", "don't add two packs of coffee to the cart"),
    ),
    "remove_cart_units": (
        ("убери из корзины четыре банана", "remove four bananas from the cart", ("банана", "bananas"), 4),
        ("вычти из корзины 2 пачки кофе", "take 2 packs of coffee out of my cart", ("кофе", "coffee"), 2),
        ("давай на три йогурта меньше в корзине", "let's have three fewer yogurts in the basket", ("йогурта", "yogurts"), 3),
        ("одну бутылку сока из корзины выложи", "take one bottle of juice out of the basket", ("сока", "juice"), 1),
        ("уменьши количество свечей в корзине на 2", "reduce the quantity of candles in my cart by 2", ("свечей", "candles"), 2),
        ("мне столько яблок не нужно убери пять из корзины", "that's too many apples remove five from my cart", ("яблок", "apples"), 5),
        ("удали из корзины 6 тарелок", "delete 6 plates from my shopping cart", ("тарелок", "plates"), 6),
        ("можешь убрать три кружки из моей корзины", "could you take three mugs off my cart", ("кружки", "mugs"), 3),
        ("очисти всю корзину магазина", "empty the entire shopping cart"),
        ("сколько йогуртов осталось в корзине", "how many yogurts are left in the cart"),
        ("замени в корзине две кружки на стаканы", "swap two mugs in the cart for glasses"),
        ("убери бананы из избранных товаров", "remove bananas from my favorite products"),
        ("убери из корзины 6 тарелок хотя нет оставь", "remove 6 plates from my cart actually keep them"),
        ("не вынимай из корзины одну бутылку сока", "don't take one bottle of juice out of the cart"),
    ),
    "set_rain_alerts": (
        ("включи уведомления о дожде в Сочи", "enable rain alerts for Sochi", ("сочи", "sochi"), True),
        ("отключи предупреждения о дождях в Батуми", "turn off rain warnings for Batumi", ("батуми", "batumi"), False),
        ("предупреждай меня когда в Баку ожидается дождь", "warn me whenever rain is expected in Baku", ("баку", "baku"), True),
        ("убери у Тбилиси оповещения о дожде", "disable rain notifications for Tbilisi", ("тбилиси", "tbilisi"), False),
        ("если в Осло обещают дождь присылай уведомление", "send an alert if rain is forecast in Oslo", ("осло", "oslo"), True),
        ("перестань сообщать о дождях в Токио", "stop alerting me about rain in Tokyo", ("токио", "tokyo"), False),
        ("хочу заранее знать о дождях в Дели включи оповещения", "I'd like advance notice of rain in Delhi turn on alerts", ("дели", "delhi"), True),
        ("отпиши меня от уведомлений о дожде в Хельсинки", "unsubscribe me from Helsinki rain alerts", ("хельсинки", "helsinki"), False),
        ("будет ли завтра дождь в Баку", "will it rain in Baku tomorrow"),
        ("присылай предупреждения о снеге в Токио", "send me snow alerts for Tokyo"),
        ("сколько дождя выпало в Сочи за неделю", "how much rain fell in Sochi this week"),
        ("покажи карту осадков для Батуми", "show the precipitation map for Batumi"),
        ("включи оповещения о дожде в Осло нет уже не нужно", "enable rain alerts for Oslo actually never mind"),
        ("не отключай уведомления о дожде в Дели", "don't disable rain alerts for Delhi"),
    ),
    "set_wind_alerts": (
        ("предупреждай о сильном ветре в Тбилиси", "warn me about high winds in Tbilisi", ("тбилиси", "tbilisi"), True),
        ("отключи оповещения о сильных порывах ветра в Баку", "disable alerts about strong wind gusts in Baku", ("баку", "baku"), False),
        ("включи для Сочи уведомления о сильном ветре", "turn on high wind notifications for Sochi", ("сочи", "sochi"), True),
        ("убери предупреждения о шквалистом ветре в Дели", "switch off strong wind warnings in Delhi", ("дели", "delhi"), False),
        ("сообщай если в Токио ожидаются сильные порывы ветра", "let me know if strong gusts are expected in Tokyo", ("токио", "tokyo"), True),
        ("перестань уведомлять меня о сильном ветре в Хельсинки", "stop sending high wind alerts for Helsinki", ("хельсинки", "helsinki"), False),
        ("подпиши меня на предупреждения о сильном ветре в Батуми", "sign me up for high wind alerts in Batumi", ("батуми", "batumi"), True),
        ("выключи уведомления когда в Осло прогнозируют сильный ветер", "turn off alerts for high wind forecasts in Oslo", ("осло", "oslo"), False),
        ("какая сейчас скорость ветра в Сочи", "what's the current wind speed in Sochi"),
        ("предупреждай о порывах выше 20 метров в секунду в Дели", "warn me about gusts above 20 meters per second in Delhi"),
        ("включи предупреждения о граде в Тбилиси", "turn on hail alerts for Tbilisi"),
        ("покажи направление ветра в Осло", "show the wind direction in Oslo"),
        ("отключи уведомления о сильном ветре в Баку стоп оставь", "disable high wind alerts for Baku wait leave them on"),
        ("не включай оповещения о сильном ветре в Токио", "don't enable high wind alerts for Tokyo"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel16/menus-v1")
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
