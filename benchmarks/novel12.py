"""Paired RU/EN requests held out from experiment 12 development."""
import random

from benchmarks.catalog12 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "find_tv_remote": (
        ("помоги найти пульт от телевизора", "help me locate the TV remote"),
        ("пусть пульт телевизора запищит", "make the television remote beep"),
        ("включи поиск пульта на телевизоре", "activate the remote finder on the TV"),
        ("потерял пульт от телека вызови его", "I lost the TV remote can you ping it"),
        ("подай сигнал на телевизионный пульт", "sound the beeper on the TV remote"),
        ("хочу услышать где пульт телевизора", "let me hear where the TV remote is"),
        ("пульт от телевизора опять пропал включи пищалку", "the TV remote is missing again set off its buzzer"),
        ("позвони на пульт от телевизора", "ring the remote for my television"),
        ("найди пульт кондиционера", "locate the air conditioner remote"),
        ("покажи на карте где пульт от телевизора", "show the TV remote on a map"),
        ("сделай сигнал поиска пульта телевизора громче", "raise the volume of the TV remote finder"),
        ("подсвети кнопки на пульте телевизора", "light up the buttons on the TV remote"),
        ("включи поиск пульта от телевизора хотя нет он здесь", "ping the TV remote wait I found it"),
        ("не включай сигнал поиска пульта", "don't start the remote finder"),
    ),
    "silence_tv_remote": (
        ("отключи поиск пульта от телевизора", "switch off the TV remote finder"),
        ("пульт телевизора нашёлся убери писк", "I found the TV remote stop the beeping"),
        ("пусть пульт от телека перестанет пищать", "get the TV remote to stop chirping"),
        ("останови звуковой сигнал на телевизионном пульте", "silence the locator beep on the TV remote"),
        ("хватит искать телевизионный пульт", "quit looking for the TV remote"),
        ("выключи пищалку пульта телевизора", "turn the TV remote buzzer off"),
        ("пульт от телевизора уже у меня прекрати сигнал", "I've got the TV remote now cut the sound on it"),
        ("заверши поиск пульта телевизора", "end the search for my television remote"),
        ("отключи звук кнопок пульта", "disable key clicks on the remote"),
        ("убавь громкость сигнала поиска пульта", "make the remote finder beep more quietly"),
        ("выключи звук телевизора с пульта", "mute the TV using the remote"),
        ("останови поиск пульта через минуту", "stop the remote finder in a minute"),
        ("прекрати поиск пульта нет я передумал", "stop locating the TV remote actually never mind"),
        ("не выключай пищалку телевизионного пульта", "don't silence the TV remote buzzer"),
    ),
    "serve_ice_cubes": (
        ("выдай кубики льда из холодильника", "dispense ice cubes from the fridge"),
        ("насыпь в стакан лёд кубиками", "put some ice cubes in my glass"),
        ("мне порцию льда целыми кубиками", "give me a serving of whole ice cubes"),
        ("пусть холодильник выдаст кубики льда", "have the refrigerator drop a few ice cubes"),
        ("хочу лёд кубиками из диспенсера", "I'd like cubed ice from the dispenser"),
        ("добавь кубики льда в кружку", "drop ice cubes into my mug"),
        ("дай обычных ледяных кубиков", "get me some regular ice cubes"),
        ("из ледогенератора насыпь лёд кубиками", "serve cubed ice from the ice maker"),
        ("заморозь новую партию кубиков льда", "make a fresh batch of ice cubes"),
        ("выдай ровно два кубика льда", "dispense exactly two ice cubes"),
        ("узнай сколько кубиков осталось в холодильнике", "check how many ice cubes are left"),
        ("выдай воду с кубиками льда", "dispense water with cubed ice"),
        ("насыпь кубики льда ой не надо", "get me some cubed ice wait forget it"),
        ("не добавляй кубики льда", "do not add any ice cubes"),
    ),
    "serve_crushed_ice": (
        ("выдай дроблёный лёд из холодильника", "dispense crushed ice from the refrigerator"),
        ("насыпь ледяную крошку в стакан", "drop crushed ice into the glass"),
        ("дай порцию колотого льда", "give me a portion of crushed ice"),
        ("мне нужен измельчённый лёд из диспенсера", "I need crushed ice from the dispenser"),
        ("пусть холодильник насыплет мелкого колотого льда", "have the fridge serve finely crushed ice"),
        ("добавь в напиток лёд крошкой", "add some crushed ice to my drink"),
        ("хочу стакан колотого льда", "get me a glass of crushed ice"),
        ("из ледогенератора дай дроблёного льда", "send out crushed ice from the ice maker"),
        ("переключи диспенсер на колотый лёд по умолчанию", "make crushed ice the default dispenser setting"),
        ("насыпь три порции колотого льда", "dispense three servings of crushed ice"),
        ("очисти дробилку льда в холодильнике", "clean the ice crusher in the fridge"),
        ("выдай дроблёный лёд через пять минут", "serve crushed ice in five minutes"),
        ("дай ледяную крошку хотя нет отбой", "pour out crushed ice actually cancel that"),
        ("не выдавай колотый лёд", "don't dispense crushed ice"),
    ),
    "connect_headphones": (
        ("подключи наушники ритм к телефону", "connect the rhythm headphones to my phone", ("ритм","rhythm")),
        ("соедини телефон с гарнитурой луна", "link the phone to the moon headset", ("луна","moon")),
        ("хочу слушать телефон через наушники бриз", "I want my phone connected to the breeze earbuds", ("бриз","breeze")),
        ("на телефоне установи соединение с наушниками спорт", "get the sport headphones connected on my phone", ("спорт","sport")),
        ("подсоедини беспроводные наушники эхо", "hook up my echo wireless headphones", ("эхо","echo")),
        ("верни связь телефона с гарнитурой кедр", "reconnect my phone to the cedar headset", ("кедр","cedar")),
        ("пусть смартфон подключится к наушникам джаз", "have the smartphone connect to my jazz earbuds", ("джаз","jazz")),
        ("к телефону подключи наушники под названием волна", "connect the pair of headphones called wave to the phone", ("волна","wave")),
        ("подключи наушники ритм к компьютеру", "connect the rhythm headphones to my computer"),
        ("проверь подключена ли гарнитура луна", "check whether the moon headset is connected"),
        ("подключи колонку спорт к телефону", "connect the sport speaker to my phone"),
        ("подключай наушники эхо автоматически по утрам", "connect the echo earbuds automatically every morning"),
        ("подключи гарнитуру кедр нет забудь", "connect the cedar headset no forget it"),
        ("не подключай наушники джаз к телефону", "don't connect jazz headphones to the phone"),
    ),
    "disconnect_headphones": (
        ("отключи наушники волна от телефона", "disconnect the wave headphones from my phone", ("волна","wave")),
        ("разорви связь смартфона с гарнитурой луна", "break the connection between my smartphone and the moon headset", ("луна","moon")),
        ("отсоедини беспроводные наушники джаз", "disconnect my jazz wireless earbuds", ("джаз","jazz")),
        ("пусть телефон отключится от наушников спорт", "have my phone disconnect from the sport headphones", ("спорт","sport")),
        ("на телефоне заверши соединение с наушниками бриз", "end the phone connection to my breeze earbuds", ("бриз","breeze")),
        ("отцепи гарнитуру эхо от смартфона", "drop the echo headset connection on my phone", ("эхо","echo")),
        ("наушники ритм отключи от мобильного", "take the rhythm headphones off my phone's Bluetooth connection", ("ритм","rhythm")),
        ("прерви соединение телефона с гарнитурой кедр", "cut the link to the cedar headset on this phone", ("кедр","cedar")),
        ("удали наушники джаз из списка сопряжённых устройств", "forget the jazz headphones in my paired devices"),
        ("отключи микрофон гарнитуры кедр", "mute the microphone on the cedar headset"),
        ("отсоедини наушники волна от планшета", "disconnect wave headphones from the tablet"),
        ("отключи все устройства блютуз", "disconnect all Bluetooth devices"),
        ("отключи наушники спорт нет оставь подключёнными", "disconnect the sport headphones wait keep them connected"),
        ("не разрывай соединение с гарнитурой луна", "don't disconnect the moon headset"),
    ),
    "save_piano_preset": (
        ("сохрани настройки пианино как бархат", "save the piano settings as velvet", ("бархат","velvet")),
        ("запомни этот звук пианино под именем вечер", "remember this piano sound under the name evening", ("вечер","evening")),
        ("создай пресет джаз из текущего звучания пианино", "create a jazz preset from the current piano sound", ("джаз","jazz")),
        ("на цифровом пианино запиши пресет туман", "store a preset called mist on the digital piano", ("туман","mist")),
        ("назови этот звук пианино медь и сохрани", "save this piano tone with the name copper", ("медь","copper")),
        ("запиши параметры звука пианино в пресет сцена", "store the piano sound settings in the stage preset", ("сцена","stage")),
        ("пусть пианино запомнит этот тембр как утро", "have the piano remember this tone as morning", ("утро","morning")),
        ("сохрани нынешнее звучание клавиш под названием снег", "save the current piano voice as snow", ("снег","snow")),
        ("переименуй пресет пианино бархат в ночь", "rename the velvet piano preset to night"),
        ("запиши мелодию с пианино в файл вечер", "record my piano performance to a file called evening"),
        ("сохрани пресет туман на гитарном усилителе", "save the mist preset on my guitar amp"),
        ("экспортируй пресет пианино сцена на флешку", "export the stage piano preset to a USB drive"),
        ("сохрани звук пианино как снег нет отмени", "save the piano sound as snow actually cancel that"),
        ("не сохраняй пресет пианино медь", "don't store the copper piano preset"),
    ),
    "load_piano_preset": (
        ("загрузи пресет пианино вечер", "load the evening preset on the piano", ("вечер","evening")),
        ("верни на пианино сохранённое звучание бархат", "recall the saved velvet sound on the piano", ("бархат","velvet")),
        ("на цифровом пианино выбери пресет снег", "select snow from my digital piano presets", ("снег","snow")),
        ("примени к пианино настройки джаз", "apply the jazz settings to the piano", ("джаз","jazz")),
        ("переключи пианино на тембр медь", "switch my piano to the copper voice", ("медь","copper")),
        ("хочу играть со звуком из пресета утро", "I want to play with the morning piano preset", ("утро","morning")),
        ("вызови из памяти пианино набор туман", "bring up the mist sound from piano memory", ("туман","mist")),
        ("пусть пианино звучит как в пресете сцена", "set the piano sound to the stage preset", ("сцена","stage")),
        ("покажи настройки пресета пианино вечер", "show the settings in the evening piano preset"),
        ("удали пресет джаз из памяти пианино", "delete the jazz preset from piano memory"),
        ("загрузи пресет снег на синтезаторе", "load the snow preset on the synthesizer"),
        ("включи демонстрацию звучания пресета бархат", "preview the velvet preset without applying it"),
        ("выбери пресет сцена на пианино ой забудь", "select the stage preset on the piano wait never mind"),
        ("не применяй настройки туман на пианино", "do not recall the mist piano settings"),
    ),
    "washer_temperature": (
        ("выставь температуру стирки на 40 градусов", "set the wash temperature to 40 degrees", 40),
        ("на стиральной машине выбери тридцать градусов", "select thirty degrees on the washing machine", 30),
        ("стирай бельё при 60 градусах", "wash the laundry at sixty degrees", 60),
        ("для стирки мне нужна вода 20 градусов", "I want the wash water at 20 degrees", 20),
        ("пусть машинка стирает при 90 градусах", "have the washer run at 90 degrees", 90),
        ("поменяй нагрев воды в стиралке на сорок градусов", "change the washer water temperature to forty degrees", 40),
        ("температуру воды для стирки сделай 30 градусов", "make it 30 degrees for the wash cycle", 30),
        ("поставь в стиралке нагрев на пятьдесят градусов", "choose a fifty degree wash on the washer", 50),
        ("проверь температуру воды в стиралке", "check the washer water temperature"),
        ("увеличь температуру стирки на десять градусов", "raise the wash temperature by ten degrees"),
        ("настрой посудомойку на 60 градусов", "set the dishwasher to 60 degrees"),
        ("выбери стирку на 40 минут", "choose a 40 minute wash"),
        ("поставь стирку на 30 градусов нет забудь", "select a 30 degree wash actually forget it"),
        ("не выставляй температуру стирки на 90 градусов", "don't set a 90 degree wash"),
    ),
    "washer_spin_speed": (
        ("поставь отжим на 800 оборотов", "set the spin cycle to 800 rpm", 800),
        ("у стиральной машины выбери отжим 1200", "choose 1200 rpm for the washing machine spin", 1200),
        ("хочу отжим на 600 оборотах в минуту", "I want a spin speed of 600 revolutions per minute", 600),
        ("пусть машинка отжимает на 1000 оборотов", "have the washer spin at 1000 rpm", 1000),
        ("ограничь скорость отжима стиралки до 400 оборотов", "bring the washer spin speed down to 400 rpm", 400),
        ("в режиме отжима задай 1400 оборотов в минуту", "use 1400 revolutions a minute for the spin cycle", 1400),
        ("для белья выбери скорость отжима 900", "select 900 rpm when spinning the laundry", 900),
        ("скорость отжима поменяй на 700 оборотов", "change the spin setting to 700 rpm", 700),
        ("добавь 200 оборотов к отжиму", "increase the spin speed by 200 rpm"),
        ("сколько оборотов выставлено на отжиме", "what spin speed is currently selected"),
        ("включи повторный отжим", "run another spin cycle"),
        ("установи длительность отжима 8 минут", "set the spin cycle length to 8 minutes"),
        ("выбери отжим 600 оборотов нет я передумала", "set the spin speed to 600 rpm wait I changed my mind"),
        ("не ставь отжим на 1200 оборотов", "do not select 1200 rpm for the spin cycle"),
    ),
    "monitor_contrast": (
        ("установи контрастность монитора на 65", "set the monitor contrast to 65", 65),
        ("сделай контраст на экране пятьдесят", "put screen contrast at fifty", 50),
        ("на мониторе подними контрастность до 80", "bring the monitor contrast up to 80", 80),
        ("хочу уровень контраста картинки 42", "I want the picture contrast at 42 on my screen", 42),
        ("выбери на дисплее контрастность тридцать", "lower display contrast to thirty", 30),
        ("в настройках монитора выбери контраст семьдесят", "choose seventy for contrast in the monitor settings", 70),
        ("контраст на мониторе пусть будет 55", "make it 55 for contrast on the monitor", 55),
        ("поменяй значение контрастности экрана на девяносто", "change screen contrast to ninety", 90),
        ("прибавь десять к контрастности монитора", "add ten to the monitor contrast"),
        ("включи динамическую контрастность дисплея", "enable dynamic contrast on the display"),
        ("покажи текущий контраст монитора", "show the current monitor contrast"),
        ("поставь контраст фотографии на 65", "set the photo contrast to 65"),
        ("подними контраст экрана до 80 хотя нет отбой", "raise screen contrast to 80 actually never mind"),
        ("не меняй контрастность монитора на 50", "don't change the monitor contrast to 50"),
    ),
    "monitor_sharpness": (
        ("настрой резкость монитора на 45", "set the monitor sharpness to 45", 45),
        ("сделай чёткость картинки на экране шестьдесят", "make the screen sharpness sixty", 60),
        ("убавь резкость дисплея до 20", "reduce the display sharpness to 20", 20),
        ("на мониторе выбери резкость восемьдесят", "select eighty for sharpness on the monitor", 80),
        ("хочу резкость изображения на экране 35", "I want the screen's picture sharpness at 35", 35),
        ("подтяни чёткость монитора до 72", "bring the monitor sharpness up to 72", 72),
        ("для резкости на дисплее задай сорок", "choose forty as the display sharpness level", 40),
        ("уровень резкости монитора поменяй на 25", "change the picture sharpness on my monitor to 25", 25),
        ("повысь резкость монитора на 5 делений", "increase monitor sharpness by 5 levels"),
        ("узнай какая сейчас резкость на экране", "check the current screen sharpness"),
        ("выставь резкость камеры на 45", "set camera sharpness to 45"),
        ("верни заводскую настройку резкости монитора", "restore the factory default sharpness on the monitor"),
        ("сделай резкость дисплея 60 нет отмени", "set display sharpness to 60 no cancel that"),
        ("не выбирай резкость 20 на мониторе", "don't set monitor sharpness to 20"),
    ),
    "blinds_opening": (
        ("открой жалюзи терраса на 40 процентов", "open the terrace blind to 40 percent", ("терраса","terrace"),40),
        ("для жалюзи север задай открытие двадцать процентов", "set the north blind to twenty percent open", ("север","north"),20),
        ("жалюзи сад должны быть открыты на 75 процентов", "I want the garden blinds 75 percent open", ("сад","garden"),75),
        ("подними жалюзи балкон до отметки пятьдесят процентов", "raise the balcony blind to fifty percent open", ("балкон","balcony"),50),
        ("степень открытия жалюзи студия поставь на 35 процентов", "set the opening of the studio blind to 35 percent", ("студия","studio"),35),
        ("у жалюзи восток оставь открытыми десять процентов", "leave the east blinds ten percent open", ("восток","east"),10),
        ("пусть жалюзи мансарда откроются на 60 процентов", "have the attic blind open to 60 percent", ("мансарда","attic"),60),
        ("жалюзи холл приоткрой на пятнадцать процентов", "bring the lobby blinds to fifteen percent open", ("холл","lobby"),15),
        ("открой все жалюзи на 40 процентов", "open every blind to 40 percent"),
        ("в семь утра открой жалюзи холл на 80 процентов", "open the lobby blinds to 80 percent at seven tomorrow morning"),
        ("проверь насколько открыты жалюзи сад", "check how far the garden blinds are open"),
        ("останови подъём жалюзи терраса", "stop the terrace blind from moving"),
        ("открой жалюзи север на 20 процентов ой передумал", "open the north blind to 20 percent wait I changed my mind"),
        ("не открывай жалюзи балкон на 50 процентов", "don't open the balcony blind to 50 percent"),
    ),
    "blinds_tilt": (
        ("поверни планки жалюзи сад на угол 45 градусов", "set the garden blind slats to 45 degrees", ("сад","garden"),45),
        ("выставь наклон жалюзи север тридцать градусов", "adjust the north blind tilt to thirty degrees", ("север","north"),30),
        ("для жалюзи балкон выбери угол 15 градусов", "choose a 15 degree slat angle for the balcony blinds", ("балкон","balcony"),15),
        ("ламели жалюзи студия поставь под углом шестьдесят градусов", "tilt the studio blind slats to sixty degrees", ("студия","studio"),60),
        ("хочу наклон планок жалюзи холл 25 градусов", "I want the lobby blind slats tilted to 25 degrees", ("холл","lobby"),25),
        ("пусть у жалюзи восток будет угол сорок градусов", "give the east blinds a forty degree tilt", ("восток","east"),40),
        ("измени угол ламелей жалюзи терраса на 55 градусов", "change the terrace blind slat angle to 55 degrees", ("терраса","terrace"),55),
        ("наклони планки жалюзи мансарда до отметки 70 градусов", "move the attic blind slats to the 70 degree position", ("мансарда","attic"),70),
        ("увеличь угол жалюзи север ещё на 5 градусов", "add another 5 degrees to the north blind tilt"),
        ("наклони планки всех жалюзи на 30 градусов", "set the slat angle on all blinds to 30 degrees"),
        ("какой угол у планок жалюзи балкон", "what angle are the balcony blinds tilted at"),
        ("включи автоматический наклон жалюзи терраса по солнцу", "make the terrace blinds tilt automatically with the sun"),
        ("поставь наклон жалюзи сад 45 градусов нет забудь", "set the garden blinds to a 45 degree tilt no forget it"),
        ("не меняй угол жалюзи студия на 60 градусов", "don't set the studio blind tilt to 60 degrees"),
    ),
    "camera_night_vision": (
        ("включи ночное видение камеры ворота", "turn on night vision for the gate camera", ("ворота","gate"),True),
        ("на камере двор отключи ночной режим", "disable night mode on the yard camera", ("двор","yard"),False),
        ("пусть камера гараж видит в темноте", "enable night vision on the garage camera", ("гараж","garage"),True),
        ("убери инфракрасный режим с камеры крыльцо", "switch off infrared mode on the porch camera", ("крыльцо","porch"),False),
        ("активируй ночную съёмку на камере склад", "activate night mode for the warehouse camera", ("склад","warehouse"),True),
        ("выведи камеру сад из режима ночного видения", "take the garden camera out of night vision mode", ("сад","garden"),False),
        ("на камере вход мне нужно ночное видение", "I want night vision on the entrance camera", ("вход","entrance"),True),
        ("выключи ночную съёмку камеры парковка", "turn night vision off on the parking camera", ("парковка","parking"),False),
        ("проверь включено ли ночное видение камеры двор", "check if the yard camera has night vision enabled"),
        ("включай ночную съёмку камеры ворота после заката", "enable night mode on the gate camera after sunset"),
        ("увеличь яркость ночного изображения камеры склад", "brighten the night image from the warehouse camera"),
        ("отключи ночной режим на всех камерах", "disable night vision on all cameras"),
        ("включи ночное видение камеры гараж хотя нет я передумал", "enable night vision on the garage camera actually never mind"),
        ("не выключай ночную съёмку на камере вход", "don't turn off night mode on the entrance camera"),
    ),
    "camera_date_stamp": (
        ("скрой дату на изображении с камеры сад", "hide the date on the garden camera feed", ("сад","garden"),False),
        ("включи штамп даты на камере вход", "turn on the date stamp for the entrance camera", ("вход","entrance"),True),
        ("убери дату с видео камеры ворота", "remove the date overlay on the gate camera video", ("ворота","gate"),False),
        ("пусть камера парковка ставит дату на кадре", "have the parking camera put the date on screen", ("парковка","parking"),True),
        ("отключи отображение даты для камеры двор", "disable the date display on the yard camera", ("двор","yard"),False),
        ("хочу видеть дату поверх картинки с камеры крыльцо", "show the date over the porch camera picture", ("крыльцо","porch"),True),
        ("на камере склад выключи печать даты", "turn off date stamping on the warehouse camera", ("склад","warehouse"),False),
        ("добавь отметку даты в кадр камеры гараж", "add a date overlay to the garage camera feed", ("гараж","garage"),True),
        ("измени формат даты камеры гараж", "change the date format on the garage camera"),
        ("перемести дату на камере крыльцо в левый угол", "move the date to the left corner on the porch camera"),
        ("включи показ времени на камере вход", "turn on the time display on the entrance camera"),
        ("поставь дату на записи со всех камер", "add the date stamp to every camera feed"),
        ("включи дату на камере двор нет отбой", "show the date on the yard camera wait cancel that"),
        ("не убирай дату на камере склад", "don't remove the warehouse camera date stamp"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel12/menus-v1")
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
