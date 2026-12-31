"""Paired RU/EN requests held out from experiment 32 development."""
import random

from benchmarks.catalog32 import catalog


# Eight calls, four unsupported requests, one withdrawal and one prohibition.
# String arguments are localized verbatim spans. Both languages share the
# integer and boolean values as well as the menu and row ordering.
_QUERIES = {
    "drop_anchor": (
        ("брось якорь", "drop anchor"),
        ("опусти якорь лодки на дно", "lower the boat's anchor to the bottom"),
        ("давай встанем здесь на якорь", "let's anchor here"),
        ("отдай якорь", "let go the anchor"),
        ("здесь хорошее место для стоянки спускай якорь", "this is a good spot to stop drop the anchor"),
        ("поставь яхту на якорь", "bring the yacht to anchor"),
        ("запусти лебёдку на спуск якоря", "use the windlass to lower the anchor"),
        ("хочу встать на якорь прямо тут", "I'd like to drop anchor right here"),
        ("проверь хорошо ли держит якорь", "check if the anchor is holding"),
        ("включи сигнализацию дрейфа на якоре", "turn on the anchor drag alarm"),
        ("вытрави ещё 5 метров якорной цепи", "let out another 5 meters of anchor chain"),
        ("опусти трап за борт", "lower the boarding ladder over the side"),
        ("брось якорь стой тут слишком глубоко", "drop anchor wait it's too deep here"),
        ("не опускай якорь в этой бухте", "don't lower the anchor in this bay"),
    ),
    "weigh_anchor": (
        ("подними якорь", "raise the anchor"),
        ("пора сниматься с якоря", "time to weigh anchor"),
        ("вытащи якорь из воды", "pull the anchor out of the water"),
        ("подними якорь лодки до конца", "bring the boat's anchor all the way up"),
        ("снимай яхту с якоря", "weigh anchor on the yacht"),
        ("включи лебёдку на подъём якоря", "use the windlass to haul up the anchor"),
        ("отходим выбирай якорь", "we're leaving haul in the anchor"),
        ("давай поднимем якорь на борт", "let's get the anchor back on board"),
        ("якорь уже поднят", "is the anchor up yet"),
        ("останови подъём якоря", "stop raising the anchor"),
        ("подтяни якорную цепь на 2 метра", "haul in 2 meters of anchor chain"),
        ("подними парус на яхте", "raise the sail on the yacht"),
        ("снимайся с якоря нет ещё постоим тут", "weigh anchor no let's stay here a little longer"),
        ("пока не поднимай якорь", "don't haul up the anchor yet"),
    ),
    "crossword_reveal_letter": (
        ("открой букву в этой клетке кроссворда", "reveal the letter in this crossword square"),
        ("какая буква здесь должна стоять в кроссворде", "what letter goes here in the crossword"),
        ("подскажи букву под курсором", "give me just the letter under the cursor"),
        ("впиши правильную букву в выделенную клеточку", "fill the highlighted square with the correct letter"),
        ("я застрял в кроссворде покажи тут букву", "I'm stuck on the crossword show me the letter here"),
        ("раскрой только эту клетку кроссворда", "uncover just this cell of the crossword"),
        ("мне бы подсказку на одну букву в этой клетке", "can I get a single letter hint for this square"),
        ("покажи что за буква в выбранной клетке", "show me which letter belongs in the selected square"),
        ("проверь правильно ли я вписал эту букву в кроссворд", "check if I put the right letter in this crossword square"),
        ("сотри букву под курсором в кроссворде", "erase the crossword letter under the cursor"),
        ("открой все гласные в кроссворде", "reveal all the vowels in the crossword"),
        ("впиши букву к в выбранную клетку", "put the letter k in the selected square"),
        ("подскажи букву в этой клетке погоди я сам", "tell me the letter in this square wait I'll get it"),
        ("не открывай букву в выделенной клетке кроссворда", "don't reveal the letter in the highlighted crossword square"),
    ),
    "crossword_reveal_word": (
        ("покажи целиком это слово в кроссворде", "show me this whole word in the crossword"),
        ("открой ответ на текущий вопрос кроссворда", "reveal the answer to the current crossword clue"),
        ("заполни за меня выделенное слово", "fill in the selected word for me"),
        ("сдаюсь подскажи всё слово в кроссворде", "I give up tell me the whole crossword answer"),
        ("что за слово тут загадано в кроссворде", "what's the word for this crossword clue"),
        ("раскрой все буквы выбранного слова", "uncover every letter of the selected word"),
        ("в кроссворде впиши правильный ответ целиком", "fill in the full correct answer in the crossword"),
        ("можно узнать всё выделенное слово в кроссворде", "can I see the complete highlighted entry in the crossword"),
        ("проверь целиком это слово в кроссворде", "check this whole word in the crossword"),
        ("реши за меня весь кроссворд", "solve the entire crossword for me"),
        ("прочитай вопрос к выделенному слову кроссворда", "read the clue for the selected crossword entry"),
        ("сколько букв в этом слове кроссворда", "how many letters are in this crossword answer"),
        ("открой слово целиком нет я ещё подумаю", "reveal the whole word no let me think some more"),
        ("только не подсказывай всё слово в кроссворде", "please don't give away the whole crossword answer"),
    ),
    "language_family": (
        ("к какой языковой семье относится финский", "what language family does Finnish belong to", ("финский", "finnish")),
        ("назови языковую семью турецкого языка", "tell me the language family of Turkish", ("турецкого", "turkish")),
        ("иврит это какая языковая семья", "which language family is Hebrew in", ("иврит", "hebrew")),
        ("уточни в какую семью входит язык хинди", "check which family the Hindi language belongs to", ("хинди", "hindi")),
        ("скажи из какой семьи тайский язык", "what language family is Thai in", ("тайский", "thai")),
        ("к какой семье языков причисляют грузинский", "which family of languages is Georgian part of", ("грузинский", "georgian")),
        ("узнай из какой языковой семьи суахили", "find out which language family Swahili comes from", ("суахили", "swahili")),
        ("скажи к какой семье принадлежит армянский язык", "can you tell me what family Armenian belongs to", ("армянский", "armenian")),
        ("перечисли языки уральской семьи", "list the languages in the Uralic family"),
        ("сколько человек говорит на турецком", "how many people speak Turkish"),
        ("назови ближайший к финскому язык", "name the language most closely related to Finnish"),
        ("где говорят на суахили", "where is Swahili spoken"),
        ("назови языковую семью хинди ой нет отбой", "tell me the language family of Hindi oh wait never mind"),
        ("не ищи к какой семье относится армянский", "don't look up which family Armenian belongs to"),
    ),
    "language_script": (
        ("какая письменность у грузинского языка", "what writing system does Georgian use", ("грузинского", "georgian")),
        ("каким алфавитом пользуются когда пишут на турецком", "which alphabet do people use to write Turkish", ("турецком", "turkish")),
        ("подскажи каким письмом записывают хинди", "tell me what script Hindi is written in", ("хинди", "hindi")),
        ("выясни какой алфавит у финского", "find out which alphabet Finnish uses", ("финского", "finnish")),
        ("каким алфавитом пишут на суахили", "which alphabet is Swahili written in", ("суахили", "swahili")),
        ("на иврите пишут каким алфавитом", "what alphabet is used to write Hebrew", ("иврите", "hebrew")),
        ("как называется письменность тайского языка", "what's the name of the script used for Thai", ("тайского", "thai")),
        ("хочу узнать какое письмо используется в армянском", "I'd like to know which script is used for Armenian", ("армянском", "armenian")),
        ("сколько букв в грузинском алфавите", "how many letters are in the Georgian alphabet"),
        ("научи меня писать на хинди", "teach me to write in Hindi"),
        ("кто создал армянский алфавит", "who invented the Armenian alphabet"),
        ("покажи как пишется моё имя на иврите", "show me how to write my name in Hebrew"),
        ("какая письменность у тайского впрочем забудь", "what script does Thai use actually forget it"),
        ("не говори мне каким алфавитом пишут на турецком", "don't tell me which alphabet Turkish uses"),
    ),
    "rentals_by_district": (
        ("найди квартиру в аренду в районе Сокол", "find a flat to rent in the Brixton area", ("сокол", "brixton")),
        ("что из квартир сдаётся в районе Митино", "what apartments are up for rent in the Westminster district", ("митино", "westminster")),
        ("хочу снять квартиру в районе Отрадное", "I'd like to rent an apartment in the Whitechapel area", ("отрадное", "whitechapel")),
        ("посмотри объявления о сдаче квартир по району Строгино", "look for flat rental listings in the Pimlico neighbourhood", ("строгино", "pimlico")),
        ("подбери мне съёмную квартиру в районе Ясенево", "find me a rental flat in the Richmond area", ("ясенево", "richmond")),
        ("интересует район Раменки покажи квартиры в аренду", "I'm interested in the Hampstead area show me flats to rent", ("раменки", "hampstead")),
        ("какие есть варианты аренды квартиры в районе Бибирево", "what flats could I rent in the Wimbledon area", ("бибирево", "wimbledon")),
        ("поищи по всему району Новокосино квартиры которые сдают", "search the whole Knightsbridge district for apartments to rent", ("новокосино", "knightsbridge")),
        ("найди квартиру на продажу в районе Сокол", "find an apartment for sale in the Brixton area"),
        ("хочу снять гараж в районе Митино", "I want to rent a garage in the Westminster district"),
        ("сколько в среднем стоит аренда квартиры в районе Ясенево", "what's the average rent for a flat in the Richmond area"),
        ("размести объявление о сдаче моей квартиры в районе Раменки", "list my flat for rent in the Hampstead neighbourhood"),
        ("поищи съёмные квартиры в районе Отрадное хотя нет потом", "look for rental flats in the Whitechapel area actually leave it for later"),
        ("не ищи квартиры в аренду в районе Строгино", "don't search for apartments to rent in the Pimlico area"),
    ),
    "rentals_by_station": (
        ("найди съёмную квартиру у метро Митино", "find a flat to rent by Westminster tube station", ("митино", "westminster")),
        ("подбери квартиры в аренду рядом со станцией Сокол", "find rental flats close to Brixton station", ("сокол", "brixton")),
        ("что сдаётся из квартир около метро Строгино", "what flats are available to rent near Pimlico tube station", ("строгино", "pimlico")),
        ("мне бы снять квартиру недалеко от станции метро Раменки", "I'd like to rent an apartment near Hampstead underground station", ("раменки", "hampstead")),
        ("есть съёмные квартиры у станции Отрадное", "are there any flats to let by Whitechapel station", ("отрадное", "whitechapel")),
        ("покажи объявления об аренде квартир возле метро Новокосино", "show rental listings for flats near Knightsbridge tube station", ("новокосино", "knightsbridge")),
        ("рядом с метро Ясенево посмотри какие квартиры сдают", "check which apartments are for rent around Richmond station", ("ясенево", "richmond")),
        ("ищу квартиру в аренду в пешей доступности от метро Бибирево", "I'm looking for a rental flat within walking distance of Wimbledon station", ("бибирево", "wimbledon")),
        ("покажи квартиры на продажу рядом с метро Раменки", "show apartments for sale near Hampstead station"),
        ("поищи офис в аренду у станции Сокол", "look for an office to rent by Brixton station"),
        ("как далеко эта квартира от метро Митино", "how far is this flat from Westminster tube station"),
        ("сохрани поиск квартир в аренду рядом с метро Бибирево", "save my search for flats to rent near Wimbledon station"),
        ("найди квартиру в аренду у метро Ясенево нет я передумал", "find a flat to rent near Richmond station no I've changed my mind"),
        ("не подбирай съёмные квартиры у метро Новокосино", "don't look for rental flats by Knightsbridge tube station"),
    ),
    "flag_test_question": (
        ("отметь вопрос 7 в тесте для повторного просмотра", "flag question 7 on the test for review", 7),
        ("поставь флажок на вопросе 12", "put a flag on question 12", 12),
        ("к вопросу 4 я ещё вернусь пометь его", "I'll come back to question 4 mark it for me", 4),
        ("в тесте пометь задание номер 16 чтобы я его перепроверил", "mark test item number 16 so I can double check it", 16),
        ("выдели вопрос 23 для проверки потом", "mark question 23 to review later", 23),
        ("добавь вопрос номер 9 к отмеченным", "add question number 9 to my flagged questions", 9),
        ("я сомневаюсь насчёт вопроса 2 поставь там флажок", "I'm unsure about question 2 put a flag there", 2),
        ("задание 18 пометь для повторной проверки", "flag item 18 for another look", 18),
        ("сними флажок с вопроса 7", "remove the flag from question 7"),
        ("прочитай вопрос номер 12 в тесте", "read test question number 12 aloud"),
        ("проверь мой ответ на вопрос 4", "check my answer to question 4"),
        ("вопрос 9 уже помечен для проверки", "is question 9 already flagged for review"),
        ("пометь вопрос 16 флажком нет я уже разобрался", "flag question 16 no I've figured it out"),
        ("не отмечай вопрос 23 для повторного просмотра", "don't mark question 23 for review"),
    ),
    "clear_test_answer": (
        ("сотри мой ответ на вопрос 9", "erase my answer to question 9", 9),
        ("в тесте очисти ответ на задание 4", "clear my answer to item 4 on the test", 4),
        ("убери выбранный вариант в вопросе 23", "deselect my choice for question 23", 23),
        ("вопрос номер 7 сбрось мой ответ", "question number 7 clear my response", 7),
        ("удали всё что я написал в ответе на вопрос 18", "delete everything I wrote in my answer to question 18", 18),
        ("в задании 12 отмени мой выбор ответа", "undo my answer selection on item 12", 12),
        ("хочу ответить заново очисти поле ответа в вопросе 16", "I want to try again clear the answer box for question 16", 16),
        ("в вопросе 2 снова оставь поле ответа пустым", "make the answer box for question 2 blank again", 2),
        ("удали из теста сам вопрос 9", "delete question 9 itself from the test"),
        ("восстанови стёртый ответ на вопрос 4", "restore my deleted answer to question 4"),
        ("покажи правильный ответ на задание 12", "show the correct answer to test item 12"),
        ("замени мой ответ на вопрос 7 на да", "change my answer to question 7 to yes"),
        ("очисти ответ на вопрос 18 хотя нет оставь его", "clear my answer to question 18 actually keep it"),
        ("не стирай мой ответ на задание 2", "don't erase my response to test item 2"),
    ),
    "split_class_group_count": (
        ("раздели класс на 4 группы", "split the class into 4 groups", 4),
        ("нужно 6 групп распредели по ним учеников", "I need 6 groups divide the students among them", 6),
        ("сформируй из всего класса 3 команды", "make 3 teams out of the whole class", 3),
        ("разбей ребят в классе на 5 групп", "break the kids in my class up into 5 groups", 5),
        ("для работы в классе собери 8 групп", "put together 8 groups for the class activity", 8),
        ("пусть из учеников получится ровно 2 группы", "divide the students into exactly 2 groups", 2),
        ("распредели весь класс по группам их должно быть 7", "group the whole class so there are 7 groups in total", 7),
        ("давай поделим учеников на 9 команд", "let's divide the students into 9 teams", 9),
        ("сколько учеников попадёт в каждую группу если разделить класс на 4 группы", "how many students would be in each group if we split the class into 4 groups"),
        ("покажи состав группы номер 6 в классе", "show me who's in group number 6 in the class"),
        ("добавь ещё 3 группы к существующим в классе", "add another 3 groups to the existing ones in the class"),
        ("объедини все 5 групп учеников в одну", "merge all 5 groups of students into one"),
        ("разбей класс на 8 групп погоди пока рано", "split the class into 8 groups wait it's too soon"),
        ("не дели учеников на 2 команды", "don't split the students into 2 teams"),
    ),
    "split_class_group_size": (
        ("раздели класс на группы по 4 человека", "split the class into groups of 4", 4),
        ("пусть в каждой группе будет по 3 ученика разбей так весь класс", "divide the whole class so there are 3 students in each group", 3),
        ("распредели учеников по 6 человек в команде", "put the students into teams of 6", 6),
        ("собери из класса группы по 8 учеников", "make groups of 8 students from the class", 8),
        ("давай поделим ребят на группы по 2 человека", "let's put the kids into groups of 2", 2),
        ("разбей класс на команды в каждой по 9 человек", "split the class into teams with 9 people on each team", 9),
        ("для занятия объедини учеников в группы по 5", "for this lesson put the students in groups of 5", 5),
        ("по 7 учеников в каждой группе так и подели класс", "I want 7 students per group go ahead and divide the class", 7),
        ("сколько выйдет групп если разбить класс по 4 человека", "how many groups would we get if we split the class into groups of 4"),
        ("найди группы в которых ровно 3 ученика", "find the groups with exactly 3 students"),
        ("добавь в каждую группу ещё по 2 ученика", "add 2 more students to each group"),
        ("выбери из класса 5 человек в жюри", "pick 5 students from the class for the jury"),
        ("раздели класс на группы по 6 человек нет отмени", "split the class into groups of 6 no cancel that"),
        ("не разбивай класс на команды по 8 человек", "don't split the class into teams of 8"),
    ),
    "advance_piece": (
        ("передвинь фишку Дракон на 3 клетки вперёд", "move the Dragon piece forward 3 spaces", ("дракон", "dragon"), 3),
        ("пусть Лиса пройдёт по полю на 5 клеток вперёд", "have the Fox go 5 spaces ahead on the board", ("лиса", "fox"), 5),
        ("сделай ход фишкой Тигр на 2 клетки вперёд", "move the Tiger token ahead 2 squares", ("тигр", "tiger"), 2),
        ("двигай Зайца вперёд на 6 делений", "advance the Hare by 6 spaces", ("зайца", "hare"), 6),
        ("на 4 клетки вперёд подвинь фишку Сова", "go forward 4 spaces with the Owl piece", ("сова", "owl"), 4),
        ("у нас ход Ёж идёт на 1 клетку вперёд", "it's our turn move the Hedgehog 1 square ahead", ("еж", "hedgehog"), 1),
        ("продвинь Черепаху по доске на 8 клеток", "advance the Turtle 8 spaces on the board", ("черепаху", "turtle"), 8),
        ("фишкой Барсук сходи на 7 клеток вперёд", "take the Badger token 7 squares forward", ("барсук", "badger"), 7),
        ("поставь фишку Дракон на клетку номер 3", "put the Dragon piece on square number 3"),
        ("сколько клеток осталось Лисе до финиша", "how many spaces does the Fox have left to the finish"),
        ("передвинь все фишки вперёд на 2 клетки", "move all the pieces forward 2 spaces"),
        ("пропусти следующие 4 хода Совы", "skip the Owl's next 4 turns"),
        ("продвинь Зайца на 6 клеток нет сейчас не наш ход", "advance the Hare 6 spaces no it's not our turn"),
        ("не двигай фишку Тигр на 5 клеток вперёд", "don't move the Tiger piece forward 5 spaces"),
    ),
    "retreat_piece": (
        ("отодвинь фишку Лиса на 6 клеток назад", "move the Fox token back 6 spaces", ("лиса", "fox"), 6),
        ("верни Тигра на 4 клетки назад по полю", "send the Tiger 4 squares back on the board", ("тигра", "tiger"), 4),
        ("сходи на 3 клетки назад фишкой Сова", "go back 3 spaces with the Owl piece", ("сова", "owl"), 3),
        ("Дракон должен отступить на 2 клетки", "make the Dragon retreat 2 squares", ("дракон", "dragon"), 2),
        ("сдвинь фишку Черепаха назад на 7 делений", "move the Turtle piece backwards by 7 spaces", ("черепаха", "turtle"), 7),
        ("попали в ловушку веди Барсука на 5 клеток обратно", "we hit a trap take the Badger back 5 spaces", ("барсука", "badger"), 5),
        ("фишку Заяц передвинь на 1 клетку назад", "move the Hare token back 1 space", ("заяц", "hare"), 1),
        ("отступи на доске на 8 клеток фишкой Ёж", "back the Hedgehog up 8 squares on the board", ("еж", "hedgehog"), 8),
        ("верни фишку Лиса на старт", "send the Fox piece back to the start"),
        ("покажи где стоял Тигр 4 хода назад", "show where the Tiger was 4 turns ago"),
        ("убери фишку Сова с игрового поля", "take the Owl piece off the board"),
        ("отодвинь фишки всех игроков на 2 клетки назад", "move every player's piece back 2 spaces"),
        ("верни Дракона на 3 клетки назад погоди я ошибся", "send the Dragon back 3 squares hold on I made a mistake"),
        ("не передвигай Черепаху на 7 клеток назад", "don't move the Turtle back 7 squares"),
    ),
    "room_motion_lighting": (
        ("включи свет по движению в прихожей", "enable motion activated lighting in the entryway", ("прихожей", "entryway"), True),
        ("отключи срабатывание света на движение в гараже", "turn off motion triggered lights in the garage", ("гараже", "garage"), False),
        ("пусть на кухне загорается свет когда кто-то входит", "have the kitchen lights come on when someone walks in", ("кухне", "kitchen"), True),
        ("убери автоматическое включение ламп от движения в коридоре", "stop movement from triggering the lights in the hallway", ("коридоре", "hallway"), False),
        ("хочу чтобы свет в подвале больше не реагировал на движение", "I want the basement lights to stop reacting to movement", ("подвале", "basement"), False),
        ("настрой в кладовой включение освещения по датчику движения", "set the pantry lights to turn on when the motion sensor trips", ("кладовой", "pantry"), True),
        ("в мастерской выключи режим освещения по движению", "switch off motion sensing mode for the workshop lights", ("мастерской", "workshop"), False),
        ("сделай так чтобы лампы в спальне зажигались при движении", "make the bedroom lights turn on when they detect motion", ("спальне", "bedroom"), True),
        ("включи свет в прихожей прямо сейчас", "turn the entryway light on right now"),
        ("снизь чувствительность датчика движения в гараже", "lower the sensitivity of the garage motion sensor"),
        ("пришли уведомление о движении в коридоре", "send me a notification when there's movement in the hallway"),
        ("свет в кладовой сейчас включается по движению", "are the pantry lights set to come on with motion"),
        ("отключи свет по движению в подвале хотя нет оставь", "disable motion lighting in the basement actually leave it on"),
        ("не включай освещение по датчику движения в мастерской", "don't enable motion activated lighting in the workshop"),
    ),
    "room_dusk_lighting": (
        ("в гараже пусть свет включается сам в сумерках", "have the garage lights come on automatically at dusk", ("гараже", "garage"), True),
        ("убери включение света с наступлением темноты в прихожей", "stop the entryway lights from coming on when it gets dark", ("прихожей", "entryway"), False),
        ("отключи на кухне автоматический свет в сумерках", "disable automatic lighting at dusk in the kitchen", ("кухне", "kitchen"), False),
        ("как стемнеет зажигай лампы в коридоре каждый вечер", "turn the hallway lights on at nightfall every evening", ("коридоре", "hallway"), True),
        ("в подвале включи режим освещения с наступлением сумерек", "enable dusk lighting mode in the basement", ("подвале", "basement"), True),
        ("выключи автоматику которая зажигает свет в кладовой когда темнеет", "turn off the setting that lights up the pantry at dusk", ("кладовой", "pantry"), False),
        ("сделай автоматическое включение света в мастерской когда на улице темнеет", "set the workshop lights to come on when it gets dark outside", ("мастерской", "workshop"), True),
        ("больше не надо зажигать свет в спальне каждый вечер в сумерках", "stop turning on the bedroom lights at dusk every evening", ("спальне", "bedroom"), False),
        ("включай свет в гараже на рассвете", "turn the garage lights on at dawn"),
        ("в сумерках закрывай шторы на кухне", "close the kitchen curtains at dusk"),
        ("проверь включается ли свет в мастерской с наступлением темноты", "check if the workshop lights come on at dusk"),
        ("приглушай свет в коридоре когда стемнеет", "dim the hallway lights when it gets dark"),
        ("включи автоматический свет в прихожей с наступлением сумерек нет пока не надо", "enable dusk lighting in the entryway no not yet"),
        ("не отключай автоматическое освещение в сумерках в подвале", "don't disable automatic lighting at dusk in the basement"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel32/menus-v1")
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
