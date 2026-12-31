"""Paired RU/EN requests held out from experiment 30 development."""
import random

from benchmarks.catalog30 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "inflate_air_mattress": (
        ("накачай надувной матрас", "inflate the air mattress"),
        ("наполняй матрас воздухом до конца", "fill the mattress all the way with air"),
        ("включи насос на надув матраса", "start the pump to blow up the mattress"),
        ("надуть бы матрас к приезду гостей", "let's blow up the air bed for our guests"),
        ("матрас надуй полностью", "pump the air mattress up all the way"),
        ("запусти полную накачку матраса", "start a full inflation cycle on the mattress"),
        ("пора спать надувай матрас", "it's bedtime inflate the air bed"),
        ("накачай матрас встроенным насосом", "blow up the mattress with its built in pump"),
        ("накачай матрас только наполовину", "inflate the mattress only halfway"),
        ("проверь давление в надувном матрасе", "check the pressure in the air mattress"),
        ("надуй круг для плавания", "blow up the swim ring"),
        ("останови насос пока матрас надувается", "stop the pump while the mattress is inflating"),
        ("надуй матрас хотя нет погоди", "inflate the mattress actually hold on"),
        ("не накачивай матрас для гостей", "don't blow up the guest mattress"),
    ),
    "deflate_air_mattress": (
        ("сдуй надувной матрас", "deflate the air mattress"),
        ("выпусти из матраса весь воздух", "let all the air out of the mattress"),
        ("откачай воздух из матраса насосом", "pump the air out of the mattress"),
        ("пора убирать матрас сдувай его", "time to pack up the air bed let it down"),
        ("запусти режим сдувания матраса", "start deflation mode on the air mattress"),
        ("спусти матрас до конца", "let the mattress down all the way"),
        ("включи насос чтобы сдуть матрас", "switch on the pump to deflate the air bed"),
        ("гости уехали сдуй матрас полностью", "our guests have left fully deflate the mattress"),
        ("выпусти немного воздуха из матраса", "let a little air out of the mattress"),
        ("проверь не сдувается ли матрас", "check if the air mattress is losing air"),
        ("выключи насос на матрасе", "turn off the mattress pump"),
        ("спусти воздух из надувного бассейна", "deflate the inflatable pool"),
        ("сдуй матрас нет оставь его", "let the air out of the mattress no leave it"),
        ("не спускай воздух из матраса", "don't let the air out of the mattress"),
    ),
    "open_poll": (
        ("открой голосование в этом опросе", "open this poll for voting"),
        ("запускай опрос прямо сейчас", "launch the poll right now"),
        ("начни принимать голоса участников", "start accepting votes from participants"),
        ("давай откроем опрос для зрителей", "let's open the poll to the audience"),
        ("разреши голосовать в текущем опросе", "enable voting in the current poll"),
        ("вопрос на экране начинай голосование", "the question is on screen start the vote"),
        ("запусти сбор ответов на опрос", "start collecting responses to the poll"),
        ("пусть зрители уже голосуют", "let the viewers vote now"),
        ("создай новый опрос для зрителей", "create a new audience poll"),
        ("открой настройки голосования", "open the voting settings"),
        ("запланируй начало опроса на вечер", "schedule the poll to start this evening"),
        ("разреши выбирать несколько вариантов в опросе", "allow multiple choices in the poll"),
        ("начни голосование стой ещё рано", "start voting wait it's too early"),
        ("не запускай опрос", "don't launch the poll"),
    ),
    "close_poll": (
        ("закрой голосование в опросе", "close voting in the poll"),
        ("перестань принимать голоса", "stop accepting votes"),
        ("заверши текущий опрос", "end the current poll"),
        ("время вышло заканчивай голосование", "time's up end the vote"),
        ("хватит собирать ответы закрой опрос", "stop collecting responses close the poll"),
        ("голосование окончено закрой опрос", "no more votes please end the poll"),
        ("отключи возможность голосовать в этом опросе", "disable voting in this poll"),
        ("все ответили пора закончить опрос", "everyone has answered let's wrap up the poll"),
        ("покажи итоги голосования", "show the voting results"),
        ("удали законченный опрос", "delete the closed poll"),
        ("сколько осталось до конца голосования", "how long until voting closes"),
        ("скрой окно опроса", "hide the poll window"),
        ("закрой опрос нет ещё подождём", "close the poll no let's wait a bit longer"),
        ("не завершай голосование", "don't end the vote"),
    ),
    "planet_moon_count": (
        ("сколько спутников у Марса", "how many moons does Mars have", ("марса", "mars")),
        ("назови число естественных спутников Юпитера", "give me the number of natural satellites of Jupiter", ("юпитера", "jupiter")),
        ("у Земли сколько лун", "how many moons has Earth got", ("земли", "earth")),
        ("посмотри сколько лун у Сатурна", "check how many moons Saturn has", ("сатурна", "saturn")),
        ("сколько естественных спутников обращается вокруг Нептуна", "how many natural satellites orbit Neptune", ("нептуна", "neptune")),
        ("скажи сколько у Венеры спутников", "tell me how many moons Venus has", ("венеры", "venus")),
        ("мне нужно количество спутников Урана", "I need the moon count for Uranus", ("урана", "uranus")),
        ("сколько всего лун у планеты Меркурий", "how many moons in total does the planet Mercury have", ("меркурий", "mercury")),
        ("как называются спутники Марса", "what are the names of the moons of Mars"),
        ("какой спутник Юпитера самый крупный", "which moon of Jupiter is the largest"),
        ("сколько искусственных спутников у Земли", "how many artificial satellites orbit Earth"),
        ("сколько колец у Сатурна", "how many rings does Saturn have"),
        ("сколько лун у Нептуна а нет забудь", "how many moons does Neptune have actually forget it"),
        ("не ищи число спутников Урана", "don't look up the moon count for Uranus"),
    ),
    "planet_orbital_period": (
        ("сколько длится год на Венере", "how long is a year on Venus", ("венере", "venus")),
        ("за сколько дней Меркурий облетает Солнце", "how many days does Mercury take to go around the Sun", ("меркурий", "mercury")),
        ("назови период обращения Юпитера вокруг Солнца", "tell me the orbital period of Jupiter around the Sun", ("юпитера", "jupiter")),
        ("за какое время Земля обходит Солнце по орбите", "how long does Earth take to orbit the Sun", ("земля", "earth")),
        ("узнай продолжительность года на Нептуне", "look up the length of a year on Neptune", ("нептуне", "neptune")),
        ("сколько времени уходит у Марса на оборот вокруг Солнца", "how long does it take Mars to circle the Sun", ("марса", "mars")),
        ("какой у Сатурна орбитальный период", "what's the orbital period of Saturn", ("сатурна", "saturn")),
        ("за сколько лет Уран делает оборот вокруг Солнца", "how many years does Uranus need to complete one orbit around the Sun", ("уран", "uranus")),
        ("сколько длятся сутки на Марсе", "how long is a day on Mars"),
        ("какая скорость у Земли на орбите", "what's the orbital speed of Earth"),
        ("на каком расстоянии от Солнца находится Венера", "how far is Venus from the Sun"),
        ("за сколько времени Луна облетает Землю", "how long does the Moon take to orbit Earth"),
        ("узнай сколько длится год на Уране нет отбой", "look up the length of a year on Uranus no cancel that"),
        ("не говори сколько длится год на Юпитере", "don't tell me how long a year on Jupiter is"),
    ),
    "tree_leaf_photo": (
        ("покажи фото листьев клёна", "show me a photo of maple leaves", ("клена", "maple")),
        ("найди снимок дубового листа", "find a picture of an oak leaf", ("дубового", "oak")),
        ("хочу увидеть на фото как выглядят листья берёзы", "I'd like to see what birch leaves look like in a photo", ("березы", "birch")),
        ("покажи мне фотографию листа осины", "show me a photograph of an aspen leaf", ("осины", "aspen")),
        ("дай картинку с листьями ивы", "get me a picture of willow leaves", ("ивы", "willow")),
        ("на фото покажи листву бука", "show me beech foliage in a photo", ("бука", "beech")),
        ("мне нужна фотография листьев тополя", "I need a photo of poplar leaves", ("тополя", "poplar")),
        ("как выглядит лист вяза покажи снимок", "what does an elm leaf look like show me a photo", ("вяза", "elm")),
        ("покажи цветы клёна на фото", "show me a photo of maple flowers"),
        ("определи дерево по фотографии листа", "identify the tree from this photo of a leaf"),
        ("когда берёза сбрасывает листья", "when does a birch shed its leaves"),
        ("нарисуй контур дубового листа", "draw the outline of an oak leaf"),
        ("покажи листья вяза на фото нет не надо", "show me a photo of elm leaves no never mind"),
        ("не ищи фото листьев ивы", "don't look for a photo of willow leaves"),
    ),
    "tree_bark_photo": (
        ("найди фото коры берёзы", "find a photo of birch bark", ("березы", "birch")),
        ("покажи как выглядит на снимке кора дуба", "show me what oak bark looks like in a photo", ("дуба", "oak")),
        ("можно фотографию коры бука", "can I see a photograph of beech bark", ("бука", "beech")),
        ("хочу посмотреть на кору клёна покажи фото", "I'd like to see maple bark show me a picture", ("клена", "maple")),
        ("подбери снимок коры вяза", "get me a picture of elm bark", ("вяза", "elm")),
        ("мне бы фото осиновой коры", "I'd like a photo of aspen bark", ("осиновой", "aspen")),
        ("покажи на фотографии кору ивы", "show me willow bark in a photograph", ("ивы", "willow")),
        ("какая у тополя кора покажи картинку", "what does poplar bark look like show me a picture", ("тополя", "poplar")),
        ("какой толщины кора дуба", "how thick is oak bark"),
        ("покажи фото среза ствола клёна", "show me a photo of a maple trunk in cross section"),
        ("расскажи зачем берёзе белая кора", "explain why birch bark is white"),
        ("определи породу дерева по фото коры", "identify the kind of tree from a photo of its bark"),
        ("найди фото коры тополя стой отмена", "find a photo of poplar bark wait cancel that"),
        ("не показывай снимок коры бука", "don't show a picture of beech bark"),
    ),
    "paintbrush_diameter": (
        ("поставь диаметр кисти 12 пикселей", "set the brush diameter to 12 pixels", 12),
        ("выбери размер кисточки 30 пикселей", "choose a brush size of 30 pixels", 30),
        ("сделай кисть потоньше до 5 пикселей", "make the brush thinner down to 5 pixels", 5),
        ("буду рисовать кистью шириной 40 пикселей", "let me paint with a brush 40 pixels wide", 40),
        ("для текущей кисти задай диаметр 18 пикселей", "give the current brush a diameter of 18 pixels", 18),
        ("увеличь размер кисти до 65 пикселей", "increase the brush size to 65 pixels", 65),
        ("нужна кисточка толщиной в 8 пикселей", "I need a paintbrush 8 pixels across", 8),
        ("в настройках кисти выставь размер 20 пикселей", "put the size at 20 pixels in the brush settings", 20),
        ("скажи какой сейчас диаметр кисти", "tell me the current brush diameter"),
        ("увеличь размер кисти на 5 пикселей", "increase the brush size by 5 pixels"),
        ("сделай ластик шириной 12 пикселей", "make the eraser 12 pixels wide"),
        ("поставь интервал между отпечатками кисти 8 пикселей", "set the brush spacing to 8 pixels"),
        ("кисть на 30 пикселей нет оставь как есть", "set the brush to 30 pixels no leave it as it is"),
        ("не меняй диаметр кисти на 40 пикселей", "don't change the brush diameter to 40 pixels"),
    ),
    "paintbrush_opacity": (
        ("поставь непрозрачность кисти на 60 процентов", "set the brush opacity to 60 percent", 60),
        ("сделай кисточку непрозрачной на 85 процентов", "make the paintbrush 85 percent opaque", 85),
        ("для текущей кисти выставь непрозрачность 30 процентов", "give the current brush an opacity of 30 percent", 30),
        ("подними непрозрачность кисти до 95 процентов", "raise the paintbrush opacity to 95 percent", 95),
        ("хочу рисовать кистью с непрозрачностью 70 процентов", "I want to paint with the brush at 70 percent opacity", 70),
        ("убавь непрозрачность кисточки до 45 процентов", "turn the brush opacity down to 45 percent", 45),
        ("нужна кисть на 50 процентов непрозрачная", "I need the brush to be 50 percent opaque", 50),
        ("в настройках кисти задай непрозрачность 75 процентов", "put opacity at 75 percent in the brush settings", 75),
        ("проверь непрозрачность текущей кисти", "check the opacity of the current brush"),
        ("сделай жёсткость кисти 60 процентов", "set the brush hardness to 60 percent"),
        ("снизь непрозрачность кисточки на 10 процентов", "reduce the brush opacity by 10 percent"),
        ("поставь непрозрачность слоя на 50 процентов", "set the layer opacity to 50 percent"),
        ("непрозрачность кисти 85 процентов хотя нет забудь", "brush opacity to 85 percent actually forget it"),
        ("не ставь непрозрачность кисти на 95 процентов", "don't set brush opacity to 95 percent"),
    ),
    "log_first_lines": (
        ("покажи первые 10 строк журнала событий", "show the first 10 lines of the event log", 10),
        ("выведи 25 строк от начала лога", "display 25 lines from the start of the log", 25),
        ("дай первые 5 записей журнала", "give me the first 5 entries in the log", 5),
        ("хочу увидеть начало лога первые 30 строк", "I want to see the beginning of the log the first 30 lines", 30),
        ("открой для просмотра верхние 15 строк лога", "pull up the top 15 lines of the log", 15),
        ("что в первых 8 строках журнала событий", "what's in the first 8 lines of the event log", 8),
        ("из журнала выведи на экран 20 строк с самого начала", "put 20 lines from the very start of the log on screen", 20),
        ("мне нужны начальные 50 строк журнала", "I need the first 50 lines of the log", 50),
        ("удали первые 10 строк лога", "delete the first 10 lines of the log"),
        ("покажи строку номер 25 в журнале", "show line number 25 of the log"),
        ("найди первые 5 ошибок в журнале", "find the first 5 errors in the log"),
        ("скопируй первые 30 строк журнала в буфер", "copy the first 30 lines of the log to the clipboard"),
        ("выведи первые 8 строк лога погоди отмена", "display the first 8 log lines wait cancel that"),
        ("не показывай первые 20 строк журнала", "don't show the first 20 lines of the log"),
    ),
    "log_last_lines": (
        ("покажи последние 25 строк лога", "show the last 25 lines of the log", 25),
        ("выведи 10 строк с конца журнала событий", "display 10 lines from the end of the event log", 10),
        ("что в последних 30 строках журнала", "what's in the last 30 lines of the log", 30),
        ("дай мне 8 последних записей лога", "give me the last 8 log entries", 8),
        ("открой конец журнала последние 50 строк", "bring up the end of the log the final 50 lines", 50),
        ("мне нужно посмотреть нижние 5 строк лога", "I need to see the bottom 5 lines of the log", 5),
        ("выведи на экран последние 20 строк лога", "display the final 20 lines of the log", 20),
        ("хочу увидеть последние 15 строк журнала событий", "I'd like to see the last 15 lines of the event log", 15),
        ("сохрани последние 10 строк журнала в файл", "save the last 10 log lines to a file"),
        ("покажи события в журнале за последние 20 минут", "show log events from the last 20 minutes"),
        ("выведи последние 5 предупреждений из лога", "display the last 5 warnings from the log"),
        ("добавь строку в конец журнала", "append a line to the log"),
        ("покажи последние 25 строк лога нет отбой", "show the last 25 lines of the log no cancel that"),
        ("не выводи последние 8 строк журнала", "don't display the final 8 lines of the log"),
    ),
    "pan_track_left": (
        ("поставь панораму гитары на 30 процентов влево", "pan the guitar 30 percent to the left", ("гитары", "guitar"), 30),
        ("пусть скрипка звучит на 45 процентов левее центра", "place the violin 45 percent left of center", ("скрипка", "violin"), 45),
        ("на микшере выставь флейту на 20 процентов влево", "set the flute to 20 percent left in the mixer", ("флейту", "flute"), 20),
        ("вокал в панораме на 10 процентов влево пожалуйста", "set the vocal pan to 10 percent left please", ("вокал", "vocal"), 10),
        ("дорожку пианино помести на 55 процентов левее центра", "position the piano track 55 percent left of center", ("пианино", "piano"), 55),
        ("для саксофона задай левую панораму в 35 процентов", "give the saxophone a left pan of 35 percent", ("саксофона", "saxophone"), 35),
        ("хочу слышать бубен на 80 процентов слева", "I want the tambourine panned 80 percent left", ("бубен", "tambourine"), 80),
        ("панораму дорожки орган выставь на 65 процентов влево", "set the pan on the organ track to 65 percent left", ("орган", "organ"), 65),
        ("сделай гитару тише на 30 процентов", "turn the guitar down by 30 percent"),
        ("покажи панораму скрипки", "show the pan setting for the violin"),
        ("в левом канале убери вокал", "remove the vocal from the left channel"),
        ("расширь стереобазу пианино на 20 процентов", "increase the stereo width of the piano by 20 percent"),
        ("поставь флейту на 45 процентов влево нет оставь как есть", "pan the flute 45 percent left no leave it as it is"),
        ("не ставь орган на 55 процентов влево", "don't pan the organ 55 percent left"),
    ),
    "pan_track_right": (
        ("панораму скрипки выставь на 35 процентов вправо", "set the violin pan to 35 percent right", ("скрипки", "violin"), 35),
        ("поставь гитару на 65 процентов правее центра", "place the guitar 65 percent right of center", ("гитару", "guitar"), 65),
        ("хочу чтобы флейта звучала на 55 процентов справа", "I want the flute panned 55 percent right", ("флейта", "flute"), 55),
        ("настрой панораму пианино на 20 процентов вправо", "pan the piano 20 percent to the right", ("пианино", "piano"), 20),
        ("на микшере поставь бубен на 80 процентов вправо", "set the tambourine to 80 percent right on the mixer", ("бубен", "tambourine"), 80),
        ("для дорожки вокала сделай панораму на 10 процентов вправо", "give the vocal track a pan of 10 percent right", ("вокала", "vocal"), 10),
        ("пусть саксофон будет на 30 процентов правее центра", "put the saxophone 30 percent right of center", ("саксофон", "saxophone"), 30),
        ("орган в панораме на 45 процентов вправо", "set the pan for the organ to 45 percent right", ("орган", "organ"), 45),
        ("какая сейчас панорама у гитары", "what's the current pan setting for the guitar"),
        ("сдвинь дорожку скрипки вправо на 30 миллисекунд", "move the violin track to the right by 30 milliseconds"),
        ("убавь громкость правого канала на 20 процентов", "reduce the volume of the right channel by 20 percent"),
        ("верни панораму флейты в центр", "pan the flute back to the center"),
        ("выставь вокал на 10 процентов вправо стой не надо", "pan the vocal 10 percent right wait never mind"),
        ("не ставь панораму пианино на 80 процентов вправо", "don't set the piano pan to 80 percent right"),
    ),
    "chart_category_labels": (
        ("покажи названия категорий на диаграмме Расходы", "show the category names on the Expenses chart", ("расходы", "expenses"), True),
        ("убери подписи категорий с диаграммы Продажи", "remove the category labels from the Sales chart", ("продажи", "sales"), False),
        ("на круговой диаграмме Трафик подпиши секторы по категориям", "label the slices of the Traffic pie chart by category", ("трафик", "traffic"), True),
        ("скрой названия категорий на графике Бюджет", "hide the category names on the Budget chart", ("бюджет", "budget"), False),
        ("включи подписи с названиями категорий для диаграммы Заказы", "turn on category name labels for the Orders chart", ("заказы", "orders"), True),
        ("хочу видеть диаграмму Доходы без названий категорий", "I want the Income chart without category names", ("доходы", "income"), False),
        ("верни на диаграмму Запасы названия категорий", "bring back the category names on the Inventory chart", ("запасы", "inventory"), True),
        ("для круговой диаграммы Экспорт отключи подписи категорий", "disable category labels for the Exports pie chart", ("экспорт", "exports"), False),
        ("поменяй названия категорий на диаграмме Расходы", "rename the categories on the Expenses chart"),
        ("покажи легенду диаграммы Доходы", "show the legend for the Income chart"),
        ("увеличь размер подписей категорий на диаграмме Трафик", "enlarge the category labels on the Traffic chart"),
        ("сколько категорий в диаграмме Бюджет", "how many categories are in the Budget chart"),
        ("скрой названия категорий на диаграмме Запасы нет оставь", "hide category names on the Inventory chart no leave them there"),
        ("не включай подписи категорий на диаграмме Продажи", "don't turn on category labels on the Sales chart"),
    ),
    "chart_percentage_labels": (
        ("включи отображение процентов на диаграмме Продажи", "enable percentages on the Sales chart", ("продажи", "sales"), True),
        ("скрой проценты на круговой диаграмме Трафик", "hide percentages on the Traffic pie chart", ("трафик", "traffic"), False),
        ("подпиши доли в процентах на диаграмме Доходы", "label the shares as percentages on the Income chart", ("доходы", "income"), True),
        ("убери с диаграммы Заказы подписи с процентами", "take the percentage labels off the Orders chart", ("заказы", "orders"), False),
        ("на диаграмме Экспорт покажи проценты для каждого сектора", "show percentages for each slice on the Exports chart", ("экспорт", "exports"), True),
        ("давай диаграмму Расходы без процентов", "let's have the Expenses chart without percentages", ("расходы", "expenses"), False),
        ("верни процентные подписи на график Бюджет", "restore the percentage labels on the Budget chart", ("бюджет", "budget"), True),
        ("отключи показ процентов для диаграммы Запасы", "turn off percentages for the Inventory chart", ("запасы", "inventory"), False),
        ("округли проценты на диаграмме Продажи", "round the percentages on the Sales chart"),
        ("покажи абсолютные значения на диаграмме Доходы", "show absolute values on the Income chart"),
        ("какой процент у самого большого сектора диаграммы Заказы", "what percentage is the biggest slice of the Orders chart"),
        ("сделай проценты на диаграмме Экспорт красными", "make the percentages on the Exports chart red"),
        ("включи проценты на диаграмме Расходы хотя нет отмена", "show percentages on the Expenses chart actually cancel that"),
        ("не убирай проценты с диаграммы Бюджет", "don't remove percentages from the Budget chart"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel30/menus-v1")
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
