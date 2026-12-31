"""Paired RU/EN requests held out from experiment 20 development."""
import random

from benchmarks.catalog20 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "suggest_chess_move": (
        ("подскажи ход в шахматах", "suggest a chess move"),
        ("как мне сейчас лучше сходить в этой партии", "what's my best move in this game"),
        ("нужен совет куда пойти в шахматах", "I could use a hint on my next chess move"),
        ("покажи сильнейшее продолжение на доске", "show me the strongest continuation on the board"),
        ("посоветуй следующий ход за меня", "recommend my next move"),
        ("в этой позиции какой ход лучше всего", "what move would be best in this position"),
        ("давай подсказку по моей шахматной партии", "give me a hint for my chess game"),
        ("чем мне ответить на ход соперника в шахматах", "how should I respond to my opponent's move in chess"),
        ("сделай за меня лучший ход", "play the best move for me"),
        ("какой ход я сделал последним", "what move did I make last"),
        ("объясни правила рокировки", "explain how castling works"),
        ("покажи все возможные ходы коня", "show all legal knight moves"),
        ("подскажи лучший ход нет сам подумаю", "suggest a move actually I'll figure it out"),
        ("не подсказывай мне в шахматах", "don't give me any chess hints"),
    ),
    "resign_chess_game": (
        ("сдаюсь в шахматах", "I resign in chess"),
        ("признай поражение в этой партии", "concede this game"),
        ("сдай за меня шахматную партию", "resign the chess game for me"),
        ("всё я сдаюсь засчитай мне проигрыш", "I give up mark this as a loss for me"),
        ("в шахматах отдаю победу сопернику", "give my opponent the win in this chess game"),
        ("хватит играть в шахматы хочу сдаться", "I'm done playing chess let me resign"),
        ("нажми сдаться в моей партии", "press resign in my game"),
        ("тут уже не выиграть признаю поражение", "I can't win this one I concede"),
        ("предложи сопернику ничью", "offer my opponent a draw"),
        ("начни новую партию в шахматы", "start a new chess game"),
        ("покажи мои проигранные партии", "show me the games I've lost"),
        ("отмени последний ход на доске", "undo the last move on the board"),
        ("сдаюсь в этой партии стой я передумал", "I resign this game wait I changed my mind"),
        ("не сдавай партию в шахматы", "don't resign this chess game"),
    ),
    "identify_current_song": (
        ("что за песня сейчас играет", "what song is playing right now"),
        ("узнай исполнителя и название этого трека", "find the artist and title of this track"),
        ("кто поёт эту песню", "who sings this song"),
        ("послушай музыку вокруг и скажи как она называется", "listen to the music around us and tell me its name"),
        ("определи что за мелодия звучит", "identify the tune that's playing"),
        ("скажи чей это трек", "tell me whose track this is"),
        ("распознай песню которую сейчас слышно", "recognize the song you can hear right now"),
        ("вот эта музыка как называется", "what's the name of this music"),
        ("найди другие песни этого исполнителя", "find more songs by this artist"),
        ("какая песня играла перед этой", "what song was on before this one"),
        ("сохрани этот трек в избранное", "save this track to my favorites"),
        ("из какого альбома эта песня", "what album is this song from"),
        ("определи что играет хотя уже вспомнил не надо", "identify what's playing never mind I remember"),
        ("не определяй название песни", "don't identify the song"),
    ),
    "display_current_lyrics": (
        ("покажи слова этой песни", "show me the lyrics to this song"),
        ("выведи на экран текст того что играет", "put the words to what's playing on the screen"),
        ("хочу подпевать открой слова песни", "I want to sing along pull up the lyrics"),
        ("текст текущего трека пожалуйста", "lyrics for the current track please"),
        ("что там поют покажи весь текст", "what are they singing show me all the words"),
        ("дай почитать слова звучащей сейчас песни", "let me read the lyrics of the song that's on"),
        ("отобрази текст этой композиции", "display the words to this tune"),
        ("найди слова к песне которую слышно рядом", "bring up lyrics for the song playing nearby"),
        ("переведи текст этой песни на испанский", "translate the lyrics to this song into Spanish"),
        ("скрой слова текущей песни", "hide the lyrics to the current song"),
        ("сохрани слова песни в файл", "save the song lyrics to a file"),
        ("кто написал слова этой песни", "who wrote the words to this song"),
        ("выведи текст песни нет оставь как есть", "show the lyrics wait leave it as it is"),
        ("не показывай слова этой песни", "don't show the lyrics to this song"),
    ),
    "check_library_book": (
        ("есть в библиотеке Дюна", "does the library have Dune available", ("дюна", "dune")),
        ("проверь можно ли сейчас взять в библиотеке Гамлета", "check if I can borrow Hamlet from the library now", ("гамлета", "hamlet")),
        ("узнай доступна ли книга Солярис", "find out if the book Solaris is available", ("солярис", "solaris")),
        ("остался свободный экземпляр книги Бэмби", "any copies of Bambi left to borrow", ("бэмби", "bambi")),
        ("в библиотеке Одиссея есть в наличии", "is the Odyssey in stock at the library", ("одиссея", "odyssey")),
        ("посмотри не разобрали ли в библиотеке Хоббита", "see if the library still has a copy of Hobbit", ("хоббита", "hobbit")),
        ("скажи доступен ли Робинзон для выдачи", "tell me if Robinson is available to check out", ("робинзон", "robinson")),
        ("Эмма есть сейчас на полке в библиотеке", "is Emma on the shelf at the library right now", ("эмма", "emma")),
        ("когда я должен вернуть Дюну в библиотеку", "when do I have to return Dune to the library"),
        ("кто автор книги Солярис", "who wrote the book Solaris"),
        ("в какой библиотеке есть Гамлет", "which library has Hamlet"),
        ("есть в библиотеке аудиоверсия Хоббита", "does the library have the Hobbit audiobook"),
        ("проверь наличие книги Эмма в библиотеке отбой", "check library availability for Emma cancel that"),
        ("не проверяй доступна ли Одиссея", "don't check if the Odyssey is available"),
    ),
    "hold_library_book": (
        ("забронируй мне Дюну в библиотеке", "put Dune on hold at the library", ("дюну", "dune")),
        ("попроси в библиотеке отложить Гамлета", "ask the library to set Hamlet aside for me", ("гамлета", "hamlet")),
        ("поставь бронь на книгу Солярис", "place a hold on the book Solaris", ("солярис", "solaris")),
        ("Хоббита в библиотеке оставь за мной", "reserve Hobbit for me at the library", ("хоббита", "hobbit")),
        ("хочу заказать Одиссею к выдаче в библиотеке", "I'd like to request the Odyssey for library pickup", ("одиссею", "odyssey")),
        ("оформи библиотечную бронь на Робинзона", "make a library reservation for Robinson", ("робинзона", "robinson")),
        ("пусть в библиотеке придержат книгу Эмма для меня", "have the library hold Emma for me", ("эмма", "emma")),
        ("зарезервируй экземпляр книги Бэмби заберу в библиотеке", "save me a copy of Bambi for library pickup", ("бэмби", "bambi")),
        ("сними бронь с Дюны в библиотеке", "cancel my library hold on Dune"),
        ("продли срок выдачи Гамлета", "renew my loan of Hamlet"),
        ("забронируй два экземпляра книги Солярис", "reserve two copies of Solaris"),
        ("покажи все книги которые я забронировал", "show all the books I have on hold"),
        ("забронируй Хоббита нет пока не надо", "reserve Hobbit no never mind for now"),
        ("не откладывай мне Одиссею в библиотеке", "don't put the Odyssey on hold at the library"),
    ),
    "sunrise_in_city": (
        ("во сколько сегодня восход в Туле", "what time is sunrise in Austin today", ("туле", "austin")),
        ("когда в Казани встаёт солнце", "when does the sun come up in Boston", ("казани", "boston")),
        ("узнай время восхода солнца в Риме", "look up the sunrise time in Rome", ("риме", "rome")),
        ("во сколько покажется солнце над Прагой", "what time will the sun come up over Prague", ("прагой", "prague")),
        ("для Омска назови местное время восхода", "give me the local sunrise time for Leeds", ("омска", "leeds")),
        ("солнце сегодня в Перми когда взойдёт", "when will the sun rise today in Bristol", ("перми", "bristol")),
        ("проверь во сколько взошло солнце в Париже сегодня", "check when the sun rose in Paris today", ("париже", "paris")),
        ("Москва время восхода на сегодня", "London sunrise time for today", ("москва", "london")),
        ("во сколько завтра восход в Туле", "what time is sunrise in Austin tomorrow"),
        ("покажи фото восхода над Прагой", "show a sunrise photo of Prague"),
        ("во сколько сегодня взойдёт луна в Риме", "when is moonrise in Rome today"),
        ("разбуди меня с восходом солнца в Омске", "wake me at sunrise in Leeds"),
        ("когда восход в Москве а нет забудь", "when is sunrise in London actually forget it"),
        ("не ищи когда встаёт солнце в Перми", "don't look up when the sun rises in Bristol"),
    ),
    "sunset_in_city": (
        ("во сколько закат в Казани", "when is sunset in Boston", ("казани", "boston")),
        ("когда сегодня сядет солнце в Перми", "when will the sun set in Bristol today", ("перми", "bristol")),
        ("посмотри время захода солнца в Москве", "check the time the sun goes down in London", ("москве", "london")),
        ("Париж во сколько там закат сегодня", "Paris what time is sunset there today", ("париж", "paris")),
        ("назови местное время заката для Рима", "give me the local sunset time for Rome", ("рима", "rome")),
        ("хочу узнать во сколько солнце скроется за горизонтом в Омске", "I'd like to know when the sun dips below the horizon in Leeds", ("омске", "leeds")),
        ("уточни когда солнце заходит в Туле", "find out when the sun sets in Austin", ("туле", "austin")),
        ("скажи время сегодняшнего заката в Праге", "tell me today's sunset time in Prague", ("праге", "prague")),
        ("когда был закат вчера в Перми", "what time was sunset yesterday in Bristol"),
        ("сколько длится световой день в Риме", "how many hours of daylight does Rome get"),
        ("покажи лучшие места для встречи заката в Париже", "show me the best places to watch the sunset in Paris"),
        ("будет ли облачно на закате в Москве", "will it be cloudy at sunset in London"),
        ("проверь когда закат в Туле ладно не нужно", "check when the sun sets in Austin actually never mind"),
        ("не показывай время заката в Казани", "don't show the sunset time in Boston"),
    ),
    "resize_image_width": (
        ("сделай ширину картинки 800 пикселей", "make the picture 800 pixels wide", 800),
        ("измени ширину изображения на 640 пикселей", "change the image width to 640 pixels", 640),
        ("по горизонтали мне нужно 320 пикселей", "I need 320 pixels across", 320),
        ("подгони фото под ширину 900 пикселей", "resize the photo to a width of 900 pixels", 900),
        ("пусть у этой картинки будет 500 пикселей в ширину", "let this picture be 500 pixels wide", 500),
        ("задай горизонтальный размер снимка 720 пикселей", "set the horizontal dimension of the photo to 720 pixels", 720),
        ("картинку по ширине до 480 пикселей пожалуйста", "scale the picture to 480 pixels in width please", 480),
        ("сделай фото шириной в 600 пикселей", "size the photo to 600 pixels across", 600),
        ("обрежь справа 50 пикселей", "crop 50 pixels off the right side"),
        ("сколько пикселей в ширину у картинки", "how wide in pixels is the picture"),
        ("сделай ширину фотографии 10 сантиметров", "make the photo 10 centimeters wide"),
        ("увеличь ширину изображения на 20 процентов", "increase the image width by 20 percent"),
        ("выставь ширину фото 800 пикселей нет отмена", "set photo width to 800 pixels no cancel that"),
        ("не меняй ширину снимка на 320 пикселей", "don't change the photo width to 320 pixels"),
    ),
    "resize_image_height": (
        ("сделай картинку высотой 600 пикселей", "make the picture 600 pixels tall", 600),
        ("поставь высоту фотографии 480 пикселей", "set the photo height to 480 pixels", 480),
        ("по вертикали нужно 720 пикселей", "I need 720 pixels vertically", 720),
        ("хочу чтобы изображение было 500 пикселей в высоту", "I want the image to be 500 pixels high", 500),
        ("измени высоту снимка до 900 пикселей", "resize the photo to a height of 900 pixels", 900),
        ("задай вертикальный размер картинки 320 пикселей", "set the vertical size of the picture to 320 pixels", 320),
        ("подгони это фото по высоте до 640 пикселей", "scale this photo to 640 pixels tall", 640),
        ("высоту изображения выставь в 800 пикселей", "change the image height to 800 pixels", 800),
        ("какая высота сейчас у изображения", "how tall is the image right now"),
        ("убери сверху 30 пикселей", "remove 30 pixels from the top"),
        ("удвой высоту картинки", "double the height of the picture"),
        ("сделай снимок высотой в 12 сантиметров", "make the photo 12 centimeters tall"),
        ("поменяй высоту на 500 пикселей постой передумал", "change the height to 500 pixels hang on I changed my mind"),
        ("не ставь высоту картинки 900 пикселей", "don't set the picture height to 900 pixels"),
    ),
    "treadmill_speed": (
        ("установи скорость беговой дорожки 8 километров в час", "set the treadmill speed to 8 kilometers per hour", 8),
        ("на дорожке хочу бежать со скоростью 10 километров в час", "I want to run at 10 kilometers an hour on the treadmill", 10),
        ("выставь на беговой дорожке 6 километров в час", "put the treadmill at 6 kilometers per hour", 6),
        ("разгони дорожку до 12 километров в час", "speed up the treadmill to 12 kilometers an hour", 12),
        ("пусть полотно движется со скоростью 5 километров в час", "have the belt move at 5 kilometers per hour", 5),
        ("сбавь скорость дорожки до 7 километров в час", "slow the treadmill down to 7 kilometers per hour", 7),
        ("поставь мне темп 9 километров в час на дорожке", "give me a pace of 9 kilometers an hour on the treadmill", 9),
        ("беговая дорожка скорость 4 километра в час", "treadmill speed 4 kilometers per hour", 4),
        ("прибавь к скорости дорожки 2 километра в час", "add 2 kilometers per hour to the treadmill speed"),
        ("какая у дорожки сейчас скорость", "how fast is the treadmill going now"),
        ("запусти тренировку на дорожке на 10 минут", "start a treadmill workout for 10 minutes"),
        ("покажи среднюю скорость бега за сегодня", "show my average running speed for today"),
        ("разгони дорожку до 9 километров в час стой не надо", "speed up the treadmill to 9 kilometers per hour wait never mind"),
        ("не ставь скорость дорожки 8 километров в час", "don't set the treadmill speed to 8 kilometers per hour"),
    ),
    "treadmill_incline": (
        ("поставь наклон беговой дорожки 5 процентов", "set the treadmill incline to 5 percent", 5),
        ("на дорожке хочу подъём в 8 процентов", "give me an 8 percent grade on the treadmill", 8),
        ("установи уклон полотна на 4 процента", "set the belt incline to 4 percent", 4),
        ("увеличь наклон дорожки до 10 процентов", "raise the treadmill incline to 10 percent", 10),
        ("сделай на беговой дорожке подъём 12 процентов", "put the treadmill on a 12 percent slope", 12),
        ("пусть дорожка идёт в гору под уклоном 7 процентов", "let the treadmill go uphill at a 7 percent incline", 7),
        ("опусти наклон дорожки до 6 процентов", "lower the incline on the treadmill to 6 percent", 6),
        ("беговая дорожка уклон 9 процентов", "treadmill grade 9 percent", 9),
        ("прибавь к наклону дорожки 3 процента", "increase the treadmill incline by 3 percent"),
        ("проверь текущий уклон дорожки", "check the current treadmill grade"),
        ("начни программу переменного наклона на дорожке", "start a variable incline program on the treadmill"),
        ("покажи график уклона полотна за тренировку", "show a graph of the treadmill incline during the workout"),
        ("задай уклон дорожки 7 процентов нет оставь как есть", "set treadmill incline to 7 percent no leave it as it is"),
        ("не поднимай наклон дорожки до 5 процентов", "don't raise the treadmill incline to 5 percent"),
    ),
    "learn_new_cards": (
        ("начни учить 10 новых карточек из колоды Природа", "start learning 10 new cards from the Nature deck", ("природа", "nature"), 10),
        ("дай мне 6 ещё не изученных карточек из колоды История", "give me 6 unseen flashcards from the History deck", ("история", "history"), 6),
        ("в колоде Птицы открой 12 новых карточек", "in the Birds deck open 12 new flashcards", ("птицы", "birds"), 12),
        ("хочу выучить 8 новых слов из колоды Немецкий", "I want to learn 8 new words from the German deck", ("немецкий", "german"), 8),
        ("давай позанимаемся с колодой Глаголы возьми 15 новых карточек", "let's study the Verbs deck take 15 new flashcards", ("глаголы", "verbs"), 15),
        ("покажи 20 незнакомых карточек по теме Космос", "show me 20 unfamiliar cards from Space", ("космос", "space"), 20),
        ("из колоды Столицы начни изучение 5 новых карточек", "start studying 5 new cards from the Capitals deck", ("столицы", "capitals"), 5),
        ("словарь Английский хочу пройти 9 новых карточек", "I'd like to go through 9 new cards from English", ("английский", "english"), 9),
        ("добавь 10 новых карточек в колоду История", "add 10 new cards to the History deck"),
        ("сколько новых карточек осталось в колоде Природа", "how many unseen cards are left in the Nature deck"),
        ("измени дневной лимит новых карточек в колоде Немецкий на 8", "change the daily limit on new cards in German to 8"),
        ("начни учить новые карточки из колоды Птицы", "start learning new cards from the Birds deck"),
        ("покажи 5 новых карточек из колоды Глаголы нет не сейчас", "show 5 new cards from Verbs no not now"),
        ("не начинай 6 новых карточек из колоды Столицы", "don't start 6 new flashcards from Capitals"),
    ),
    "review_old_cards": (
        ("повтори со мной 12 карточек из колоды Природа", "review 12 flashcards from the Nature deck with me", ("природа", "nature"), 12),
        ("хочу повторить 5 изученных карточек по теме Космос", "I want to revise 5 previously learned cards from Space", ("космос", "space"), 5),
        ("начни повторение колоды Столицы возьми 20 карточек", "start reviewing Capitals take 20 cards", ("столицы", "capitals"), 20),
        ("выдай 8 старых карточек на повторение из колоды Глаголы", "give me 8 old cards to review from the Verbs deck", ("глаголы", "verbs"), 8),
        ("давай освежим в памяти 10 карточек из колоды История", "let's refresh my memory with 10 cards from History", ("история", "history"), 10),
        ("английский повторим 15 знакомых карточек", "English let's review 15 familiar flashcards", ("английский", "english"), 15),
        ("по колоде Птицы запусти повтор на 9 карточек", "run a 9 card review session for the Birds deck", ("птицы", "birds"), 9),
        ("пройдём заново 6 карточек из колоды Немецкий", "go over 6 cards again from the German deck", ("немецкий", "german"), 6),
        ("сколько карточек в колоде История пора повторять", "how many cards in History are due for review"),
        ("отложи повторение 5 карточек из колоды Космос", "postpone reviewing 5 flashcards from Space"),
        ("удали 10 старых карточек из колоды Глаголы", "delete 10 old flashcards from Verbs"),
        ("напомни завтра повторить 8 карточек из колоды Столицы", "remind me tomorrow to review 8 cards from Capitals"),
        ("повторим 6 карточек из колоды Птицы хотя нет отмена", "let's revise 6 cards from Birds actually cancel that"),
        ("не запускай повторение 9 карточек из колоды Природа", "don't start reviewing 9 cards from Nature"),
    ),
    "app_microphone_access": (
        ("разреши приложению Встреча доступ к микрофону", "allow Meet to access the microphone", ("встреча", "meet"), True),
        ("запрети чату Мост использовать микрофон", "block Bridge from using the microphone", ("мост", "bridge"), False),
        ("дай приложению Эхо право записывать с микрофона", "give Echo permission to record from the microphone", ("эхо", "echo"), True),
        ("у приложения Блокнот отзови доступ к микрофону", "revoke microphone access for Notepad", ("блокнот", "notepad"), False),
        ("открой для программы Волна доступ к микрофону телефона", "grant Wave access to the phone microphone", ("волна", "wave"), True),
        ("выключи разрешение на микрофон для Кадра", "turn off the mic permission for Frame", ("кадра", "frame"), False),
        ("пусть Лента пользуется микрофоном", "let Feed use the mic", ("лента", "feed"), True),
        ("убери у программы Пульс права на микрофон", "remove microphone permissions from Pulse", ("пульс", "pulse"), False),
        ("проверь есть ли у Эха доступ к микрофону", "check if Echo has microphone access"),
        ("разреши программе Волна использовать камеру", "allow Wave to use the camera"),
        ("запиши сообщение через микрофон в приложении Мост", "record a voice message in Bridge"),
        ("какие приложения использовали микрофон сегодня", "which apps used the microphone today"),
        ("дай Ленте доступ к микрофону стоп передумала", "give Feed microphone access stop I changed my mind"),
        ("не запрещай Встрече пользоваться микрофоном", "don't block Meet from using the microphone"),
    ),
    "app_location_access": (
        ("разреши приложению Пульс определять моё местоположение", "allow Pulse to access my location", ("пульс", "pulse"), True),
        ("запрети программе Волна отслеживать геопозицию", "prevent Wave from tracking my location", ("волна", "wave"), False),
        ("дай Встрече разрешение на геолокацию", "give Meet location permission", ("встрече", "meet"), True),
        ("отключи доступ к местоположению у Эха", "disable location access for Echo", ("эха", "echo"), False),
        ("пусть приложение Блокнот видит где я нахожусь", "let Notepad see where I am", ("блокнот", "notepad"), True),
        ("убери у Ленты права на геоданные", "take away location permissions from Feed", ("ленты", "feed"), False),
        ("открой Кадру доступ к геопозиции телефона", "grant Frame access to the phone's location", ("кадру", "frame"), True),
        ("отзови разрешение на геолокацию для приложения Мост", "revoke location permission for Bridge", ("мост", "bridge"), False),
        ("покажи какие приложения сейчас определяют мою геопозицию", "show which apps are using my location now"),
        ("отправь моё местоположение через Ленту", "send my location through Feed"),
        ("разреши Эху доступ к геопозиции только на час", "allow Echo to use my location for just an hour"),
        ("проверь есть ли у Кадра доступ к геоданным", "check if Frame can access location data"),
        ("запрети Пульсу определять мою геопозицию а нет отбой", "block Pulse from seeing my location actually never mind"),
        ("не разрешай Блокноту отслеживать местоположение", "don't let Notepad track my location"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel20/menus-v1")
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
