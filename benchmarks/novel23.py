"""Paired RU/EN requests held out from experiment 23 development."""
import random

from benchmarks.catalog23 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "accept_meeting_invite": (
        ("прими это приглашение на встречу", "accept this meeting invitation"),
        ("подтверди что я приду на встречу", "confirm I'll attend the meeting"),
        ("ответь на приглашение да я буду", "reply yes I'll be there to the invite"),
        ("поставь что я участвую в этой встрече", "mark me as attending this meeting"),
        ("скажи организатору что я согласен на встречу", "tell the organizer I accept the meeting"),
        ("нажми принять в открытом приглашении", "press accept on the invitation that's open"),
        ("запиши меня в участники этой встречи", "count me in for this meeting"),
        ("по этой встрече подтверди моё участие", "send a confirmation that I'll join this meeting"),
        ("ответь на приглашение что я возможно приду", "respond maybe to the meeting invite"),
        ("покажи кто уже принял приглашение", "show who's accepted the invitation already"),
        ("предложи организатору другое время встречи", "suggest a different time to the meeting organizer"),
        ("прими все приглашения на завтра", "accept all invitations for tomorrow"),
        ("подтверди что приду на встречу нет погоди", "confirm I'll attend the meeting no hold on"),
        ("не принимай приглашение на встречу", "don't accept the meeting invite"),
    ),
    "decline_meeting_invite": (
        ("отклони приглашение на встречу", "decline the meeting invitation"),
        ("ответь что я на эту встречу не приду", "reply that I won't be at this meeting"),
        ("отправь отказ на открытое приглашение", "send a decline for the invitation on screen"),
        ("сообщи что не смогу участвовать во встрече", "let them know I can't make the meeting"),
        ("для этой встречи отметь меня как отказавшегося", "mark me as not attending this meeting"),
        ("нажми отклонить в приглашении на встречу", "hit decline on the meeting request"),
        ("организатору встречи ответь отказом", "send the meeting organizer a negative response"),
        ("дай ответ на приглашение нет меня не будет", "respond to the invite with no I won't be there"),
        ("просто убери приглашение со страницы без ответа", "just dismiss the invite without replying"),
        ("отмени встречу для всех участников", "cancel the meeting for everyone"),
        ("перешли это приглашение коллеге", "forward this invitation to a coworker"),
        ("покажи отклонённые приглашения на встречи", "show declined meeting invitations"),
        ("откажись от встречи хотя нет потом решу", "decline the meeting actually I'll decide later"),
        ("не отклоняй эту встречу", "don't decline this meeting"),
    ),
    "read_wallet_balance": (
        ("какой баланс у электронного кошелька", "what's the balance in my digital wallet"),
        ("сколько денег у меня сейчас в кошельке", "how much money is in my wallet right now"),
        ("назови остаток на электронном кошельке", "read out my electronic wallet balance"),
        ("проверь сколько осталось средств в кошельке", "check how much I have left in the wallet"),
        ("что там по деньгам в моём электронном кошельке", "how much have I got in my mobile wallet"),
        ("озвучь доступную сумму в кошельке", "tell me the available amount in the wallet"),
        ("хочу знать сколько ещё могу потратить из кошелька", "I'd like to know how much is left to spend in my wallet"),
        ("электронный кошелёк скажи текущий баланс", "digital wallet tell me my current balance"),
        ("покажи баланс кошелька на начало месяца", "show the wallet balance at the start of the month"),
        ("пополни электронный кошелёк", "top up my digital wallet"),
        ("скажи сколько баллов у меня в кошельке", "how many reward points do I have in my wallet"),
        ("пришли выписку по электронному кошельку", "send me a statement for the digital wallet"),
        ("проверь баланс кошелька нет забудь", "check my wallet balance no forget it"),
        ("не называй остаток в электронном кошельке", "don't read out the digital wallet balance"),
    ),
    "read_last_wallet_payment": (
        ("сколько составил последний платёж из кошелька", "how much was the last payment from my wallet"),
        ("назови сумму последней оплаты электронным кошельком", "read me the amount of my latest digital wallet payment"),
        ("сколько я заплатил кошельком в прошлый раз", "how much did I pay with my wallet last time"),
        ("посмотри какая сумма ушла на последнюю покупку через кошелёк", "check what I spent on my last purchase with the wallet"),
        ("скажи размер последнего списания за покупку из кошелька", "tell me the last purchase amount charged to my wallet"),
        ("на какую сумму был мой последний платёж в электронном кошельке", "what was the amount of my most recent mobile wallet payment"),
        ("хочу узнать сколько сняли с кошелька при последней оплате", "I'd like to know how much the wallet was charged for the last payment"),
        ("последняя покупка через кошелёк во сколько обошлась", "what did my latest wallet purchase cost"),
        ("отмени последний платёж в кошельке", "cancel the last payment from the wallet"),
        ("кому я в последний раз платил из кошелька", "who did I last pay with my wallet"),
        ("сколько было последнее пополнение кошелька", "how much was the latest wallet deposit"),
        ("покажи пять последних платежей кошелька", "show my last five wallet payments"),
        ("скажи сумму последней оплаты кошельком стой не надо", "tell me the last wallet payment amount wait never mind"),
        ("не озвучивай сколько я заплатил кошельком в прошлый раз", "don't say how much I paid with my wallet last time"),
    ),
    "spell_aloud": (
        ("произнеси по буквам слово путешествие", "spell the word journey out loud", ("путешествие", "journey")),
        ("как пишется вокзал скажи по буквам", "how do you spell station say each letter", ("вокзал", "station")),
        ("продиктуй мне слово велосипед по одной букве", "dictate bicycle to me one letter at a time", ("велосипед", "bicycle")),
        ("расскажи по буквам как написать библиотека", "tell me how to spell library letter by letter", ("библиотека", "library")),
        ("прочти по буквам карандаш", "read out the letters in pencil", ("карандаш", "pencil")),
        ("по очереди назови буквы слова оркестр", "name each letter of orchestra in order", ("оркестр", "orchestra")),
        ("пожалуйста разбери по буквам слово корабль", "please spell out the word ship", ("корабль", "ship")),
        ("скажи мне написание слова облако по буквам", "give me the spelling of cloud out loud", ("облако", "cloud")),
        ("объясни значение слова вокзал", "explain the meaning of station"),
        ("сколько букв в слове библиотека", "how many letters are in library"),
        ("какая последняя буква в слове оркестр", "what's the last letter in orchestra"),
        ("переведи слово облако на испанский", "translate cloud into Spanish"),
        ("продиктуй карандаш по буквам нет уже вспомнил", "spell pencil out loud actually I remember now"),
        ("не произноси слово корабль по буквам", "don't spell out the word ship"),
    ),
    "count_syllables": (
        ("сколько слогов в слове библиотека", "how many syllables are in library", ("библиотека", "library")),
        ("посчитай слоги в слове корабль", "count the syllables in the word ship", ("корабль", "ship")),
        ("скажи число слогов в слове путешествие", "tell me the number of syllables in journey", ("путешествие", "journey")),
        ("на сколько слогов делится велосипед", "how many syllables does bicycle break into", ("велосипед", "bicycle")),
        ("слово карандаш сколько в нём слогов", "the word pencil how many syllables does it have", ("карандаш", "pencil")),
        ("сосчитай из скольких слогов состоит слово облако", "count how many syllables make up cloud", ("облако", "cloud")),
        ("какое количество слогов у слова вокзал", "what's the syllable count for station", ("вокзал", "station")),
        ("хочу узнать сколько слогов в слове оркестр", "I'd like to know how many syllables orchestra has", ("оркестр", "orchestra")),
        ("на какой слог падает ударение в слове библиотека", "which syllable is stressed in library"),
        ("подбери рифму к слову карандаш", "find a rhyme for pencil"),
        ("сколько гласных в слове облако", "how many vowels are in cloud"),
        ("сравни по числу слогов вокзал и путешествие", "compare station and journey by syllable count"),
        ("посчитай слоги в слове велосипед а нет отбой", "count the syllables in bicycle no cancel that"),
        ("не считай слоги в слове корабль", "don't count the syllables in ship"),
    ),
    "peak_elevation": (
        ("какая высота у горы Эльбрус", "how high is Mount Elbrus", ("эльбрус", "elbrus")),
        ("скажи высоту Килиманджаро над уровнем моря", "tell me the elevation of Kilimanjaro above sea level", ("килиманджаро", "kilimanjaro")),
        ("сколько метров в высоту Фудзияма", "how tall is Mount Fuji in meters", ("фудзияма", "fuji")),
        ("высота вершины Денали в метрах", "elevation of the summit of Denali in meters", ("денали", "denali")),
        ("узнай насколько высока гора Арарат", "find out how high Mount Ararat is", ("арарат", "ararat")),
        ("назови отметку над уровнем моря для вершины Аконкагуа", "give me the height above sea level of Aconcagua", ("аконкагуа", "aconcagua")),
        ("интересно какой высоты Олимп", "I wonder how tall Olympus is", ("олимп", "olympus")),
        ("на какой высоте находится вершина горы Кения", "what's the altitude at the top of Mount Kenya", ("кения", "kenya")),
        ("какая гора выше Эльбрус или Килиманджаро", "which is taller Elbrus or Kilimanjaro"),
        ("сколько времени занимает подъём на Фудзияму", "how long does it take to climb Mount Fuji"),
        ("какая температура на вершине Денали", "what's the temperature on top of Denali"),
        ("сколько метров от подножия до вершины Арарата", "how many meters from the base to the summit of Ararat"),
        ("назови высоту Олимпа постой уже не нужно", "tell me how high Olympus is wait never mind"),
        ("не проверяй высоту Аконкагуа", "don't check the height of Aconcagua"),
    ),
    "peak_country": (
        ("в какой стране находится Фудзияма", "what country is Mount Fuji in", ("фудзияма", "fuji")),
        ("на территории какого государства стоит Эльбрус", "which nation is Elbrus located in", ("эльбрус", "elbrus")),
        ("найди в какой стране расположена гора Денали", "find the country where Mount Denali is located", ("денали", "denali")),
        ("Килиманджаро это в какой стране", "Kilimanjaro which country is that in", ("килиманджаро", "kilimanjaro")),
        ("назови страну где находится Аконкагуа", "name the country where Aconcagua is found", ("аконкагуа", "aconcagua")),
        ("в какой стране искать гору Арарат", "in which country would I find Mount Ararat", ("арарат", "ararat")),
        ("скажи в каком государстве расположена вершина Олимп", "tell me which nation the peak Olympus belongs to", ("олимп", "olympus")),
        ("гора Кения на территории какой страны она находится", "what country is home to Mount Kenya", ("кения", "kenya")),
        ("на каком континенте Килиманджаро", "which continent is Kilimanjaro on"),
        ("покажи Эльбрус на карте", "show Elbrus on the map"),
        ("как добраться до Фудзиямы", "how do I get to Mount Fuji"),
        ("какой город ближе всего к Денали", "what city is closest to Denali"),
        ("скажи в какой стране Арарат стоп передумал", "tell me which country Ararat is in stop I changed my mind"),
        ("не ищи в какой стране находится Олимп", "don't look up which country Olympus is in"),
    ),
    "headset_media_level": (
        ("поставь громкость музыки в наушниках на 40 процентов", "set the music volume in my headphones to 40 percent", 40),
        ("сделай музыку в гарнитуре на 65 процентов", "put the headset music at 65 percent", 65),
        ("хочу слушать песни в наушниках на 50 процентах громкости", "I want songs in the headphones at 50 percent volume", 50),
        ("убавь громкость воспроизведения музыки в наушниках до 25 процентов", "lower music playback in the headphones to 25 percent", 25),
        ("прибавь музыку в наушниках до 70 процентов", "turn the music in my headphones up to 70 percent", 70),
        ("установи уровень звука песен в гарнитуре 35 процентов", "set the level for songs on the headset to 35 percent", 35),
        ("пусть в наушниках музыка играет на 55 процентов", "have the music play in my earbuds at 55 percent", 55),
        ("наушники громкость музыки 60 процентов пожалуйста", "headphone music volume 60 percent please", 60),
        ("добавь музыке в наушниках 10 процентов громкости", "increase headphone music volume by 10 percent"),
        ("включи музыку в наушниках", "start playing music in my headphones"),
        ("покажи громкость музыки в гарнитуре", "show the music volume on my headset"),
        ("поставь музыку на колонке на 50 процентов", "set music on the speaker to 50 percent"),
        ("прибавь в наушниках музыку до 60 процентов нет оставь", "turn the music up to 60 percent in my earbuds no leave it"),
        ("не меняй громкость музыки в наушниках на 25 процентов", "don't change the headphone music volume to 25 percent"),
    ),
    "headset_call_level": (
        ("выставь громкость разговора в наушниках 65 процентов", "set call volume on the headphones to 65 percent", 65),
        ("в гарнитуре голос собеседника на 40 процентов пожалуйста", "put the other caller's voice at 40 percent in the headset please", 40),
        ("хочу слышать звонящего на 70 процентах громкости в наушниках", "I'd like to hear the caller at 70 percent volume in my headphones", 70),
        ("убавь звук во время звонка в гарнитуре до 35 процентов", "lower the sound during calls on the headset to 35 percent", 35),
        ("при телефонных разговорах задай в наушниках громкость 55 процентов", "use 55 percent headphone volume for phone conversations", 55),
        ("поставь уровень голоса собеседника в наушниках 50 процентов", "set the other person's voice level in my earbuds to 50 percent", 50),
        ("прибавь громкость беседы в гарнитуре до 60 процентов", "raise headset call audio to 60 percent", 60),
        ("пусть голос при звонках в наушниках звучит на 25 процентов", "let voices on calls play at 25 percent in the headphones", 25),
        ("поставь громкость мелодии звонка на 60 процентов", "set the ringtone volume to 60 percent"),
        ("выставь чувствительность микрофона гарнитуры 35 процентов", "set headset microphone sensitivity to 35 percent"),
        ("на сколько процентов выставлена громкость разговора в наушниках", "what percentage is the headphone call volume set to"),
        ("переключи звонок с наушников на громкую связь", "switch the call from headphones to speakerphone"),
        ("выставь громкость беседы в гарнитуре 50 процентов нет отбой", "set headset call volume to 50 percent no cancel that"),
        ("не поднимай громкость разговора в наушниках до 70 процентов", "don't raise headphone call volume to 70 percent"),
    ),
    "draw_circle": (
        ("начерти окружность радиусом 25 миллиметров", "draw a circle with a radius of 25 millimeters", 25),
        ("построй на чертеже круг с радиусом 12 миллиметров", "add a circle of radius 12 millimeters to the drawing", 12),
        ("хочу окружность радиус 40 миллиметров", "I want a circle radius 40 millimeters", 40),
        ("нарисуй круг у которого радиус 15 миллиметров", "draw a circle whose radius is 15 millimeters", 15),
        ("добавь окружность от центра до края 30 миллиметров", "add a circle 30 millimeters from center to edge", 30),
        ("сделай на чертеже окружность с радиусом в 8 миллиметров", "make a circle on the drawing with an 8 millimeter radius", 8),
        ("радиус 20 миллиметров нарисуй такую окружность", "radius 20 millimeters draw me a circle like that", 20),
        ("проведи окружность с радиусом 50 миллиметров пожалуйста", "trace a circle with a radius of 50 millimeters please", 50),
        ("посчитай площадь круга радиусом 12 миллиметров", "calculate the area of a circle of radius 12 millimeters"),
        ("измени радиус выбранной окружности на 30 миллиметров", "change the selected circle's radius to 30 millimeters"),
        ("начерти полукруг радиусом 25 миллиметров", "draw a semicircle with a 25 millimeter radius"),
        ("нарисуй окружность", "draw a circle"),
        ("сделай круг радиусом 15 миллиметров нет не надо", "make a circle of radius 15 millimeters no never mind"),
        ("не рисуй окружность радиусом 40 миллиметров", "don't draw a circle with a radius of 40 millimeters"),
    ),
    "draw_square": (
        ("начерти квадрат со стороной 20 миллиметров", "draw a square with sides of 20 millimeters", 20),
        ("добавь на чертёж квадрат размером 50 миллиметров", "add a 50 millimeter square to the drawing", 50),
        ("построй квадрат с длиной стороны 8 миллиметров", "construct a square with a side length of 8 millimeters", 8),
        ("сделай мне квадрат по 25 миллиметров с каждой стороны", "make me a square 25 millimeters on each side", 25),
        ("хочу на чертеже квадрат сторона 30 миллиметров", "I want a square on the drawing side 30 millimeters", 30),
        ("нарисуй квадрат с ребром 40 миллиметров", "draw a square with an edge of 40 millimeters", 40),
        ("пусть у нового квадрата стороны будут по 15 миллиметров", "make the new square's sides 15 millimeters long", 15),
        ("сторона 12 миллиметров начерти такой квадрат", "side length 12 millimeters sketch a square that size", 12),
        ("вычисли периметр квадрата со стороной 20 миллиметров", "calculate the perimeter of a square with a 20 millimeter side"),
        ("удали квадрат со стороной 8 миллиметров", "remove the square with 8 millimeter sides"),
        ("нарисуй ромб со стороной 50 миллиметров", "draw a rhombus with a 50 millimeter side"),
        ("обведи выбранный квадрат красной линией", "outline the selected square in red"),
        ("построй квадрат со стороной 25 миллиметров нет передумал", "draw a square with 25 millimeter sides no I changed my mind"),
        ("не добавляй квадрат размером 30 миллиметров", "don't add a 30 millimeter square"),
    ),
    "weekday_device_limit": (
        ("поставь Саше лимит экрана 45 минут в день по будням", "set Alex's weekday screen time limit to 45 minutes a day", ("саше", "alex"), 45),
        ("пусть Аня в рабочие дни сидит в телефоне максимум 30 минут", "let Anna use the phone for at most 30 minutes on weekdays", ("аня", "anna"), 30),
        ("ограничь экранное время Максима по будням до 60 минут", "limit Max's screen time to 60 minutes on weekdays", ("максима", "max"), 60),
        ("для Кати с понедельника по пятницу задай 90 минут экрана в день", "give Kate 90 minutes of daily screen time Monday through Friday", ("кати", "kate"), 90),
        ("разреши Олегу по будням пользоваться планшетом по 40 минут", "allow Oleg 40 minutes a day on the tablet on weekdays", ("олегу", "oleg"), 40),
        ("Диме в будние дни выдели на экран 75 минут ежедневно", "give Dan a daily screen allowance of 75 minutes on weekdays", ("диме", "dan"), 75),
        ("лимит телефона для Лены на каждый будний день 50 минут", "phone limit for Helen each weekday 50 minutes", ("лены", "helen"), 50),
        ("установи Ире по рабочим дням ограничение на экран 20 минут", "set a 20 minute screen limit for Iris on workdays", ("ире", "iris"), 20),
        ("какой лимит экрана у Ани по будням", "what's Anna's weekday screen limit"),
        ("добавь Саше к будничному лимиту экрана 15 минут", "add 15 minutes to Alex's weekday screen allowance"),
        ("ограничь Олегу телефон по вторникам до 40 минут", "limit Oleg's phone to 40 minutes on Tuesdays"),
        ("сними будничные ограничения на экран у Кати", "remove Kate's weekday screen restrictions"),
        ("задай Максиму по будням 30 минут экрана нет отмена", "set Max's weekday screen time to 30 minutes actually cancel that"),
        ("не ограничивай экранное время Димы по будням до 45 минут", "don't limit Dan to 45 minutes of weekday screen time"),
    ),
    "weekend_device_limit": (
        ("ограничь Ане экранное время в выходные до 60 минут в день", "limit Anna's weekend screen time to 60 minutes a day", ("ане", "anna"), 60),
        ("для Максима поставь по выходным лимит телефона 90 минут", "set Max's weekend phone limit to 90 minutes", ("максима", "max"), 90),
        ("каждую субботу и воскресенье Саше можно по 40 минут экрана", "allow Alex 40 minutes of screen time every Saturday and Sunday", ("саше", "alex"), 40),
        ("в выходные выдели Лене 45 минут на планшет в день", "give Helen 45 minutes on the tablet each weekend day", ("лене", "helen"), 45),
        ("пусть Катя пользуется устройством по выходным не больше 75 минут в день", "let Kate use the device for at most 75 minutes per day on weekends", ("катя", "kate"), 75),
        ("задай Ире выходной лимит экрана 50 минут ежедневно", "set Iris's daily weekend screen allowance to 50 minutes", ("ире", "iris"), 50),
        ("по выходным для Олега ограничение телефона 30 минут в сутки", "weekend phone restriction for Oleg 30 minutes per day", ("олега", "oleg"), 30),
        ("разреши Диме в выходные по 20 минут экранного времени", "allow Dan 20 minutes of screen time each day on weekends", ("диме", "dan"), 20),
        ("сколько времени Саша провёл с телефоном за выходные", "how much time did Alex spend on the phone over the weekend"),
        ("сократи лимит экрана Иры по выходным на 20 минут", "reduce Iris's weekend screen limit by 20 minutes"),
        ("установи Кате на воскресенье 50 минут экранного времени", "set Kate's screen time to 50 minutes for Sunday"),
        ("скопируй ограничения Максима с будней на выходные", "copy Max's weekday restrictions to weekends"),
        ("в выходные выдели Ане 90 минут на экран постой не надо", "give Anna 90 minutes of weekend screen time wait never mind"),
        ("не меняй Олегу лимит телефона по выходным на 60 минут", "don't change Oleg's weekend phone limit to 60 minutes"),
    ),
    "workout_auto_pause": (
        ("включи автопаузу для бега", "enable auto pause for running", ("бега", "running"), True),
        ("отключи автоматические паузы на велопрогулках", "turn off automatic pauses for cycling", ("велопрогулках", "cycling"), False),
        ("пусть при ходьбе тренировка сама приостанавливается когда я стою", "pause the walking workout automatically when I stop moving", ("ходьбе", "walking"), True),
        ("убери автопаузу в режиме лыжи", "disable auto pause in skiing mode", ("лыжи", "skiing"), False),
        ("для гребли активируй паузу при остановках", "activate pausing when stopped for rowing", ("гребли", "rowing"), True),
        ("выключи на часах автопаузу для походов", "switch off auto pause for hiking on my watch", ("походов", "hiking"), False),
        ("на пробежках поставь автоматическую паузу при остановке", "set jogging to pause automatically when I stop", ("пробежках", "jogging"), True),
        ("запрети автоматическую остановку таймера при катании на роликах", "disable pausing the timer automatically for skating", ("роликах", "skating"), False),
        ("поставь текущую тренировку по бегу на паузу", "pause my current running workout"),
        ("возобнови запись ходьбы", "resume the walking session"),
        ("проверь включена ли автопауза для лыж", "check if auto pause is enabled for skiing"),
        ("включи автопаузу для всех видов спорта", "enable auto pause for every sport"),
        ("включи автопаузу для гребли нет забудь", "enable auto pause for rowing no forget that"),
        ("не выключай автопаузу в походах", "don't disable auto pause for hiking"),
    ),
    "workout_route_recording": (
        ("включи запись маршрута для походов", "turn on route recording for hiking", ("походов", "hiking"), True),
        ("отключи отслеживание пути по GPS для бега", "disable GPS route tracking for running", ("бега", "running"), False),
        ("пусть часы сохраняют трек при катании на лыжах", "have my watch save the GPS track for skiing", ("лыжах", "skiing"), True),
        ("выключи запись пути когда занимаюсь греблей", "switch off recording my route when rowing", ("греблей", "rowing"), False),
        ("активируй сохранение маршрута при ходьбе", "enable saving the route for walking", ("ходьбе", "walking"), True),
        ("убери запись трека в режиме ролики", "turn off track recording in skating mode", ("ролики", "skating"), False),
        ("для велопрогулок записывай мой маршрут по GPS", "record my GPS route for cycling", ("велопрогулок", "cycling"), True),
        ("прекрати сохранять пройденный путь на пробежках", "stop saving my route when jogging", ("пробежках", "jogging"), False),
        ("покажи маршрут вчерашней пробежки", "show me yesterday's jogging route"),
        ("удали запись маршрута последнего похода", "delete the recorded route from my last hike"),
        ("проверь сохраняется ли трек при ходьбе", "check whether the track is saved for walking"),
        ("поделись маршрутом велопрогулки с друзьями", "share my cycling route with friends"),
        ("включи запись пути на лыжах нет оставь как есть", "enable route recording for skiing no leave it as it is"),
        ("не отключай запись маршрута для бега", "don't turn off route recording for running"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel23/menus-v1")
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
