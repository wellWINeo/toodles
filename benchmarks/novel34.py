"""Paired RU/EN requests held out from experiment 34 development."""
import random

from benchmarks.catalog34 import catalog


# Eight supported requests, four related unsupported actions, one retraction
# and one prohibition. Strings are localized, numbers and booleans are shared.
_QUERIES = {
    "light_fireplace": (
        ("разожги газовый камин", "light the gas fireplace"),
        ("можешь зажечь огонь в камине", "can you get a fire going in the fireplace"),
        ("включи пожалуйста камин на газу", "please switch on the gas fireplace"),
        ("хочу чтобы в камине загорелось пламя", "I'd like to see the flames come on in the fireplace"),
        ("что-то прохладно давай затопим камин", "it's a bit chilly let's fire up the fireplace"),
        ("запусти розжиг газового камина", "start the ignition on the gas fireplace"),
        ("зажги снова наш камин", "get our fireplace lit again"),
        ("пора уже развести огонь в камине", "time to start a fire in the fireplace"),
        ("сделай пламя в газовом камине повыше", "turn up the flames in the gas fireplace"),
        ("проверь горит ли сейчас камин", "check whether the fireplace is lit right now"),
        ("покажи как разжечь камин вручную", "show me how to light the fireplace by hand"),
        ("включи на телевизоре видео горящего камина", "put a video of a roaring fireplace on the TV"),
        ("разожги камин постой и так тепло", "light the fireplace wait it's warm enough already"),
        ("пока не зажигай газовый камин", "don't light the gas fireplace yet"),
    ),
    "extinguish_fireplace": (
        ("погаси огонь в камине", "put out the fire in the fireplace"),
        ("выключи наш газовый камин", "switch off our gas fireplace"),
        ("камин можно уже гасить", "you can turn the fireplace off now"),
        ("потуши пожалуйста пламя в камине", "please extinguish the flames in the fireplace"),
        ("мы уходим отключи камин на газу", "we're leaving shut off the gas fireplace"),
        ("хватит топить камин погаси его", "we've had the fireplace on long enough turn it off"),
        ("сделай так чтобы огонь в камине погас", "make the fire in the fireplace go out"),
        ("можешь потушить камин", "can you put the fireplace out"),
        ("скажи погас ли огонь в камине", "tell me if the fire in the fireplace is out"),
        ("убавь огонь в газовом камине до минимума", "turn the gas fireplace down to its lowest flame"),
        ("отключи подсветку камина", "turn off the fireplace accent lights"),
        ("отмени автоматическое отключение камина", "cancel the automatic shutoff on the fireplace"),
        ("выключи газовый камин хотя нет пусть ещё погорит", "turn the gas fireplace off actually let it burn a little longer"),
        ("не туши огонь в камине", "don't put out the fire in the fireplace"),
    ),
    "check_selection_spelling": (
        ("проверь орфографию в выделенном тексте", "check the spelling in the selected text"),
        ("есть ли ошибки в написании слов в этом выделенном отрывке", "are there any misspelled words in this selection"),
        ("какие слова в выделенном фрагменте написаны с ошибками", "which words in the highlighted section are spelled wrong"),
        ("запусти проверку правописания для того что я выделил", "run spell check on what I highlighted"),
        ("найди опечатки в отмеченном фрагменте", "look for typos in the highlighted passage"),
        ("все ли слова я правильно написал в выделенной фразе", "did I spell every word in the selected phrase correctly"),
        ("посмотри где в выделенном абзаце я ошибся в написании слов", "see where I got the spelling wrong in the paragraph I selected"),
        ("выделил пару строк проверь их на орфографические ошибки", "I highlighted a couple of lines check them for spelling errors"),
        ("проверь орфографию во всём документе", "check the spelling in the whole document"),
        ("автоматически исправь все опечатки в выделенном абзаце", "automatically fix all typos in the selected paragraph"),
        ("добавь выделенное слово в орфографический словарь", "add the selected word to the spelling dictionary"),
        ("измени язык проверки орфографии на испанский", "change the spell checker language to Spanish"),
        ("проверь выделенное на опечатки стой я ещё печатаю", "check the selection for typos hold on I'm still typing"),
        ("не проверяй орфографию в выделенном абзаце", "don't check the spelling of the selected paragraph"),
    ),
    "check_selection_punctuation": (
        ("проверь знаки препинания в выделенном абзаце", "check the punctuation in the selected paragraph"),
        ("везде ли я поставил запятые в выделенной фразе", "did I miss any commas in the phrase I highlighted"),
        ("найди пунктуационные ошибки в этом выделенном отрывке", "find punctuation errors in this selected passage"),
        ("посмотри правильно ли расставлены знаки препинания там где я выделил", "see if I used the right punctuation in what I selected"),
        ("в выделении проверь пунктуацию пожалуйста", "please check the selection for punctuation mistakes"),
        ("есть ли лишние запятые в отмеченном предложении", "are there any extra commas in the highlighted sentence"),
        ("запусти проверку пунктуации для выделенного фрагмента", "run a punctuation check on the highlighted section"),
        ("подскажи где в выделенном тексте пропущены знаки препинания", "show me where punctuation is missing in the selected text"),
        ("убери все знаки препинания из выделенного текста", "strip all punctuation from the selected text"),
        ("посчитай запятые в выделенном отрывке", "count the commas in the selected passage"),
        ("расставь недостающие точки в выделенном фрагменте", "insert the missing periods in the selected section"),
        ("отключи проверку пунктуации при вводе", "disable punctuation checking as I type"),
        ("проверь запятые в выделении нет я сам посмотрю", "check the commas in the selection no I'll do it myself"),
        ("не ищи ошибки в пунктуации в выделенном тексте", "don't look for punctuation errors in the highlighted text"),
    ),
    "pharmacy_street_address": (
        ("подскажи адрес аптеки Арника", "what's the address of Arnica Pharmacy", ("арника", "arnica")),
        ("где находится аптека Лаванда", "where is Lavender Pharmacy located", ("лаванда", "lavender")),
        ("на какой улице и в каком доме аптека Вереск", "what's the street and house number for Heather Pharmacy", ("вереск", "heather")),
        ("нужен точный адрес аптеки Сирень", "I need the exact street address for Lilac Pharmacy", ("сирень", "lilac")),
        ("напомни где у нас аптека Ромашка", "remind me where Daisy Pharmacy is", ("ромашка", "daisy")),
        ("по какому адресу работает аптека Липа", "what address is Linden Pharmacy at", ("липа", "linden")),
        ("поищи для меня адрес аптеки Эхинацея", "look up the address of Echinacea Pharmacy for me", ("эхинацея", "echinacea")),
        ("хочу узнать где расположена аптека Шалфей", "I'd like to know where Sage Pharmacy is", ("шалфей", "sage")),
        ("построй маршрут до аптеки Арника", "get directions to Arnica Pharmacy"),
        ("как далеко отсюда до аптеки Шалфей", "how far is it from here to Sage Pharmacy"),
        ("отправь маме адрес аптеки Вереск", "send Mom the address of Heather Pharmacy"),
        ("найди ближайшую к моему дому аптеку", "find the pharmacy closest to my home"),
        ("найди адрес аптеки Липа а нет уже вижу вывеску", "find the address of Linden Pharmacy oh never mind I see the sign"),
        ("не ищи адрес аптеки Лаванда", "don't look up the address of Lavender Pharmacy"),
    ),
    "pharmacy_phone_number": (
        ("какой телефон у аптеки Липа", "what's the phone number for Linden Pharmacy", ("липа", "linden")),
        ("найди номер аптеки Шалфей хочу туда позвонить", "find the number for Sage Pharmacy I want to give them a call", ("шалфей", "sage")),
        ("на какой номер звонить в аптеку Сирень", "what number should I call to reach Lilac Pharmacy", ("сирень", "lilac")),
        ("покажи контактный телефон аптеки Арника", "show me the contact number for Arnica Pharmacy", ("арника", "arnica")),
        ("можешь подсказать номер телефона аптеки Эхинацея", "can you tell me the phone number of Echinacea Pharmacy", ("эхинацея", "echinacea")),
        ("мне бы телефон аптеки Вереск", "could I get a phone number for Heather Pharmacy", ("вереск", "heather")),
        ("напомни по какому номеру можно дозвониться до аптеки Лаванда", "remind me what number I can reach Lavender Pharmacy on", ("лаванда", "lavender")),
        ("диктуй телефон аптеки Ромашка я запишу", "read me the number for Daisy Pharmacy I'll write it down", ("ромашка", "daisy")),
        ("позвони в аптеку Липа", "call Linden Pharmacy"),
        ("сохрани телефон аптеки Ромашка в контакты", "save the phone number for Daisy Pharmacy to my contacts"),
        ("есть ли у аптеки Лаванда номер факса", "does Lavender Pharmacy have a fax number"),
        ("во сколько можно позвонить в аптеку Арника", "what time can I call Arnica Pharmacy"),
        ("покажи телефон аптеки Сирень отбой он у меня записан", "show me the number for Lilac Pharmacy scratch that I've got it written down"),
        ("не ищи телефон аптеки Вереск", "don't look up the phone number for Heather Pharmacy"),
    ),
    "mark_student_present": (
        ("отметь что Симона на уроке", "mark Simona present in class", ("симона", "simona")),
        ("Дамиан здесь поставь ему присутствие", "Damian is here put him down as present", ("дамиан", "damian")),
        ("запиши Раису в число присутствующих", "add Raisa to the list of students present", ("раису", "raisa")),
        ("в классном журнале отметь что Ильдар пришёл", "note in the class register that Ildar is here", ("ильдар", "ildar")),
        ("Геннадий на месте отметь в журнале", "Gennady is here mark that on the attendance sheet", ("геннадий", "gennady")),
        ("укажи что Милена присутствует на занятии", "record that Milena is in class", ("милена", "milena")),
        ("при перекличке отметь Элину как присутствующую", "mark Elina present on the roll", ("элину", "elina")),
        ("поставь Мирону отметку о присутствии на уроке", "put Miron down as attending this lesson", ("мирону", "miron")),
        ("проверь отмечена ли Симона как присутствующая", "check whether Simona is marked present"),
        ("сколько учеников сегодня на уроке", "how many students are in class today"),
        ("отметь что Мирон опоздал на занятие", "mark Miron late for class"),
        ("отправь родителям сообщение что Милена на уроке", "tell her parents that Milena is in class"),
        ("отметь что Ильдар здесь погоди я перепутал имена", "mark Ildar present wait I mixed up the names"),
        ("пока не отмечай присутствие Раисы", "don't mark Raisa present yet"),
    ),
    "mark_student_absent": (
        ("запиши Милену в журнале как отсутствующую", "mark Milena absent in the class register", ("милену", "milena")),
        ("на уроке нет Мирона отметь это", "Miron is missing from class make a note of it", ("мирона", "miron")),
        ("внеси Дамиана в список отсутствующих", "put Damian on the list of absentees", ("дамиана", "damian")),
        ("поставь Элине пропуск занятия", "put Elina down as absent from class", ("элине", "elina")),
        ("отметь отсутствие Геннадия на уроке", "record that Gennady is absent from this lesson", ("геннадия", "gennady")),
        ("Симона не пришла так и запиши в журнал", "Simona didn't show up note that in the attendance register", ("симона", "simona")),
        ("при перекличке отметь что Раисы нет", "mark Raisa absent when you take attendance", ("раисы", "raisa")),
        ("Ильдар сегодня отсутствует проставь в журнале", "Ildar is out today mark him absent on the roll", ("ильдар", "ildar")),
        ("сколько уроков пропустила Милена за месяц", "how many classes has Milena missed this month"),
        ("узнай почему сегодня нет Дамиана", "find out why Damian is absent today"),
        ("отметь что Элина вчера пропустила урок по уважительной причине", "mark yesterday's absence for Elina as excused"),
        ("покажи список отсутствующих на этом уроке", "show me the list of students absent from this class"),
        ("запиши Мирону пропуск хотя погоди он как раз заходит", "mark Miron absent actually hold on he's walking in now"),
        ("не ставь Ильдару пропуск урока", "don't mark Ildar absent from class"),
    ),
    "karaoke_key_up": (
        ("повысь тональность в караоке на 2 полутона", "raise the karaoke key by 2 semitones", 2),
        ("мне низко подними фонограмму на 4 полутона", "it's too low for me take the backing track up 4 semitones", 4),
        ("давай в караоке на 1 полутон выше", "let's go up 1 semitone in karaoke", 1),
        ("транспонируй минусовку на 5 полутонов вверх", "transpose the backing track up by 5 semitones", 5),
        ("в караоке сделай аккомпанемент выше на 3 полутона", "make the karaoke accompaniment 3 semitones higher", 3),
        ("подними на 7 полутонов тональность этой песни в караоке", "take the key of this karaoke song up 7 semitones", 7),
        ("могу спеть выше прибавь в караоке 6 полутонов", "I can sing higher bump the karaoke key up 6 semitones", 6),
        ("сдвинь тональность фонограммы в караоке вверх на 8 полутонов", "shift the karaoke backing track up 8 semitones", 8),
        ("на сколько полутонов мы уже подняли минусовку", "how many semitones have we raised the backing track so far"),
        ("сделай фонограмму в караоке громче на 3 деления", "turn the karaoke backing track up 3 notches in volume"),
        ("повысь на 2 полутона только мой голос в микрофоне", "raise just my voice on the mic by 2 semitones"),
        ("найди версию этой песни в более высокой тональности", "find a version of this song in a higher key"),
        ("в караоке на 3 полутона выше стой оставь эту тональность", "go up 3 semitones in karaoke wait keep this key"),
        ("не поднимай тональность минусовки на 2 полутона", "don't raise the backing track by 2 semitones"),
    ),
    "karaoke_key_down": (
        ("опусти тональность караоке на 3 полутона", "lower the karaoke key by 3 semitones", 3),
        ("высоко петь давай минусовку на 1 полутон ниже", "too high to sing let's drop the backing track 1 semitone", 1),
        ("транспонируй аккомпанемент вниз на 6 полутонов", "transpose the accompaniment down 6 semitones", 6),
        ("можешь понизить фонограмму в караоке на 2 полутона", "could you lower the karaoke backing track by 2 semitones", 2),
        ("в караоке снизь тональность на 4 полутона", "take the karaoke key down 4 semitones", 4),
        ("хочу спеть в караоке на 8 полутонов ниже", "I want to sing this karaoke song 8 semitones lower", 8),
        ("сдвинь тональность минусовки на 5 полутонов вниз", "shift the key of the backing track down 5 semitones", 5),
        ("на 7 полутонов пониже сделай эту песню в караоке", "bring this karaoke song down by 7 semitones", 7),
        ("верни исходную тональность фонограммы в караоке", "restore the original key of the karaoke backing track"),
        ("замедли минусовку на 5 процентов", "slow the backing track down by 5 percent"),
        ("в какой тональности сейчас песня в караоке", "what key is the karaoke song in now"),
        ("убавь эхо в караоке на 2 деления", "turn the karaoke echo down 2 notches"),
        ("опусти минусовку на 4 полутона нет я передумала", "drop the backing track by 4 semitones no I changed my mind"),
        ("не понижай тональность в караоке на 3 полутона", "don't take the karaoke key down 3 semitones"),
    ),
    "bread_slice_thickness": (
        ("выставь на хлеборезке толщину ломтика 12 миллиметров", "set the bread slicer to a slice thickness of 12 millimeters", 12),
        ("сделай ломтики хлеба толщиной по 8 миллиметров", "make each slice of bread 8 millimeters thick", 8),
        ("на хлеборезке выбери нарезку по 15 миллиметров", "select a 15 millimeter cut on the bread slicer", 15),
        ("хочу чтобы кусочки хлеба были толщиной 10 миллиметров", "I want my bread slices to be 10 millimeters thick", 10),
        ("для хлеба задай толщину нарезки 7 миллиметров", "set the bread slice thickness to 7 millimeters", 7),
        ("пусть хлеборезка режет ломтиками по 14 миллиметров", "have the bread slicer cut 14 millimeter slices", 14),
        ("настрой хлеборезку на ломтики в 9 миллиметров", "adjust the bread slicer for 9 millimeter slices", 9),
        ("18 миллиметров в толщину вот такие нужны ломти хлеба", "18 millimeters thick that's how I want the bread sliced", 18),
        ("какая сейчас стоит толщина ломтика на хлеборезке", "what slice thickness is the bread slicer set to"),
        ("сделай ломтики хлеба на 2 миллиметра тоньше", "make the bread slices 2 millimeters thinner"),
        ("нарежь сыр ломтиками по 4 миллиметра", "cut the cheese into 4 millimeter slices"),
        ("узнай максимальную толщину нарезки у этой хлеборезки", "find out the thickest slice this bread slicer can cut"),
        ("поставь толщину хлеба 10 миллиметров нет оставь как есть", "set bread thickness to 10 millimeters no leave it as it is"),
        ("не ставь на хлеборезке толщину 8 миллиметров", "don't set the bread slicer thickness to 8 millimeters"),
    ),
    "bread_slice_count": (
        ("на хлеборезке выставь 6 ломтиков", "set the bread slicer for 6 slices", 6),
        ("мне нужно 4 кусочка хлеба задай столько на хлеборезке", "I need 4 pieces of bread set the slicer for that many", 4),
        ("выбери на хлеборезке количество ломтиков 10", "select a slice count of 10 on the bread slicer", 10),
        ("пусть хлеборезка нарежет 3 ломтика", "have the bread slicer cut 3 slices", 3),
        ("задай нарезку хлеба на 8 кусочков", "set it to cut 8 slices of bread", 8),
        ("для тостов хватит 2 ломтиков столько и поставь на хлеборезке", "2 slices will do for toast set the bread slicer to that", 2),
        ("хлеборезку настрой на 12 ломтей", "program the bread slicer for 12 slices", 12),
        ("поставь на хлеборезке 5 кусочков пожалуйста", "please set the slicer to cut 5 pieces of bread", 5),
        ("сколько ломтиков уже нарезала хлеборезка", "how many slices has the bread slicer cut so far"),
        ("увеличь число ломтиков на хлеборезке на 3", "increase the slice count on the bread slicer by 3"),
        ("поджарь в тостере 2 ломтика хлеба", "toast 2 slices of bread in the toaster"),
        ("останови хлеборезку", "stop the bread slicer"),
        ("настрой хлеборезку на 6 ломтиков погоди сначала пересчитаю гостей", "set the bread slicer for 6 slices hold on let me count the guests first"),
        ("не выставляй 4 ломтика на хлеборезке", "don't set the bread slicer for 4 slices"),
    ),
    "log_dog_weight": (
        ("запиши что пёс Арчи весит 14 килограммов", "record that my dog Archie weighs 14 kilograms", ("арчи", "archie"), 14),
        ("в карточку Оскара внеси вес 26 кило", "enter a weight of 26 kilos in the profile for Oscar", ("оскара", "oscar"), 26),
        ("взвесили Стеллу отметь у неё 18 килограммов", "we weighed Stella log 18 kilograms for her", ("стеллу", "stella"), 18),
        ("обнови вес собаки Бенни теперь 9 килограммов", "update the weight for my dog Benny to 9 kilograms", ("бенни", "benny"), 9),
        ("у Рекса на весах 32 кило добавь замер в карточку", "Rex weighed in at 32 kilos add that to his profile", ("рекса", "rex"), 32),
        ("занеси в журнал вес Рози 7 килограммов", "log a weight of 7 kilograms for Rosie", ("рози", "rosie"), 7),
        ("Герда весит уже 23 килограмма запиши в дневник собаки", "Gerda is up to 23 kilograms put it in the dog diary", ("герда", "gerda"), 23),
        ("укажи в профиле пса по кличке Флинт вес 35 килограммов", "set the weight in the dog profile for Flint to 35 kilograms", ("флинт", "flint"), 35),
        ("какой вес записан в карточке Оскара", "what weight is on file for Oscar"),
        ("покажи график веса Стеллы за год", "show a chart of how much Stella weighed over the year"),
        ("поставь Рексу цель по весу 30 килограммов", "set a target weight of 30 kilograms for Rex"),
        ("удали последний результат взвешивания Рози", "delete the last weight entry for Rosie"),
        ("запиши вес Бенни 9 кило стой весы врут", "record 9 kilos for Benny wait the scale is off"),
        ("не записывай Герде вес 23 килограмма", "don't log a weight of 23 kilograms for Gerda"),
    ),
    "log_dog_height": (
        ("внеси рост Рекса в холке 61 сантиметр", "log the shoulder height of Rex as 61 centimeters", ("рекса", "rex"), 61),
        ("у Рози в холке 32 сантиметра отметь в карточке", "Rosie measures 32 centimeters at the shoulder note that in her profile", ("рози", "rosie"), 32),
        ("запиши что Герда выросла до 54 сантиметров в холке", "record that Gerda has grown to 54 centimeters at the shoulder", ("герда", "gerda"), 54),
        ("обнови в профиле собаки Флинт рост до 65 сантиметров", "update the height in the dog profile for Flint to 65 centimeters", ("флинт", "flint"), 65),
        ("замерили Арчи в холке занеси 43 сантиметра", "we measured Archie at the withers enter 43 centimeters", ("арчи", "archie"), 43),
        ("в карточке пса укажи что Оскар ростом 57 сантиметров", "put in the dog profile that Oscar is 57 centimeters tall", ("оскар", "oscar"), 57),
        ("добавь Стелле новый замер высоты в холке 49 сантиметров", "add a new shoulder height measurement of 49 centimeters for Stella", ("стелле", "stella"), 49),
        ("запиши в дневник собаки рост Бенни 36 сантиметров", "log a height of 36 centimeters in the dog diary for Benny", ("бенни", "benny"), 36),
        ("какой был рост у Арчи в прошлом месяце", "how tall was Archie last month"),
        ("запиши обхват груди Рекса 78 сантиметров", "record a chest measurement of 78 centimeters for Rex"),
        ("на сколько сантиметров выросла Герда", "how many centimeters has Gerda grown"),
        ("сравни рост в холке у Стеллы и Рози", "compare the shoulder heights of Stella and Rosie"),
        ("занеси рост Оскара 57 сантиметров отбой надо перемерить", "log a height of 57 centimeters for Oscar scratch that we need to measure again"),
        ("не вноси Флинту рост 65 сантиметров", "don't enter a height of 65 centimeters for Flint"),
    ),
    "flight_nonstop_filter": (
        ("в поиске билетов в Краков включи фильтр прямых рейсов", "turn on the nonstop filter for flights to Krakow", ("краков", "krakow"), True),
        ("до Бергена готов лететь и с пересадкой убери ограничение", "I'm fine with a layover to Bergen remove the nonstop restriction", ("бергена", "bergen"), False),
        ("в Вильнюс показывай только перелёты без пересадок", "only show me nonstop flights to Vilnius", ("вильнюс", "vilnius"), True),
        ("сними галочку только прямые для рейсов в Ниццу", "uncheck nonstop only for flights to Nice", ("ниццу", "nice"), False),
        ("отфильтруй рейсы в Куско оставь лишь прямые", "filter the flights to Cusco down to nonstop options", ("куско", "cusco"), True),
        ("верни в результаты поиска и рейсы в Дубровник с пересадкой", "include connecting flights to Dubrovnik in the results again", ("дубровник", "dubrovnik"), False),
        ("когда ищешь билеты в Эдинбург исключи варианты с пересадкой", "exclude flights with stops when looking for tickets to Edinburgh", ("эдинбург", "edinburgh"), True),
        ("отключи фильтр рейсов без пересадок до Салоников", "switch off the nonstop flights filter for Thessaloniki", ("салоников", "thessaloniki"), False),
        ("есть ли вообще прямые рейсы в Берген", "are there any nonstop flights to Bergen at all"),
        ("сколько лететь до Эдинбурга без пересадок", "how long is a nonstop flight to Edinburgh"),
        ("забронируй прямой рейс в Ниццу", "book a nonstop flight to Nice"),
        ("для перелёта в Вильнюс выбери пересадку в Варшаве", "choose a layover in Warsaw for the flight to Vilnius"),
        ("оставь в Краков только прямые рейсы хотя нет ничего не меняй", "keep only nonstop flights to Krakow actually leave the filters alone"),
        ("не убирай фильтр прямых рейсов до Куско", "don't remove the nonstop filter for flights to Cusco"),
    ),
    "flight_baggage_filter": (
        ("сними фильтр багажа при поиске авиабилетов в Куско", "remove the baggage filter from the flight search for Cusco", ("куско", "cusco"), False),
        ("до Эдинбурга оставь только авиабилеты с багажом в цене", "only keep fares to Edinburgh that include checked baggage", ("эдинбурга", "edinburgh"), True),
        ("в Ниццу показывай и тарифы без багажа", "show fares without checked bags to Nice as well", ("ниццу", "nice"), False),
        ("включи для рейсов в Краков фильтр багаж включён", "turn on the baggage included filter for flights to Krakow", ("краков", "krakow"), True),
        ("в поиске перелётов до Салоников убери требование включённого багажа", "drop the checked bag requirement when searching for flights to Thessaloniki", ("салоников", "thessaloniki"), False),
        ("скрой авиабилеты до Бергена где за чемодан надо доплачивать", "hide fares to Bergen that charge extra for a checked suitcase", ("бергена", "bergen"), True),
        ("верни в список рейсов до Вильнюса варианты с одной ручной кладью", "include fares with just hand luggage again for flights to Vilnius", ("вильнюса", "vilnius"), False),
        ("в Дубровник ищи только рейсы с включённым багажом", "search for flights to Dubrovnik only if checked luggage is included", ("дубровник", "dubrovnik"), True),
        ("входит ли багаж в мой билет до Кракова", "does my ticket to Krakow include checked baggage"),
        ("добавь чемодан к моему бронированию в Ниццу", "add a checked bag to my booking to Nice"),
        ("сколько стоит дополнительный багаж на рейс в Берген", "how much is extra baggage on the flight to Bergen"),
        ("покажи допустимый вес багажа на рейсе в Дубровник", "show the baggage weight allowance for the flight to Dubrovnik"),
        ("сними фильтр багажа до Вильнюса погоди я всё же беру чемодан", "remove the baggage filter for Vilnius wait I'm taking a suitcase after all"),
        ("не включай фильтр билетов с багажом до Эдинбурга", "don't turn on the baggage included filter for Edinburgh"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel34/menus-v1")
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
