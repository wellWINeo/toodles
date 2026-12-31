"""Paired RU/EN requests held out from experiment 21 development."""
import random

from benchmarks.catalog21 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "pause_voice_memo": (
        ("поставь запись диктофона на паузу", "pause the voice recording"),
        ("приостанови диктофон ненадолго", "pause the voice recorder for a bit"),
        ("прерви запись голоса потом продолжим", "hold the voice recording we'll continue later"),
        ("пауза на диктофоне пожалуйста", "hit pause on the recorder please"),
        ("можешь пока приостановить запись звука", "can you suspend the audio recording for now"),
        ("на минутку на паузу голосовую заметку", "put the voice memo on pause for a moment"),
        ("давай сделаем перерыв в записи на диктофон", "let's take a break from recording this voice memo"),
        ("временно останови запись не закрывая её", "temporarily stop recording and keep the session open"),
        ("возобнови запись на диктофоне", "resume the voice recording"),
        ("начни новую голосовую заметку", "start a new voice memo"),
        ("проверь на паузе ли диктофон", "check whether the recorder is paused"),
        ("приостанови воспроизведение голосовой заметки", "pause playback of the voice memo"),
        ("диктофон на паузу нет продолжай записывать", "pause the recorder actually keep recording"),
        ("не ставь запись голоса на паузу", "don't pause the voice recording"),
    ),
    "finish_voice_memo": (
        ("закончи и сохрани запись с диктофона", "finish and save the voice recording"),
        ("всё я закончил диктофон можно остановить", "I'm done you can stop the recorder now"),
        ("сохрани эту голосовую заметку", "save this voice memo"),
        ("заверши запись звука и запиши в файл", "end the audio recording and write it to a file"),
        ("выключи запись на диктофоне с сохранением", "stop the voice recorder and keep the recording"),
        ("нажми готово в диктофоне", "hit done on the voice recorder"),
        ("останови запись голоса сохрани что получилось", "stop recording my voice and save what we got"),
        ("дальше записывать не нужно сохрани аудио", "that's all I want to record save the audio"),
        ("удали текущую запись диктофона", "delete the current voice recording"),
        ("поделись последней голосовой заметкой", "share the last voice memo"),
        ("переименуй запись в интервью", "rename the recording to interview"),
        ("сколько времени уже пишет диктофон", "how long has the voice recorder been running"),
        ("сохрани запись диктофона погоди я ещё говорю", "save the voice recording wait I'm still talking"),
        ("не завершай запись с диктофона", "don't finish the voice recording"),
    ),
    "read_compass_heading": (
        ("назови направление по компасу", "read out the compass heading"),
        ("какой у меня сейчас азимут", "what's my current bearing"),
        ("куда я смотрю сколько градусов по компасу", "which way am I facing in degrees on the compass"),
        ("скажи мой курс в градусах", "tell me my heading in degrees"),
        ("компас что у нас за направление", "compass which way are we pointing"),
        ("озвучь текущие показания компаса", "read me the current compass reading"),
        ("хочу знать на какой азимут направлен телефон", "I'd like the bearing my phone is pointing at"),
        ("сколько градусов сейчас показывает компас", "how many degrees does the compass show now"),
        ("сохрани текущее направление компаса", "save the current compass heading"),
        ("в какую сторону от меня находится север", "which way is north from here"),
        ("какой был азимут пять минут назад", "what was my heading five minutes ago"),
        ("построй маршрут по азимуту 45 градусов", "plot a course on a bearing of 45 degrees"),
        ("скажи куда указывает компас хотя нет не надо", "tell me the compass heading actually never mind"),
        ("не озвучивай показания компаса", "don't read the compass heading aloud"),
    ),
    "calibrate_compass": (
        ("откалибруй компас на телефоне", "calibrate the compass on my phone"),
        ("запусти настройку точности компаса", "start adjusting the accuracy of the compass"),
        ("компас врёт давай его откалибруем", "the compass is off let's calibrate it"),
        ("начни калибровку датчика направления", "begin calibration of the direction sensor"),
        ("помоги заново откалибровать мой компас", "help me recalibrate my compass"),
        ("включи режим калибровки компаса", "put the compass into calibration mode"),
        ("пора провести калибровку встроенного компаса", "time to calibrate the built in compass"),
        ("давай поправим показания компаса через калибровку", "let's correct the compass reading by calibrating it"),
        ("когда последний раз калибровали компас", "when was the compass last calibrated"),
        ("проверь точность компаса", "check the accuracy of the compass"),
        ("запусти калибровку экрана", "start screen calibration"),
        ("переключи компас на истинный север", "switch the compass to true north"),
        ("откалибруй компас нет давай в другой раз", "calibrate the compass no let's do it another time"),
        ("не запускай калибровку компаса", "don't start compass calibration"),
    ),
    "play_animal_call": (
        ("дай послушать голос волка", "let me hear what a wolf sounds like", ("волка", "wolf")),
        ("как кричит сова включи звук", "play the sound an owl makes", ("сова", "owl")),
        ("воспроизведи рёв льва", "play a lion's roar", ("льва", "lion")),
        ("хочу послушать как поёт соловей", "I'd like to hear a nightingale sing", ("соловей", "nightingale")),
        ("включи мне запись голоса дельфина", "play me a recording of a dolphin call", ("дельфина", "dolphin")),
        ("покажи как квакает лягушка", "show me what a frog sounds like", ("лягушка", "frog")),
        ("как звучит слон дай послушать", "what does an elephant sound like let me listen", ("слон", "elephant")),
        ("поставь звуки которые издаёт лиса", "play the noises a fox makes", ("лиса", "fox")),
        ("почему волки воют", "why do wolves howl"),
        ("узнай какое животное издаёт этот звук", "identify the animal making this sound"),
        ("покажи видео про льва", "show a video about a lion"),
        ("поставь голос совы на звонок", "set an owl call as my ringtone"),
        ("включи звук слона нет лучше не надо", "play an elephant sound no never mind"),
        ("не воспроизводи вой волка", "don't play the sound of a wolf howling"),
    ),
    "describe_animal_habitat": (
        ("где обитает волк", "where does a wolf live", ("волк", "wolf")),
        ("расскажи про среду обитания дельфина", "tell me about a dolphin's habitat", ("дельфина", "dolphin")),
        ("в каких местах водится лиса", "what kind of places do foxes live in", ("лиса", "foxes")),
        ("в какой местности можно встретить слона в природе", "where would you find an elephant in the wild", ("слона", "elephant")),
        ("опиши естественные условия жизни совы", "describe the natural habitat of an owl", ("совы", "owl")),
        ("где обычно живёт лягушка", "where does a frog usually live", ("лягушка", "frog")),
        ("хочу узнать в каких краях встречается соловей", "I'd like to know where a nightingale can be found", ("соловей", "nightingale")),
        ("расскажи где в дикой природе живёт лев", "tell me where a lion lives in the wild", ("лев", "lion")),
        ("сколько лет живёт слон", "how long does an elephant live"),
        ("чем питается лиса в природе", "what does a fox eat in the wild"),
        ("в каком зоопарке можно увидеть волка", "which zoo has a wolf I can see"),
        ("как сова охотится ночью", "how does an owl hunt at night"),
        ("где живёт дельфин а впрочем забудь", "where does a dolphin live actually forget it"),
        ("не рассказывай про среду обитания льва", "don't describe a lion's habitat"),
    ),
    "club_league_position": (
        ("на каком месте в чемпионате Спартак", "where does Arsenal stand in the league", ("спартак", "arsenal")),
        ("покажи позицию Зенита в турнирной таблице", "show Liverpool's position in the league table", ("зенита", "liverpool")),
        ("как высоко сейчас Динамо в таблице лиги", "how high up the league table is Chelsea now", ("динамо", "chelsea")),
        ("узнай место Локомотива в чемпионате по футболу", "check Everton's place in the soccer league", ("локомотива", "everton")),
        ("какую строчку занимает Рубин в таблице чемпионата", "what spot does Fulham hold in the standings", ("рубин", "fulham")),
        ("скажи какое место у Краснодара в лиге", "tell me where Newcastle ranks in the league", ("краснодара", "newcastle")),
        ("проверь текущую позицию футбольного клуба Сочи", "check the current league position of Tottenham", ("сочи", "tottenham")),
        ("Балтика какая сейчас по счёту в таблице", "Brighton what's their current rank in the table", ("балтика", "brighton")),
        ("сколько очков у Спартака в чемпионате", "how many league points does Arsenal have"),
        ("покажи полную таблицу чемпионата", "show the full league standings"),
        ("на каком месте Зенит был в прошлом году", "where did Liverpool finish last year"),
        ("кто сейчас выше в таблице Динамо или Рубин", "who's higher in the table Chelsea or Fulham"),
        ("покажи место Сочи в лиге нет уже вижу не надо", "check Tottenham's league position never mind I can see it"),
        ("не проверяй место Балтики в таблице", "don't check Brighton's position in the table"),
    ),
    "club_next_match": (
        ("когда следующий матч Спартака", "when is Arsenal's next match", ("спартака", "arsenal")),
        ("во сколько играет Зенит в следующий раз", "what time does Liverpool play next", ("зенит", "liverpool")),
        ("скажи дату ближайшей игры Динамо", "tell me the date of Chelsea's next game", ("динамо", "chelsea")),
        ("проверь когда на поле выйдет Локомотив", "check when Everton is next on the field", ("локомотив", "everton")),
        ("у Рубина когда ближайшая встреча", "when is Fulham's upcoming fixture", ("рубина", "fulham")),
        ("покажи время начала следующего матча Краснодара", "show kickoff time for Newcastle's next match", ("краснодара", "newcastle")),
        ("хочу узнать когда снова играют футболисты Сочи", "I'd like to know when Tottenham plays again", ("сочи", "tottenham")),
        ("Балтика назови день и время следующей игры", "Brighton give me the day and time of their next game", ("балтика", "brighton")),
        ("с кем следующий матч у Спартака", "who is Arsenal up against next"),
        ("где пройдёт ближайшая игра Зенита", "where will Liverpool play next"),
        ("напомни за час до начала матча Динамо", "remind me an hour before Chelsea kicks off"),
        ("какой счёт был в последнем матче Сочи", "what was the score in Tottenham's last match"),
        ("когда следующая игра Рубина нет вопрос снимаю", "when's Fulham's next game actually forget I asked"),
        ("не ищи когда играет Локомотив", "don't look up when Everton plays"),
    ),
    "humidifier_target": (
        ("задай увлажнителю влажность 45 процентов", "set the humidifier target to 45 percent humidity", 45),
        ("хочу чтобы в комнате было 50 процентов влажности", "I'd like the room at 50 percent humidity", 50),
        ("пусть увлажнитель поддерживает влажность на уровне 55 процентов", "have the humidifier maintain 55 percent humidity", 55),
        ("на увлажнителе выставь цель 60 процентов", "set the goal on the humidifier to 60 percent", 60),
        ("доведи влажность воздуха до 40 процентов", "bring the humidity up to 40 percent", 40),
        ("сделай целевую влажность в комнате 48 процентов", "make the target room humidity 48 percent", 48),
        ("увлажняй воздух пока влажность не дойдёт до 52 процентов", "humidify the air until it reaches 52 percent humidity", 52),
        ("установи нужный уровень влажности 42 процента", "set my desired humidity level to 42 percent", 42),
        ("какая сейчас влажность в комнате", "what's the room humidity right now"),
        ("подними целевую влажность на 5 процентов", "increase the target humidity by 5 percent"),
        ("предупреди если влажность упадёт ниже 40 процентов", "warn me if humidity drops below 40 percent"),
        ("выставь влажность 50 процентов на ночь", "set humidity to 50 percent just for tonight"),
        ("задай влажность 55 процентов нет не нужно", "set humidity to 55 percent no never mind"),
        ("не меняй влажность на 45 процентов", "don't change the humidity to 45 percent"),
    ),
    "humidifier_output": (
        ("поставь мощность распыления на увлажнителе 60 процентов", "set the mist power on the humidifier to 60 percent", 60),
        ("сделай подачу тумана на 40 процентов мощности", "run the mist at 40 percent power", 40),
        ("выставь интенсивность пара у увлажнителя 55 процентов", "set the humidifier mist intensity to 55 percent", 55),
        ("распылитель увлажнителя на 50 процентов пожалуйста", "turn the humidifier sprayer to 50 percent please", 50),
        ("убавь подачу пара до 45 процентов", "reduce the mist output to 45 percent", 45),
        ("пусть увлажнитель распыляет на 52 процента от максимума", "let the humidifier spray at 52 percent of maximum", 52),
        ("задай мощность тумана 42 процента", "set the mist level to 42 percent", 42),
        ("увеличь силу распыления до 48 процентов", "raise the strength of the spray to 48 percent", 48),
        ("проверь мощность распыления увлажнителя", "check the humidifier mist output"),
        ("уменьши интенсивность тумана на 20 процентов", "reduce the mist intensity by 20 percent"),
        ("включи подсветку на увлажнителе", "turn on the light on the humidifier"),
        ("поставь таймер увлажнителя на 40 минут", "set the humidifier timer for 40 minutes"),
        ("измени подачу тумана на 60 процентов нет оставь как есть", "set mist output to 60 percent actually leave it as it is"),
        ("не снижай силу распыления до 40 процентов", "don't lower the mist power to 40 percent"),
    ),
    "seek_video_forward": (
        ("перемотай видео вперёд на 30 секунд", "skip the video forward 30 seconds", 30),
        ("пропусти следующие 15 секунд ролика", "skip the next 15 seconds of the clip", 15),
        ("промотай на 10 секунд дальше", "fast forward 10 seconds", 10),
        ("передвинь видео на 45 секунд вперёд", "move the video 45 seconds ahead", 45),
        ("хочу перескочить на 20 секунд вперёд в фильме", "I want to jump ahead 20 seconds in the movie", 20),
        ("давай пропустим 5 секунд этого видео", "let's skip 5 seconds of this video", 5),
        ("прокрути ролик на 12 секунд вперёд пожалуйста", "go 12 seconds forward in the clip please", 12),
        ("в плеере сдвинь позицию на 25 секунд дальше", "advance the player by 25 seconds", 25),
        ("перейди на отметку 30 секунд от начала фильма", "go to the 30 second mark from the start of the movie"),
        ("вырежи следующие 15 секунд видео", "cut out the next 15 seconds of the video"),
        ("включи следующий ролик", "play the next video"),
        ("перемотай до конца видео", "fast forward to the end of the video"),
        ("пропусти 10 секунд ролика хотя нет досмотрю", "skip 10 seconds of the clip actually I'll watch it"),
        ("не перематывай видео вперёд на 20 секунд", "don't skip the video ahead 20 seconds"),
    ),
    "seek_video_backward": (
        ("отмотай видео назад на 15 секунд", "rewind the video by 15 seconds", 15),
        ("верни на 30 секунд назад я пропустил", "go back 30 seconds I missed that", 30),
        ("перемести ползунок видео на 45 секунд назад", "move the video slider back 45 seconds", 45),
        ("покажи ещё раз последние 10 секунд ролика", "replay the last 10 seconds of the clip", 10),
        ("в фильме прыгни на 5 секунд назад", "jump back 5 seconds in the movie", 5),
        ("открути ролик на 20 секунд назад", "rewind the clip 20 seconds", 20),
        ("хочу вернуться на 25 секунд раньше в видео", "take me 25 seconds earlier in the video", 25),
        ("в плеере перемотай на 12 секунд назад пожалуйста", "seek back 12 seconds in the player please", 12),
        ("верни видео в самое начало", "take the video back to the beginning"),
        ("поставь предыдущий ролик", "play the previous clip"),
        ("сохрани последние 15 секунд видео", "save the last 15 seconds of video"),
        ("зацикли последние 10 секунд ролика", "loop the last 10 seconds of the clip"),
        ("верни на 5 секунд назад нет отбой", "go back 5 seconds no cancel that"),
        ("не отматывай фильм на 30 секунд назад", "don't rewind the movie 30 seconds"),
    ),
    "print_color_copies": (
        ("распечатай 3 цветные копии файла План", "print 3 color copies of Plan", ("план", "plan"), 3),
        ("документ Афиша выведи на печать в цвете 5 экземпляров", "send Poster to the printer in color 5 copies", ("афиша", "poster"), 5),
        ("хочу 2 экземпляра Сметы в цвете", "I need 2 copies of Estimate in color", ("сметы", "estimate"), 2),
        ("напечатай файл Меню в цвете 8 раз", "print the Menu file in color 8 times", ("меню", "menu"), 8),
        ("мне нужны цветные распечатки Схемы 4 штуки", "I need color printouts of Diagram 4 of them", ("схемы", "diagram"), 4),
        ("пошли на цветную печать 6 копий документа Карта", "send 6 copies of Map for color printing", ("карта", "map"), 6),
        ("сделай 10 полноцветных копий Отчёта на принтере", "make 10 full color copies of Report on the printer", ("отчета", "report"), 10),
        ("Буклет печатаем в цвете в количестве 7 штук", "print Brochure in color I need 7 copies", ("буклет", "brochure"), 7),
        ("покажи предварительный просмотр цветной печати документа План", "show me a color print preview of Plan"),
        ("сколько стоит цветная печать 5 экземпляров Афиши", "how much would it cost to print 5 copies of Poster in color"),
        ("распечатай в цвете только страницу 3 из файла Карта", "print only page 3 of Map in color"),
        ("отмени цветную печать 2 копий файла Смета", "cancel the color print job for 2 copies of Estimate"),
        ("распечатай 8 копий Меню в цвете стой передумал", "print 8 copies of Menu in color wait I changed my mind"),
        ("не печатай 4 цветных экземпляра Схемы", "don't print 4 color copies of Diagram"),
    ),
    "print_monochrome_copies": (
        ("напечатай 2 чёрно белых экземпляра Плана", "print 2 black and white copies of Plan", ("плана", "plan"), 2),
        ("сделай на принтере 4 копии Афиши без цвета", "make 4 copies of Poster on the printer without color", ("афиши", "poster"), 4),
        ("файл Карта отправь на монохромную печать 3 раза", "send Map to print in monochrome 3 times", ("карта", "map"), 3),
        ("хочу 7 чёрно белых распечаток документа Отчёт", "I'd like 7 black and white printouts of Report", ("отчет", "report"), 7),
        ("распечатай Буклет в оттенках серого 5 копий", "print Brochure in grayscale 5 copies", ("буклет", "brochure"), 5),
        ("на печать 10 экземпляров файла Меню только чёрной краской", "print 10 copies of Menu using black ink only", ("меню", "menu"), 10),
        ("печатаем Смету без цвета в количестве 6 штук", "print Estimate without color I need 6 copies", ("смету", "estimate"), 6),
        ("сделай мне чёрно белую печать Схемы в 8 экземплярах", "make me 8 monochrome prints of Diagram", ("схемы", "diagram"), 8),
        ("переведи документ План в чёрно белый формат", "convert the Plan document to black and white"),
        ("сколько листов уйдёт на 7 копий Отчёта без цвета", "how many sheets for 7 copies of Report in monochrome"),
        ("сделай чёрно белую печать режимом по умолчанию", "make black and white printing the default"),
        ("покажи очередь печати для файла Меню", "show the print queue for Menu"),
        ("выведи 3 копии Карты на печать без цвета нет отмени", "print 3 copies of Map without color actually cancel that"),
        ("не печатай 5 чёрно белых копий Буклета", "don't print 5 black and white copies of Brochure"),
    ),
    "member_posting": (
        ("разреши участникам чата Поход писать сообщения", "allow members of Hiking to send messages", ("поход", "hiking"), True),
        ("запрети обычным участникам группы Дом отправлять сообщения", "stop regular members of Home from posting messages", ("дом", "home"), False),
        ("пусть в чате Соседи писать могут все участники", "let everyone in Neighbors post in the chat", ("соседи", "neighbors"), True),
        ("в группе Работа оставь право писать только администраторам", "only let admins post in Work", ("работа", "work"), False),
        ("открой для всех участников отправку сообщений в группе Джаз", "enable posting for all members in Jazz", ("джаз", "jazz"), True),
        ("закрой возможность писать в чате Клуб для обычных участников", "disable messaging for regular members in Club", ("клуб", "club"), False),
        ("дай участникам группы Театр право отправлять сообщения", "give members of Theater permission to post messages", ("театр", "theater"), True),
        ("отними у участников чата Спорт право писать", "take away the right to post from members of Sports", ("спорт", "sports"), False),
        ("отправь сообщение в группу Дом", "send a message to the Home group"),
        ("кто может писать в чате Работа", "who can post in the Work chat"),
        ("разреши в группе Театр отправлять только фотографии", "let Theater members send only photos"),
        ("выключи уведомления о сообщениях чата Соседи", "mute message notifications from Neighbors"),
        ("запрети участникам группы Клуб писать погоди оставь как было", "stop Club members posting wait leave things as they were"),
        ("не разрешай участникам чата Поход отправлять сообщения", "don't let Hiking members send messages"),
    ),
    "member_invites": (
        ("разреши участникам чата Дом добавлять новых людей", "let members of Home add new people", ("дом", "home"), True),
        ("запрети приглашения от обычных участников группы Джаз", "block invitations from regular members of Jazz", ("джаз", "jazz"), False),
        ("пусть все участники чата Поход приглашают друзей", "let all Hiking chat members invite friends", ("поход", "hiking"), True),
        ("в группе Театр приглашать могут только администраторы", "only admins should be allowed to invite people to Theater", ("театр", "theater"), False),
        ("открой участникам группы Работа возможность добавлять людей", "enable members of Work to add people", ("работа", "work"), True),
        ("выключи для участников чата Спорт право приглашать других", "turn off the invite permission for Sports chat members", ("спорт", "sports"), False),
        ("дай всем участникам группы Клуб право приглашать новичков", "grant all Club members permission to invite newcomers", ("клуб", "club"), True),
        ("убери у обычных участников чата Соседи возможность добавлять людей", "remove the option to add people for regular members of Neighbors", ("соседи", "neighbors"), False),
        ("пригласи Ивана в чат Работа", "invite Ivan to the Work chat"),
        ("пришли ссылку для приглашения в группу Поход", "send me an invite link for Hiking"),
        ("проверь кто может добавлять людей в чат Джаз", "check who can add people to Jazz"),
        ("удали приглашение в группу Соседи", "delete the invitation to Neighbors"),
        ("разреши участникам чата Дом приглашать друзей нет забудь", "let Home members invite friends no forget it"),
        ("не запрещай приглашения от участников группы Театр", "don't block Theater members from sending invitations"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel21/menus-v1")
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
