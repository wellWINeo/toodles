"""Paired RU/EN requests held out from experiment 26 development."""
import random

from benchmarks.catalog26 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "lock_vehicle_doors": (
        ("запри все двери машины", "lock all the doors on the car"),
        ("закрой автомобиль на замок", "lock the vehicle up"),
        ("заблокируй двери в машине", "lock the doors in my car"),
        ("включи центральный замок автомобиля", "engage the car's central locking"),
        ("я вышел запри машину пожалуйста", "I'm out of the car lock it please"),
        ("закрой замки на всех дверях авто", "lock every door on the vehicle"),
        ("хочу чтобы все двери автомобиля были заперты", "I want all car doors locked"),
        ("машина заблокируй все дверные замки", "car lock all the door locks"),
        ("запри только багажник машины", "lock just the trunk of the car"),
        ("все ли двери автомобиля заперты", "are all the car doors locked"),
        ("включи блокировку задних дверей от детей", "turn on the child locks on the rear doors"),
        ("запирай машину автоматически когда я ухожу", "lock the car automatically when I walk away"),
        ("закрой машину на замок стой я ещё тут", "lock the car wait I'm still here"),
        ("не запирай двери автомобиля", "don't lock the car doors"),
    ),
    "unlock_vehicle_doors": (
        ("отопри все двери автомобиля", "unlock all the vehicle doors"),
        ("разблокируй машину", "unlock my car"),
        ("открой замки на дверях авто", "release the locks on the car doors"),
        ("сними блокировку дверей в машине", "unlock the doors on my car"),
        ("выключи центральный замок", "disengage the central locking"),
        ("отопри машину чтобы все могли сесть", "unlock the car so everyone can get in"),
        ("дай доступ в салон разблокируй все двери", "let us into the car unlock all the doors"),
        ("сними машину с замка пожалуйста", "please unlock the vehicle for me"),
        ("разблокируй только водительскую дверь", "unlock only the driver's door"),
        ("открой багажник автомобиля", "open the trunk of the car"),
        ("отключи сигнализацию машины", "disable the car alarm"),
        ("проверь открыты ли замки на дверях машины", "check whether the car doors are unlocked"),
        ("разблокируй автомобиль а нет отбой", "unlock the vehicle actually cancel that"),
        ("не отпирай машину", "don't unlock the car"),
    ),
    "read_web_page": (
        ("прочитай мне вслух эту веб страницу", "read this web page out loud to me"),
        ("озвучь статью в браузере", "read the article in the browser aloud"),
        ("включи чтение вслух для открытой страницы", "start reading the open page aloud"),
        ("хочу послушать текст с этой страницы", "I'd like to listen to the text on this page"),
        ("прочти что написано в текущей вкладке", "read out what's written in the current tab"),
        ("зачитай мне всю страницу сайта", "read me the whole page on this site"),
        ("запусти голосовое чтение статьи на экране", "start narrating the article on screen"),
        ("пусть браузер проговорит содержимое страницы", "have the browser speak the contents of the page"),
        ("прочитай только заголовок статьи", "read just the headline of the article"),
        ("перескажи вкратце эту веб страницу", "summarize this web page for me"),
        ("останови чтение страницы вслух", "stop reading the page aloud"),
        ("переведи текст страницы на итальянский", "translate the page text into Italian"),
        ("начни читать эту страницу постой уже не надо", "start reading this page wait never mind"),
        ("не озвучивай статью в браузере", "don't read the browser article out loud"),
    ),
    "web_page_pdf": (
        ("сохрани эту страницу в PDF", "save this page as a PDF"),
        ("сделай из статьи в браузере файл пдф", "turn the browser article into a PDF file"),
        ("скачай открытую веб страницу как PDF", "download the open web page as a PDF"),
        ("экспортируй в пдф содержимое текущей вкладки", "export the contents of this tab to PDF"),
        ("хочу копию этой страницы в формате PDF", "I'd like a copy of this page in PDF format"),
        ("запиши сайт который я сейчас вижу в файл пдф", "save the page I'm looking at to a PDF file"),
        ("выгрузи статью целиком в PDF", "export the whole article as a PDF"),
        ("создай пдф из текущей страницы браузера", "create a PDF from the current browser page"),
        ("сохрани эту страницу как HTML", "save this web page as HTML"),
        ("распечатай страницу на принтере", "print the page on the printer"),
        ("сохрани только выделенную часть статьи в PDF", "save just the selected part of the article as a PDF"),
        ("отправь PDF этой страницы по почте", "email a PDF of this page"),
        ("сохрани статью как PDF нет передумала", "save the article as a PDF no I changed my mind"),
        ("не преобразуй страницу в пдф", "don't convert this page to PDF"),
    ),
    "latest_music_release": (
        ("что последним выпустила Адель", "what was the last thing Adele released", ("адель", "adele")),
        ("найди самый новый релиз группы Сплин", "find the latest release by Coldplay", ("сплин", "coldplay")),
        ("какая последняя новинка у Земфиры", "what's the newest release from Madonna", ("земфиры", "madonna")),
        ("покажи что недавно вышло у Стинга самое свежее", "show the most recent thing Sting put out", ("стинга", "sting")),
        ("у группы Кино какой релиз был последним", "which release was Queen's last", ("кино", "queen")),
        ("посмотри последнюю музыкальную работу Бьорк", "look up the latest music release from Bjork", ("бьорк", "bjork")),
        ("хочу узнать что у Шакиры вышло последним", "I want to know what Shakira released most recently", ("шакиры", "shakira")),
        ("скажи как называется свежий релиз группы Мураками", "tell me the name of the latest release by Muse", ("мураками", "muse")),
        ("когда у Адель будет следующий релиз", "when will Adele's next release come out"),
        ("покажи самый первый релиз Стинга", "show me Sting's very first release"),
        ("подпишись на новые релизы Земфиры", "subscribe to new releases by Madonna"),
        ("какие альбомы выпустила Бьорк", "which albums has Bjork released"),
        ("найди последний релиз Шакиры нет забудь", "find Shakira's latest release actually forget it"),
        ("не ищи последний релиз группы Сплин", "don't look for Coldplay's latest release"),
    ),
    "popular_music_tracks": (
        ("покажи самые популярные песни Шакиры", "show Shakira's most popular songs", ("шакиры", "shakira")),
        ("какие хиты есть у Адель", "what are Adele's biggest hits", ("адель", "adele")),
        ("дай список самых слушаемых треков группы Кино", "give me a list of the most played tracks by Queen", ("кино", "queen")),
        ("хочу узнать топ песен Стинга", "I'd like to see Sting's top songs", ("стинга", "sting")),
        ("что чаще всего слушают у Бьорк", "what do people listen to the most by Bjork", ("бьорк", "bjork")),
        ("назови самые известные композиции группы Мураками", "name the best known tracks by Muse", ("мураками", "muse")),
        ("выведи популярные песни Земфиры", "pull up Madonna's popular songs", ("земфиры", "madonna")),
        ("у группы Сплин какие песни в лидерах по прослушиваниям", "which Coldplay songs get the most streams", ("сплин", "coldplay")),
        ("включи песни Шакиры вперемешку", "play Shakira songs on shuffle"),
        ("покажи любимые треки Адель из моей коллекции", "show my favorite Adele tracks from my collection"),
        ("сколько прослушиваний у самой популярной песни Стинга", "how many streams does Sting's biggest song have"),
        ("кто поёт в группе Кино", "who sings in Queen"),
        ("назови популярные песни Бьорк нет пока не надо", "list Bjork's top songs no not now"),
        ("не показывай хиты Земфиры", "don't show Madonna's hits"),
    ),
    "country_capital": (
        ("какая столица у Канады", "what's the capital of Canada", ("канады", "canada")),
        ("назови столицу Японии", "name Japan's capital city", ("японии", "japan")),
        ("какой город является столицей Бразилии", "which city is the capital of Brazil", ("бразилии", "brazil")),
        ("Исландия как называется её столица", "Iceland what's the name of its capital", ("исландия", "iceland")),
        ("хочу узнать столицу Польши", "I'd like to know the capital of Poland", ("польши", "poland")),
        ("напомни где столица Австралии", "remind me which city is Australia's capital", ("австралии", "australia")),
        ("скажи мне столицу Таиланда", "tell me the capital of Thailand", ("таиланда", "thailand")),
        ("у Кении какой город столичный", "which city is Kenya's capital", ("кении", "kenya")),
        ("покажи столицу Канады на карте", "show Canada's capital on a map"),
        ("какой самый большой город Австралии", "what is the biggest city in Australia"),
        ("сколько людей живёт в столице Японии", "how many people live in Japan's capital"),
        ("какая столица раньше была у Бразилии", "what was the former capital of Brazil"),
        ("назови столицу Исландии хотя нет сам вспомню", "name the capital of Iceland never mind I'll remember"),
        ("не подсказывай мне столицу Польши", "don't tell me the capital of Poland"),
    ),
    "country_currency": (
        ("какая валюта в Японии", "what currency is used in Japan", ("японии", "japan")),
        ("чем расплачиваются в Кении", "what money do they use in Kenya", ("кении", "kenya")),
        ("скажи денежную единицу Канады", "tell me Canada's monetary unit", ("канады", "canada")),
        ("как называются деньги в Польше", "what's the money in Poland called", ("польше", "poland")),
        ("узнай какая национальная валюта у Бразилии", "find out the national currency of Brazil", ("бразилии", "brazil")),
        ("в Таиланде какая валюта в ходу", "which currency do people spend in Thailand", ("таиланде", "thailand")),
        ("Исландия в каких деньгах там цены", "Iceland which currency are prices in there", ("исландия", "iceland")),
        ("напомни название валюты Австралии", "remind me of the name of Australia's currency", ("австралии", "australia")),
        ("какой сегодня курс валюты Японии к доллару", "what's the exchange rate of Japan's currency to the dollar today"),
        ("где поменять деньги в Кении", "where can I exchange money in Kenya"),
        ("какие монеты есть в Канаде", "what coins are available in Canada"),
        ("сколько наличных можно ввозить в Польшу", "how much cash can I bring into Poland"),
        ("скажи валюту Таиланда нет я вспомнил не надо", "tell me the currency of Thailand no I remember never mind"),
        ("не ищи валюту Исландии", "don't look up Iceland's currency"),
    ),
    "projector_brightness": (
        ("поставь яркость проектора на 60 процентов", "set projector brightness to 60 percent", 60),
        ("сделай картинку на проекторе ярче до 75 процентов", "brighten the projected picture to 75 percent", 75),
        ("убавь яркость проекции до 40 процентов", "dim the projection to 40 percent", 40),
        ("на проекторе хочу яркость 85 процентов", "I'd like the projector at 85 percent brightness", 85),
        ("выставь у проектора уровень яркости 55 процентов", "put the projector brightness level at 55 percent", 55),
        ("пусть проектор светит на 70 процентов", "have the projector shine at 70 percent brightness", 70),
        ("измени яркость изображения с проектора на 45 процентов", "change the brightness of the projected image to 45 percent", 45),
        ("прибавь свет проектора до 80 процентов", "turn the projector light up to 80 percent", 80),
        ("добавь проектору 10 процентов яркости", "increase the projector brightness by 10 percent"),
        ("включи автоматическую яркость проектора", "enable automatic projector brightness"),
        ("на сколько процентов выставлена яркость проектора", "what percentage is the projector brightness set to"),
        ("убавь яркость экрана ноутбука до 40 процентов", "dim the laptop screen to 40 percent"),
        ("выставь яркость проектора 70 процентов нет оставь как было", "set projector brightness to 70 percent no leave it as it was"),
        ("не меняй яркость проектора на 60 процентов", "don't change the projector brightness to 60 percent"),
    ),
    "projector_saturation": (
        ("на проекторе выставь насыщенность 75 процентов", "set saturation on the projector to 75 percent", 75),
        ("подними насыщенность цветов проекции до 80 процентов", "raise the color saturation of the projection to 80 percent", 80),
        ("сделай цвета на проекторе менее насыщенными до 45 процентов", "reduce the projector's color intensity to 45 percent", 45),
        ("хочу насыщенность картинки с проектора 60 процентов", "I'd like the projected picture at 60 percent saturation", 60),
        ("поставь на проекторе интенсивность цвета 55 процентов", "put the projector's color intensity at 55 percent", 55),
        ("для проектора настрой насыщенность изображения на 70 процентов", "adjust image saturation on the projector to 70 percent", 70),
        ("проектор прибавь сочность цветов до 85 процентов", "projector turn color saturation up to 85 percent", 85),
        ("снизь цветовую насыщенность проектора до 40 процентов", "bring the projector's color saturation down to 40 percent", 40),
        ("какая сейчас насыщенность на проекторе", "what's the current projector saturation"),
        ("снизь насыщенность проекции на 15 процентов", "lower the saturation of the projection by 15 percent"),
        ("измени цветовую температуру проектора", "change the projector color temperature"),
        ("сбрось настройки цвета проектора", "reset the projector color settings"),
        ("настрой насыщенность проектора на 75 процентов нет отбой", "set projector saturation to 75 percent no cancel it"),
        ("не ставь насыщенность цветов проектора на 55 процентов", "don't put the projector saturation at 55 percent"),
    ),
    "calendar_meeting_duration": (
        ("сделай встречу в календаре на 45 минут", "make this calendar meeting 45 minutes long", 45),
        ("задай продолжительность встречи 30 минут", "set the meeting duration to 30 minutes", 30),
        ("пусть эта встреча длится 60 минут", "have this meeting last 60 minutes", 60),
        ("сократи встречу до 20 минут", "shorten the meeting to 20 minutes", 20),
        ("выдели на выбранную встречу 90 минут", "allow 90 minutes for the selected meeting", 90),
        ("в календаре поставь длительность 15 минут для этой встречи", "in the calendar set this meeting's length to 15 minutes", 15),
        ("хочу чтобы на совещание было отведено 40 минут", "I want 40 minutes set aside for the meeting", 40),
        ("поменяй длительность этой встречи на 10 минут", "change the length of this meeting to 10 minutes", 10),
        ("продли встречу ещё на 15 минут", "extend this meeting by 15 more minutes"),
        ("сдвинь начало встречи на 30 минут вперёд", "move the start of the meeting forward by 30 minutes"),
        ("сколько времени отведено на эту встречу", "how much time is set aside for this meeting"),
        ("назначь новую встречу на 45 минут", "schedule a new 45 minute meeting"),
        ("поставь длительность встречи 60 минут стоп пока не нужно", "set the meeting duration to 60 minutes stop not yet"),
        ("не сокращай встречу до 20 минут", "don't shorten the meeting to 20 minutes"),
    ),
    "calendar_meeting_notice": (
        ("напомни об этой встрече за 15 минут", "remind me 15 minutes before this meeting", 15),
        ("поставь напоминание за 30 минут до встречи", "set a reminder for 30 minutes before the meeting", 30),
        ("предупреди о выбранной встрече за 10 минут", "give me 10 minutes of notice for the selected meeting", 10),
        ("за 45 минут до начала совещания пришли уведомление", "send a notification 45 minutes before the meeting starts", 45),
        ("хочу напоминание в календаре за 60 минут до встречи", "I want a calendar alert 60 minutes before the meeting", 60),
        ("настрой для этой встречи оповещение за 20 минут", "configure a 20 minute advance alert for this meeting", 20),
        ("напомни заранее о начале встречи за 90 минут", "let me know 90 minutes ahead of the start of the meeting", 90),
        ("в календаре предупреди меня за 40 минут до этого события", "on my calendar warn me 40 minutes before this event", 40),
        ("убери напоминание об этой встрече", "remove the reminder for this meeting"),
        ("проверь за сколько минут включено напоминание", "check how many minutes ahead the reminder is set for"),
        ("напомни мне через 15 минут назначить встречу", "remind me in 15 minutes to schedule a meeting"),
        ("предупреди участников о встрече за 30 минут", "notify all participants 30 minutes before the meeting"),
        ("напомни за 20 минут до встречи хотя нет забудь", "remind me 20 minutes before the meeting actually forget it"),
        ("не ставь напоминание за 10 минут до встречи", "don't set a reminder 10 minutes before the meeting"),
    ),
    "forecast_high": (
        ("какая максимальная температура будет в Казани через 3 дня", "what's the high temperature in Leeds in 3 days", ("казани", "leeds"), 3),
        ("узнай дневной максимум в Сочи через 5 дней", "check the daily high in Miami in 5 days", ("сочи", "miami"), 5),
        ("через 2 дня до скольких градусов прогреется воздух в Омске", "in 2 days how warm will it get in York", ("омске", "york"), 2),
        ("назови самую высокую температуру в Париже через 4 дня", "tell me the highest temperature in Paris in 4 days", ("париже", "paris"), 4),
        ("как сильно прогреется воздух в Риме через 7 дней", "how hot will it get in Rome 7 days from now", ("риме", "rome"), 7),
        ("покажи прогноз максимума температуры для Москвы через 6 дней", "show the forecast high for London in 6 days", ("москвы", "london"), 6),
        ("какой пик температуры ожидают в Берлине через 8 дней", "what peak temperature is expected in Berlin in 8 days", ("берлине", "berlin"), 8),
        ("для Тулы посмотри максимум градусов через 10 дней", "look up the high for Bath 10 days from today", ("тулы", "bath"), 10),
        ("какая была максимальная температура в Париже 3 дня назад", "what was the high in Paris 3 days ago"),
        ("какой максимум температуры за всю следующую неделю в Риме", "what's the highest temperature all next week in Rome"),
        ("будет ли дождь в Сочи через 2 дня", "will it rain in Miami in 2 days"),
        ("покажи среднюю температуру в Москве за 5 дней", "show the average temperature in London over 5 days"),
        ("узнай максимум температуры в Казани через 4 дня нет передумал", "check the high in Leeds in 4 days no I changed my mind"),
        ("не ищи максимальную температуру в Омске через 3 дня", "don't look up the high in York in 3 days"),
    ),
    "forecast_low": (
        ("скажи минимальную температуру в Риме через 2 дня", "tell me the low temperature in Rome in 2 days", ("риме", "rome"), 2),
        ("через 5 дней до скольких градусов похолодает в Берлине", "in 5 days how cold will it get in Berlin", ("берлине", "berlin"), 5),
        ("узнай температурный минимум для Москвы через 3 дня", "check the forecast low for London in 3 days", ("москвы", "london"), 3),
        ("какая самая низкая температура ожидается в Казани через 8 дней", "what's the lowest temperature expected in Leeds in 8 days", ("казани", "leeds"), 8),
        ("в Сочи через 4 дня сколько будет градусов по минимуму", "what will the low be in Miami 4 days from now", ("сочи", "miami"), 4),
        ("покажи прогноз минимальной температуры в Омске через 7 дней", "show the predicted minimum temperature in York in 7 days", ("омске", "york"), 7),
        ("для Парижа назови нижнюю границу температуры через 10 дней", "give me the minimum temperature for Paris in 10 days", ("парижа", "paris"), 10),
        ("проверь до скольких градусов опустится температура в Туле через 6 дней", "check how cold it will get in Bath 6 days from today", ("туле", "bath"), 6),
        ("когда был рекордный минимум температуры в Берлине", "when was the record low temperature in Berlin"),
        ("какая минимальная температура была 5 дней назад в Омске", "what was the lowest temperature in York 5 days ago"),
        ("предупреди если температура в Москве упадёт ниже 3 градусов", "warn me if the temperature in London drops below 3 degrees"),
        ("какая влажность ожидается в Туле через 2 дня", "what humidity is expected in Bath in 2 days"),
        ("найди минимум температуры в Риме через 7 дней нет отмени", "find the low in Rome in 7 days no cancel that"),
        ("не показывай минимальную температуру в Париже через 4 дня", "don't show the low temperature in Paris in 4 days"),
    ),
    "alarm_vibration": (
        ("включи вибрацию для будильника Утро", "enable vibration for the Morning alarm", ("утро", "morning"), True),
        ("убери вибрацию у будильника Работа", "turn off vibration on the Work alarm", ("работа", "work"), False),
        ("пусть будильник Поезд ещё и вибрирует", "have the Train alarm vibrate too", ("поезд", "train"), True),
        ("отключи вибросигнал на будильнике Зарядка", "disable the vibration alert on the Exercise alarm", ("зарядка", "exercise"), False),
        ("для будильника Школа добавь вибрацию", "add vibration to the School alarm", ("школа", "school"), True),
        ("хочу чтобы будильник Рейс звонил без вибрации", "let the Flight alarm ring without vibrating", ("рейс", "flight"), False),
        ("поставь вибрацию на будильник Обед", "switch on vibration for the Lunch alarm", ("обед", "lunch"), True),
        ("выключи у будильника Смена вибрацию", "switch off vibration for the Shift alarm", ("смена", "shift"), False),
        ("поменяй рисунок вибрации будильника Утро", "change the vibration pattern on the Morning alarm"),
        ("проверь включена ли вибрация у будильника Работа", "check whether the Work alarm vibrates"),
        ("выключи будильник Поезд", "turn off the Train alarm"),
        ("пусть все будильники вибрируют", "make every alarm vibrate"),
        ("включи вибрацию будильника Школа нет оставь как есть", "enable vibration on the School alarm no leave it as it is"),
        ("не отключай вибрацию у будильника Рейс", "don't turn off vibration for the Flight alarm"),
    ),
    "alarm_snooze": (
        ("разреши откладывать сигнал будильника Работа", "enable snooze for the Work alarm", ("работа", "work"), True),
        ("выключи возможность отложить будильник Поезд", "turn off the snooze option on the Train alarm", ("поезд", "train"), False),
        ("показывай кнопку отложить у будильника Смена", "show the snooze button for the Shift alarm", ("смена", "shift"), True),
        ("запрети откладывать звонок будильника Школа", "disable snoozing on the School alarm", ("школа", "school"), False),
        ("хочу чтобы будильник Зарядка можно было отложить", "let me snooze the Exercise alarm", ("зарядка", "exercise"), True),
        ("убери кнопку отложить для будильника Обед", "remove the snooze button from the Lunch alarm", ("обед", "lunch"), False),
        ("для будильника Рейс включи функцию отложенного повтора", "turn on the snooze feature for the Flight alarm", ("рейс", "flight"), True),
        ("отключи режим повтора после откладывания у будильника Утро", "switch off snooze on the Morning alarm", ("утро", "morning"), False),
        ("отложи будильник Работа на 5 минут", "snooze the Work alarm for 5 minutes"),
        ("сколько раз можно откладывать будильник Школа", "how many times can I snooze the School alarm"),
        ("поставь для будильника Обед время повтора 10 минут", "set the Lunch alarm snooze interval to 10 minutes"),
        ("проверь можно ли отложить будильник Рейс", "check if the Flight alarm has snooze enabled"),
        ("запрети откладывать будильник Смена нет передумал", "disable snooze for the Shift alarm no I changed my mind"),
        ("не включай кнопку отложить у будильника Поезд", "don't enable snooze on the Train alarm"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel26/menus-v1")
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
