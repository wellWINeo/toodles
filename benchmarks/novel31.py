"""Paired RU/EN requests held out from experiment 31 development."""
import random

from benchmarks.catalog31 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "robot_stand_up": (
        ("пусть робот встанет на ноги", "have the robot stand up"),
        ("робот поднимись с пола на ноги", "robot get up off the floor and stand"),
        ("переведи робота в положение стоя", "put the robot in a standing position"),
        ("давай робот вставай", "come on robot get up"),
        ("поставь робота на обе ноги", "get the robot standing on both feet"),
        ("попроси робота встать", "ask the robot to stand up"),
        ("робот хватит сидеть поднимайся", "robot you've been sitting long enough get up"),
        ("хочу чтобы робот стоял", "I want the robot on its feet"),
        ("пусть робот встанет на одну ногу", "have the robot stand on one leg"),
        ("проверь стоит ли робот на ногах", "check if the robot is standing"),
        ("робот подними правую руку", "robot raise your right hand"),
        ("попроси робота сделать шаг вперёд", "ask the robot to take a step forward"),
        ("робот вставай стоп пока сиди", "robot stand up wait stay seated for now"),
        ("не поднимай робота на ноги", "don't get the robot up on its feet"),
    ),
    "robot_sit_down": (
        ("робот садись", "robot sit down"),
        ("переведи робота в сидячее положение", "put the robot in a sitting position"),
        ("скажи роботу чтобы сел", "tell the robot to take a seat"),
        ("пусть робот теперь сидит", "let the robot sit down now"),
        ("посади робота пожалуйста", "please seat the robot"),
        ("робот хватит стоять присаживайся", "robot stop standing around and take a seat"),
        ("дай роботу команду сидеть", "give the robot the sit command"),
        ("можешь усадить робота", "can you make the robot sit"),
        ("робот присядь на корточки", "robot squat down"),
        ("научи робота команде сидеть", "teach the robot the sit command"),
        ("скажи роботу лечь на спину", "tell the robot to lie on its back"),
        ("покажи как робот садится на видео", "show a video of the robot sitting down"),
        ("посади робота хотя нет оставь как есть", "seat the robot actually leave it as it is"),
        ("робот не садись", "robot don't sit down"),
    ),
    "expand_file_tree": (
        ("разверни всё дерево файлов", "expand the entire file tree"),
        ("раскрой все папки в дереве каталогов", "open up all the folders in the directory tree"),
        ("покажи все уровни файлового дерева", "show every level of the file tree"),
        ("в проводнике разверни сразу все ветки", "expand all the branches at once in the file explorer"),
        ("раскрой дерево папок до конца", "open up the folder tree all the way"),
        ("в дереве файлов разверни каждый каталог", "expand each directory in the file tree"),
        ("хочу видеть дерево папок целиком со всеми подпапками", "I want to see the full folder tree with all subfolders"),
        ("сделай так чтобы все ветви дерева каталогов были раскрыты", "make sure every branch of the directory tree is expanded"),
        ("разверни только выбранную ветку дерева файлов", "expand only the selected branch of the file tree"),
        ("покажи дерево папок в отдельном окне", "show the folder tree in a separate window"),
        ("сохрани дерево каталогов в текстовый файл", "save the directory tree to a text file"),
        ("включи показ скрытых файлов в проводнике", "show hidden files in the file explorer"),
        ("раскрой все папки в дереве погоди я передумал", "expand all folders in the tree wait I changed my mind"),
        ("не разворачивай дерево файлов", "don't expand the file tree"),
    ),
    "collapse_file_tree": (
        ("сверни все ветви дерева файлов", "collapse all branches of the file tree"),
        ("в дереве каталогов закрой все папки", "close all the folders in the directory tree"),
        ("сверни файловое дерево целиком", "collapse the whole file tree"),
        ("оставь в дереве папок только верхний уровень", "leave just the top level visible in the folder tree"),
        ("спрячь все вложенные папки в дереве каталогов", "hide all subfolders in the directory tree"),
        ("в проводнике сверни сразу все каталоги", "collapse all directories at once in the file explorer"),
        ("верни дерево файлов в свёрнутый вид", "put the file tree back in its collapsed state"),
        ("все раскрытые ветки в дереве папок сверни пожалуйста", "please collapse every open branch in the folder tree"),
        ("сверни одну ветку дерева каталогов под курсором", "collapse the directory tree branch under the cursor"),
        ("скрой панель с деревом файлов", "hide the file tree panel"),
        ("закрой все окна проводника", "close all file explorer windows"),
        ("удали пустые папки из дерева каталогов", "remove empty folders from the directory tree"),
        ("сверни всё дерево файлов нет отбой", "collapse the whole file tree no cancel that"),
        ("не сворачивай все папки в дереве", "don't collapse all the folders in the tree"),
    ),
    "painter_birthplace": (
        ("где родился художник Репин", "where was the painter Repin born", ("репин", "repin")),
        ("назови место рождения Моне", "name the birthplace of Monet", ("моне", "monet")),
        ("в каком городе родился Пикассо", "what city was Picasso born in", ("пикассо", "picasso")),
        ("подскажи где появился на свет Шагал", "tell me where Chagall was born", ("шагал", "chagall")),
        ("из какого города родом художник Дали", "which city is the painter Dali originally from", ("дали", "dali")),
        ("найди место рождения художника Климта", "find the birthplace of the painter Klimt", ("климта", "klimt")),
        ("мне интересно где родился Айвазовский", "I'd like to know where Aivazovsky was born", ("айвазовский", "aivazovsky")),
        ("какой город был местом рождения Матисса", "which town was the birthplace of Matisse", ("матисса", "matisse")),
        ("где похоронен художник Репин", "where is the painter Repin buried"),
        ("покажи фото дома где родился Пикассо", "show a photo of the house where Picasso was born"),
        ("где учился художник Климт", "where did the painter Klimt study"),
        ("построй маршрут до места рождения Дали", "get directions to the birthplace of Dali"),
        ("где родился Моне а ладно забудь", "where was Monet born oh never mind"),
        ("не ищи место рождения Шагала", "don't look up the birthplace of Chagall"),
    ),
    "painter_birth_year": (
        ("в каком году родился Матисс", "what year was Matisse born", ("матисс", "matisse")),
        ("подскажи год рождения художника Дали", "tell me the year the painter Dali was born", ("дали", "dali")),
        ("когда родился Репин мне нужен только год", "when was Repin born I just need the year", ("репин", "repin")),
        ("на какой год приходится рождение Климта", "in which year was Klimt born", ("климта", "klimt")),
        ("поищи год рождения Айвазовского", "look up the birth year of Aivazovsky", ("айвазовского", "aivazovsky")),
        ("какого года рождения Пикассо", "what's the birth year of Picasso", ("пикассо", "picasso")),
        ("в каком году появился на свет художник Моне", "what year did the painter Monet come into the world", ("моне", "monet")),
        ("хочу узнать год когда родился Шагал", "I want to know the year Chagall was born", ("шагал", "chagall")),
        ("кто родился раньше Репин или Моне", "who was born first Repin or Monet"),
        ("в каком году умер Шагал", "what year did Chagall die"),
        ("в каком месяце родился Климт", "what month was Klimt born in"),
        ("сколько лет со дня рождения Пикассо", "how many years has it been since Picasso was born"),
        ("найди год рождения Матисса нет не нужно", "find the birth year of Matisse no never mind"),
        ("не называй год рождения Дали", "don't tell me the year Dali was born"),
    ),
    "jobs_by_employer": (
        ("покажи вакансии в компании Атлас", "show me job openings at Atlas", ("атлас", "atlas")),
        ("кого сейчас нанимает Орион", "who is Orion hiring right now", ("орион", "orion")),
        ("какие есть свободные места у Вектора", "what positions are open at Vector", ("вектора", "vector")),
        ("найди работу в фирме Спутник", "find jobs at the company Sputnik", ("спутник", "sputnik")),
        ("хочу посмотреть объявления о работе от Авроры", "I'd like to see job postings from Aurora", ("авроры", "aurora")),
        ("есть вакансии у компании Маяк", "does Beacon have any vacancies", ("маяк", "beacon")),
        ("поищи открытые позиции в Альфе", "look for open positions at Alpha", ("альфе", "alpha")),
        ("что предлагает соискателям компания Горизонт", "what jobs is Horizon offering applicants", ("горизонт", "horizon")),
        ("отправь резюме в компанию Атлас", "send my resume to Atlas"),
        ("покажи отзывы о работодателе Орион", "show me employer reviews for Orion"),
        ("подпиши меня на новые вакансии Вектора", "subscribe me to new job openings at Vector"),
        ("какая средняя зарплата в Альфе", "what is the average salary at Alpha"),
        ("покажи вакансии Маяка хотя нет забудь", "show jobs at Beacon actually forget it"),
        ("не ищи работу в компании Аврора", "don't look for jobs at Aurora"),
    ),
    "jobs_by_title": (
        ("найди вакансии инженера", "find engineer vacancies", ("инженера", "engineer")),
        ("хочу работать поваром посмотри предложения", "I want to work as a cook look up openings", ("поваром", "cook")),
        ("где сейчас нужен дизайнер", "who's looking to hire a designer", ("дизайнер", "designer")),
        ("покажи объявления о работе для водителей", "show me job postings for drivers", ("водителей", "drivers")),
        ("есть свободные места на должность бухгалтера", "any openings for an accountant", ("бухгалтера", "accountant")),
        ("поищи работу переводчиком", "look for work as a translator", ("переводчиком", "translator")),
        ("подбери мне вакансии по профессии сварщик", "find some welder jobs for me", ("сварщик", "welder")),
        ("кто набирает курьеров", "who's hiring couriers", ("курьеров", "couriers")),
        ("размести вакансию дизайнера", "post a job opening for a designer"),
        ("сколько обычно зарабатывает инженер", "how much does an engineer usually earn"),
        ("найди резюме переводчиков", "find resumes of translators"),
        ("какие навыки нужны для работы бухгалтером", "what skills do I need to work as an accountant"),
        ("найди работу поваром стой передумал", "look for cook jobs wait I changed my mind"),
        ("не показывай вакансии водителя", "don't show me driver vacancies"),
    ),
    "pool_water_temperature": (
        ("поставь температуру воды в бассейне на 27 градусов", "set the pool water temperature to 27 degrees", 27),
        ("нагрей бассейн до 30 градусов", "heat the pool to 30 degrees", 30),
        ("хочу чтобы вода в бассейне была 25 градусов", "I want the water in the pool at 25 degrees", 25),
        ("для бассейна выбери температуру 28 градусов", "choose a temperature of 28 degrees for the swimming pool", 28),
        ("держи воду в бассейне на уровне 26 градусов", "keep the pool water at 26 degrees", 26),
        ("в бассейне сделай 24 градуса", "make it 24 degrees in the pool", 24),
        ("выставь на термостате бассейна 29 градусов", "set the pool thermostat to 29 degrees", 29),
        ("пусть вода в бассейне прогреется до 31 градуса", "let the pool water warm up to 31 degrees", 31),
        ("сколько градусов сейчас в бассейне", "what's the pool temperature right now"),
        ("сделай воду в бассейне теплее на 2 градуса", "raise the pool temperature by 2 degrees"),
        ("нагрей воздух над бассейном до 28 градусов", "heat the air above the pool to 28 degrees"),
        ("отключи подогрев воды в бассейне", "turn off the pool heater"),
        ("поставь бассейн на 26 градусов стой оставь как было", "set the pool to 26 degrees wait leave it as it was"),
        ("не нагревай бассейн до 30 градусов", "don't heat the pool to 30 degrees"),
    ),
    "pool_filter_duration": (
        ("включай фильтр бассейна на 6 часов в день", "run the pool filter for 6 hours a day", 6),
        ("задай для бассейна 8 часов фильтрации в сутки", "set the pool to 8 hours of filtration per day", 8),
        ("пусть фильтр бассейна работает каждый день по 4 часа", "let the swimming pool filter run 4 hours every day", 4),
        ("фильтруй воду в бассейне по 10 часов ежедневно", "filter the pool water for 10 hours daily", 10),
        ("поставь суточное время работы фильтра в бассейне на 5 часов", "set the daily run time of the pool filter to 5 hours", 5),
        ("достаточно 7 часов фильтрации бассейна в день так и поставь", "7 hours of pool filtration a day is enough set it to that", 7),
        ("в расписании бассейна выдели на фильтрацию 12 часов в сутки", "schedule 12 hours a day for pool filtration", 12),
        ("сделай так чтобы фильтр в бассейне работал по 9 часов в день", "make the pool filter run for 9 hours a day", 9),
        ("когда последний раз меняли фильтр бассейна", "when was the pool filter last replaced"),
        ("запускай фильтр в бассейне в 8 утра", "start the pool filter at 8 in the morning"),
        ("сколько часов сегодня работал фильтр бассейна", "how many hours has the pool filter run today"),
        ("останови фильтрацию воды в бассейне на 3 часа", "pause pool filtration for 3 hours"),
        ("фильтруй бассейн по 6 часов в день нет погоди", "filter the pool for 6 hours a day no hold on"),
        ("не ставь фильтрацию бассейна на 5 часов в сутки", "don't set pool filtration to 5 hours a day"),
    ),
    "radio_save_preset": (
        ("сохрани эту радиостанцию на кнопку 4", "save this radio station to preset 4", 4),
        ("запомни текущую частоту радио в ячейке 11", "store the current radio frequency in slot 11", 11),
        ("запиши станцию которую слушаем под номером 2", "save the station we're listening to as preset 2", 2),
        ("на приёмнике назначь эту станцию на кнопку 6", "assign this station to button 6 on the radio", 6),
        ("пусть эта волна будет в памяти радио под номером 9", "store this station in radio memory slot 9", 9),
        ("занеси текущую радиостанцию в ячейку 12", "put the current radio station in preset slot 12", 12),
        ("на магнитоле сохрани эту частоту на кнопку 3", "save this frequency to button 3 on the car radio", 3),
        ("добавь то что сейчас по радио в пресеты под номером 8", "add what's on the radio now to my presets as number 8", 8),
        ("удали радиостанцию из ячейки 4", "delete the station from radio preset 4"),
        ("какая частота записана на кнопку 6 приёмника", "which frequency is saved to button 6 on the radio"),
        ("запиши в файл то что сейчас играет по радио", "record what's playing on the radio to a file"),
        ("найди свободную ячейку в памяти приёмника", "find an empty preset on the radio"),
        ("запомни эту станцию на кнопке 2 хотя нет отбой", "save this station to preset 2 actually cancel that"),
        ("не записывай эту частоту в ячейку 9 приёмника", "don't save this frequency to radio preset 9"),
    ),
    "radio_play_preset": (
        ("включи радиостанцию под номером 5 из памяти", "play saved radio station number 5", 5),
        ("переключи радио на кнопку 2", "switch the radio to preset 2", 2),
        ("дай послушать что сохранено в ячейке 8 приёмника", "let me hear what's stored in slot 8 on the radio", 8),
        ("выбери на магнитоле пресет 10", "select preset 10 on the car radio", 10),
        ("хочу послушать станцию с кнопки 1", "I'd like to hear the station on preset button 1", 1),
        ("настрой приёмник на частоту из ячейки 7", "tune the radio to the frequency saved in slot 7", 7),
        ("поставь на радио сохранённую станцию номер 12", "put on radio preset number 12", 12),
        ("нажми кнопку 3 на радиоприёмнике", "press preset button 3 on the radio", 3),
        ("переключи радио на следующую станцию", "switch the radio to the next station"),
        ("покажи название радиостанции под номером 7", "show the name of the station on radio preset 7"),
        ("настрой радио на частоту 100 мегагерц", "tune the radio to 100 megahertz"),
        ("установи громкость радио на 10", "set the radio volume to 10"),
        ("включи пресет 5 на радио нет давай оставим эту станцию", "play radio preset 5 no let's stay on this station"),
        ("не переключай радио на кнопку 2", "don't switch the radio to preset 2"),
    ),
    "rate_restaurant_food": (
        ("поставь кухне ресторана Лотос 8 баллов", "give the food at Lotus a score of 8", ("лотос", "lotus"), 8),
        ("за еду в Базилике от меня 6", "my rating for the food at Basil is 6", ("базилике", "basil"), 6),
        ("оцени блюда в ресторане Панорама на 9", "rate the dishes at Panorama a 9", ("панорама", "panorama"), 9),
        ("запиши мою оценку за кухню в Оливе 4 балла", "record my score of 4 for the cuisine at Olive", ("оливе", "olive"), 4),
        ("ресторан Гранат получает от меня 10 за еду", "I give Garnet restaurant a 10 for the food", ("гранат", "garnet"), 10),
        ("за то как готовят в Лагуне поставь 7", "give Lagoon a 7 for the cooking", ("лагуне", "lagoon"), 7),
        ("хочу поставить 3 за качество еды в ресторане Мята", "I'd like to give Mint a 3 for food quality", ("мята", "mint"), 3),
        ("кухню в ресторане Атриум я бы оценил на 5", "I'd rate the food at Atrium a 5", ("атриум", "atrium"), 5),
        ("как другие гости оценили кухню в Лотосе", "how did other diners rate the food at Lotus"),
        ("покажи меню ресторана Базилик", "show me the menu at Basil"),
        ("убери мою оценку за еду в ресторане Лагуна", "remove my rating for the food at Lagoon"),
        ("поставь ресторану Мята 7 баллов за интерьер", "give Mint restaurant a 7 for decor"),
        ("оцени кухню в Оливе на 8 погоди я ещё подумаю", "rate the food at Olive an 8 wait let me think about it"),
        ("не ставь ресторану Панорама 5 за еду", "don't give Panorama a 5 for the food"),
    ),
    "rate_restaurant_service": (
        ("оцени обслуживание в ресторане Мята на 9", "rate the service at Mint a 9", ("мята", "mint"), 9),
        ("за сервис в Лотосе поставь 5 баллов", "give Lotus a score of 5 for service", ("лотосе", "lotus"), 5),
        ("как нас обслужили в Лагуне я бы оценил на 8", "I'd give Lagoon an 8 for how we were served", ("лагуне", "lagoon"), 8),
        ("ресторан Базилик получает 10 за работу официантов", "Basil restaurant gets a 10 for the waitstaff", ("базилик", "basil"), 10),
        ("запиши 6 за обслуживание в Атриуме", "put me down for a 6 for service at Atrium", ("атриуме", "atrium"), 6),
        ("по части сервиса ставлю ресторану Гранат 3", "for service I give Garnet restaurant a 3", ("гранат", "garnet"), 3),
        ("моя оценка за обслуживание в Панораме 7 баллов", "my rating for service at Panorama is 7", ("панораме", "panorama"), 7),
        ("поставь 4 за то как обслуживают в ресторане Олива", "give the service at Olive restaurant a 4", ("олива", "olive"), 4),
        ("покажи отзывы об обслуживании в ресторане Мята", "show reviews of the service at Mint"),
        ("какую оценку я поставил за сервис в Лотосе", "what rating did I give Lotus for service"),
        ("оставь официанту в Лагуне 10 процентов чаевых", "leave a 10 percent tip for the waiter at Lagoon"),
        ("отправь жалобу на обслуживание в Атриуме", "send a complaint about the service at Atrium"),
        ("поставь за сервис в Базилике 4 нет пока ничего не ставь", "give Basil a 4 for service no hold off on rating it"),
        ("не оценивай обслуживание в ресторане Олива на 7", "don't rate the service at Olive a 7"),
    ),
    "city_map_traffic": (
        ("покажи пробки на карте Москвы", "show traffic congestion on the map of Moscow", ("москвы", "moscow"), True),
        ("убери с карты Парижа информацию о заторах", "take the traffic information off the map of Paris", ("парижа", "paris"), False),
        ("включи слой пробок для Берлина", "turn on the traffic layer for Berlin", ("берлина", "berlin"), True),
        ("хочу видеть карту Лондона без пробок", "I want to see the London map without the traffic overlay", ("лондона", "london"), False),
        ("отметь на карте Рима где сейчас стоят машины в пробках", "mark the traffic jams on the map of Rome", ("рима", "rome"), True),
        ("отключи показ загруженности дорог на карте Вены", "switch off road congestion on the Vienna map", ("вены", "vienna"), False),
        ("верни на карту Мадрида данные о пробках", "put live traffic back on the Madrid map", ("мадрида", "madrid"), True),
        ("скрой пробки на карте Токио", "hide traffic jams on the Tokyo map", ("токио", "tokyo"), False),
        ("проложи маршрут по Москве в обход пробок", "plan a route through Moscow avoiding traffic jams"),
        ("когда обычно начинаются пробки в Париже", "when does rush hour typically start in Paris"),
        ("покажи перекрытые дороги на карте Берлина", "show road closures on the Berlin map"),
        ("предупреждай меня о пробках в Лондоне", "alert me to traffic jams in London"),
        ("включи пробки на карте Вены хотя нет отбой", "turn on traffic on the Vienna map actually cancel that"),
        ("не убирай пробки с карты Рима", "don't take traffic off the map of Rome"),
    ),
    "city_map_bike_paths": (
        ("включи велодорожки на карте Лондона", "turn on bike paths on the London map", ("лондона", "london"), True),
        ("скрой на карте Рима велосипедные дорожки", "hide the cycle paths on the map of Rome", ("рима", "rome"), False),
        ("покажи сеть велодорожек на карте Вены", "show the bike path network on the Vienna map", ("вены", "vienna"), True),
        ("отключи слой велодорожек для Москвы", "switch off the bike path layer for Moscow", ("москвы", "moscow"), False),
        ("хочу видеть на карте Парижа все дорожки для велосипедов", "I want to see all the cycle paths on the Paris map", ("парижа", "paris"), True),
        ("давай карту Токио без велодорожек", "let's see the map of Tokyo without bike paths", ("токио", "tokyo"), False),
        ("верни велодорожки на карту Берлина", "bring the bike paths back on the Berlin map", ("берлина", "berlin"), True),
        ("убери с карты Мадрида обозначения велосипедных дорожек", "take the bike path markings off the Madrid map", ("мадрида", "madrid"), False),
        ("найди ближайшую велодорожку в Лондоне", "find the nearest bike path in London"),
        ("покажи на карте Вены пункты проката велосипедов", "show bike rental locations on the map of Vienna"),
        ("сколько километров велодорожек в Париже", "how many kilometers of cycle paths are there in Paris"),
        ("поменяй цвет велодорожек на карте Москвы", "change the color of the bike paths on the Moscow map"),
        ("убери велодорожки с карты Берлина стой оставь как было", "hide bike paths on the Berlin map wait leave it as it was"),
        ("не показывай велодорожки на карте Мадрида", "don't show bike paths on the map of Madrid"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel31/menus-v1")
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
