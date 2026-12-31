"""Paired RU/EN requests held out from experiment 18 development."""
import random

from benchmarks.catalog18 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "like_current_post": (
        ("поставь лайк этому посту", "like this post"),
        ("отметь эту публикацию как понравившуюся", "mark this post as liked"),
        ("нажми сердечко под постом", "tap the heart under this post"),
        ("лайкни запись которую я сейчас читаю", "give the post I'm reading a like"),
        ("оставь лайк под этой публикацией", "leave a like on this post"),
        ("у этой записи нажми нравится", "hit like on this update"),
        ("поставь этому посту сердечко", "give this post a heart"),
        ("в ленте лайкни текущий пост", "like the current post in my feed"),
        ("сними лайк с поста", "unlike this post"),
        ("кто лайкнул эту запись", "who liked this post"),
        ("лайкни первый комментарий под записью", "like the first comment on the post"),
        ("подпишись на автора этого поста", "follow the author of this post"),
        ("поставь лайк под постом хотя нет забудь", "like this post on second thought forget it"),
        ("не лайкай эту запись", "don't like this post"),
    ),
    "bookmark_current_post": (
        ("добавь этот пост в закладки", "bookmark this post"),
        ("сохрани эту запись в избранное", "save this post to my favorites"),
        ("хочу вернуться к публикации позже сохрани её", "save this post so I can come back to it later"),
        ("нажми значок закладки под постом", "tap the bookmark icon below the post"),
        ("кинь эту запись в сохранённые", "put this post in my saved items"),
        ("пусть текущая публикация будет в моих закладках", "add the current post to my bookmarks"),
        ("сохрани пост из ленты для себя", "save this feed post privately"),
        ("пометь эту запись закладкой", "stick a bookmark on this post"),
        ("удали пост из моих закладок", "remove this post from my bookmarks"),
        ("покажи сохранённые записи", "show my saved posts"),
        ("поделись этим постом с друзьями", "share this post with friends"),
        ("скачай видео из этой публикации", "download the video in this post"),
        ("сохрани запись в закладках нет уже не нужно", "bookmark the post no never mind"),
        ("не сохраняй этот пост в избранное", "don't save this post to my favorites"),
    ),
    "empty_recycle_bin": (
        ("очисти корзину на компьютере", "empty the recycle bin on my computer"),
        ("удали навсегда всё из корзины", "permanently delete everything in the trash"),
        ("освободи место очистив корзину", "free up space by emptying the trash"),
        ("сотри все файлы в корзине", "erase all the files in the recycle bin"),
        ("давай избавимся от содержимого корзины на ноутбуке", "get rid of everything in my laptop trash"),
        ("нажми очистить корзину на рабочем столе", "click empty recycle bin on the desktop"),
        ("всё что в корзине удали окончательно", "discard all trashed items for good"),
        ("на компьютере выкинь весь мусор из корзины", "clear out the computer trash completely"),
        ("открой корзину на компьютере", "open the recycle bin"),
        ("сколько места занимает корзина", "how much space does the trash use"),
        ("в корзине удали только старые фотографии", "delete only old photos from the trash"),
        ("очищай корзину каждую неделю", "empty the recycle bin every week"),
        ("сотри всё из корзины нет стой погоди", "empty the trash no wait hold on"),
        ("не очищай корзину на компьютере", "don't empty the recycle bin on my computer"),
    ),
    "restore_recycle_bin": (
        ("восстанови всё из корзины", "restore everything from the recycle bin"),
        ("верни на место все файлы из корзины", "put all trashed files back where they were"),
        ("достань из корзины всё что я удалил", "recover everything I deleted into the trash"),
        ("на компьютере верни содержимое корзины обратно", "bring back all the items in my computer trash"),
        ("в корзине нажми восстановить все объекты", "click restore all items in the recycle bin"),
        ("раскидай всё из корзины по исходным папкам", "put everything in the trash back in its original folders"),
        ("хочу вернуть все удалённые файлы из корзины", "I want every deleted file in the recycle bin restored"),
        ("отмени удаление всего что лежит в корзине", "undo deletion for every item in the trash"),
        ("верни только последний файл из корзины", "restore just the last file from the trash"),
        ("найди в корзине документы", "find documents in the recycle bin"),
        ("восстанови файлы из резервной копии", "recover files from my backup"),
        ("покажи что в корзине можно восстановить", "show what I can restore from the trash"),
        ("верни всё из корзины ой нет не надо", "restore the whole recycle bin actually never mind"),
        ("не восстанавливай файлы из корзины", "don't recover the files from the trash"),
    ),
    "translate_selection": (
        ("переведи выделенный текст на французский", "translate the selected text into French", ("французский", "french")),
        ("хочу перевод выделения на испанский", "give me the selection in Spanish", ("испанский", "spanish")),
        ("покажи на итальянском то что я выделил", "show what I selected in Italian", ("итальянском", "italian")),
        ("для выделенного фрагмента нужен перевод на немецкий", "I need the highlighted passage translated into German", ("немецкий", "german")),
        ("переведи на японский выделенную строчку", "translate the line I selected into Japanese", ("японский", "japanese")),
        ("как будет на китайском текст который я выделила", "what's the text I highlighted in Chinese", ("китайском", "chinese")),
        ("перевод выделенного абзаца на турецкий пожалуйста", "translate the selected paragraph to Turkish please", ("турецкий", "turkish")),
        ("дай перевод на польский того что выделено", "give me a Polish translation of the highlighted text", ("польский", "polish")),
        ("переведи весь сайт на немецкий", "translate the entire website into German"),
        ("определи язык выделенного текста", "identify the language of the selection"),
        ("перепиши выделенный текст короче", "shorten the selected text"),
        ("проверь орфографию выделенного фрагмента на польском", "check the spelling of the selected Polish passage"),
        ("переведи выделение на турецкий нет уже не нужно", "translate the selection into Turkish no never mind"),
        ("не переводи выделенный текст на японский", "don't translate the highlighted text into Japanese"),
    ),
    "translate_live_speech": (
        ("переводи мою речь на немецкий в реальном времени", "translate my speech into German as I speak", ("немецкий", "german")),
        ("включи синхронный перевод на французский", "turn on live interpreting into French", ("французский", "french")),
        ("переводи на испанский всё что слышишь через микрофон", "translate everything you hear on the mic into Spanish", ("испанский", "spanish")),
        ("пока я говорю переводи на японский", "interpret into Japanese while I'm talking", ("японский", "japanese")),
        ("начни переводить разговор на польский на ходу", "start translating our conversation into Polish live", ("польский", "polish")),
        ("запусти перевод речи с микрофона на китайский", "start live microphone translation to Chinese", ("китайский", "chinese")),
        ("хочу живой перевод разговора на турецкий", "I'd like live Turkish interpretation of our conversation", ("турецкий", "turkish")),
        ("сразу переводи на итальянский всё что я скажу", "translate whatever I say straight into Italian", ("итальянский", "italian")),
        ("выключи синхронный перевод на немецкий", "stop live German translation"),
        ("переведи вчерашнюю запись разговора на турецкий", "translate yesterday's recording into Turkish"),
        ("запиши мою речь с микрофона", "record my speech through the microphone"),
        ("покажи историю переводов на испанский", "show my Spanish translation history"),
        ("включи синхронный перевод на польский хотя нет отбой", "start live Polish interpretation actually cancel that"),
        ("не запускай перевод речи на французский", "don't turn on live speech translation into French"),
    ),
    "bank_buy_rate": (
        ("почём банк покупает евро", "how much does the bank pay for euros", ("евро", "euros")),
        ("по какому курсу я могу сдать доллары банку", "what rate can I get selling dollars to the bank", ("доллары", "dollars")),
        ("проверь курс покупки юаня банком", "check the bank's buying rate for yuan", ("юаня", "yuan")),
        ("за сколько банк возьмёт у меня фунты", "what will the bank give me for my pounds", ("фунты", "pounds")),
        ("скажи курс если я продам банку франки", "tell me the rate if I sell francs to the bank", ("франки", "francs")),
        ("мне нужно сдать иены какой у банка курс", "I want to sell yen what's the bank buying rate", ("иены", "yen")),
        ("по какой цене банк сейчас скупает кроны", "what price is the bank buying crowns at", ("кроны", "crowns")),
        ("узнай сколько банк платит за песо", "find out how much the bank pays for pesos", ("песо", "pesos")),
        ("какой вчера был курс покупки евро", "what was yesterday's euro buying rate"),
        ("продай банку сто долларов", "sell a hundred dollars to the bank"),
        ("покажи график курса франка за месяц", "show a monthly chart of the franc exchange rate"),
        ("предупреди когда вырастет курс покупки юаня", "alert me when the buying rate for yuan rises"),
        ("почём банк берёт песо нет забудь", "what does the bank pay for pesos actually forget it"),
        ("не проверяй курс покупки евро банком", "don't check the bank's buying rate for euros"),
    ),
    "bank_sell_rate": (
        ("почём банк продаёт доллары", "how much does the bank charge for dollars", ("доллары", "dollars")),
        ("по какому курсу можно купить евро в банке", "what rate do I get buying euros from the bank", ("евро", "euros")),
        ("покажи курс продажи фунта банком", "show the bank's selling rate for pounds", ("фунта", "pounds")),
        ("хочу купить иены сколько просит банк", "I want to buy yen what's the bank asking", ("иены", "yen")),
        ("узнай за сколько банк мне продаст юани", "find out what the bank sells yuan for", ("юани", "yuan")),
        ("какой курс у банка на продажу песо", "what's the bank's sell rate for pesos", ("песо", "pesos")),
        ("сколько стоят франки если покупать у банка", "how much do francs cost if I buy them from the bank", ("франки", "francs")),
        ("скажи цену по которой банк продаёт кроны", "tell me the rate at which the bank sells crowns", ("кроны", "crowns")),
        ("купи в банке 200 евро", "buy 200 euros from the bank"),
        ("какая комиссия за покупку фунтов", "what fees apply when buying pounds"),
        ("сравни курс продажи доллара у трёх банков", "compare dollar selling rates across three banks"),
        ("есть в отделении наличные иены", "does the branch have yen in cash"),
        ("скажи почём банк продаёт юани нет я уже знаю", "tell me what the bank charges for yuan never mind I know"),
        ("не узнавай курс продажи франка", "don't look up the selling rate for francs"),
    ),
    "square_number": (
        ("возведи 12 в квадрат", "square 12 for me", 12),
        ("сколько будет пять в квадрате", "what's five squared", 5),
        ("найди квадрат числа 81", "find the square of 81", 81),
        ("умножь 16 само на себя", "multiply 16 by itself", 16),
        ("посчитай мне девять во второй степени", "calculate nine to the second power", 9),
        ("36 в квадрате это сколько", "how much is 36 squared", 36),
        ("вычисли квадрат числа 64", "work out the square of 64", 64),
        ("на калькуляторе возведи 25 во вторую степень", "use the calculator to raise 25 to the second power", 25),
        ("возведи 12 в куб", "cube 12"),
        ("посчитай сумму квадратов трёх и пяти", "add the squares of three and five"),
        ("умножь 16 на два", "multiply 16 by two"),
        ("объясни что значит возвести в квадрат", "explain what squaring a number means"),
        ("посчитай квадрат 81 хотя нет забудь", "square 81 actually forget it"),
        ("не возводи 25 в квадрат", "don't square 25"),
    ),
    "square_root": (
        ("извлеки квадратный корень из 36", "take the square root of 36", 36),
        ("сколько будет корень из 81", "what's the square root of 81", 81),
        ("найди мне корень квадратный из 25", "find me the square root of 25", 25),
        ("вычисли на калькуляторе корень из 16", "calculate the square root of 16 on the calculator", 16),
        ("какой квадратный корень у числа 64", "which number is the square root of 64", 64),
        ("корень из 144 это сколько", "how much is the square root of 144", 144),
        ("под корнем 49 посчитай", "work out 49 under the square root sign", 49),
        ("дай значение квадратного корня из 100", "give me the value of the square root of 100", 100),
        ("найди кубический корень из 64", "find the cube root of 64"),
        ("прибавь пять к корню из 36", "add five to the square root of 36"),
        ("как на бумаге извлечь квадратный корень", "how do I find square roots on paper"),
        ("реши уравнение где квадрат икса равен 16", "solve the equation x squared equals 16"),
        ("извлеки корень из 49 ой я уже посчитал", "take the square root of 49 never mind I got it"),
        ("не вычисляй корень из 144", "don't calculate the square root of 144"),
    ),
    "set_fan_speed": (
        ("поставь вентилятор на скорость три", "set the fan to speed three", 3),
        ("на напольном вентиляторе выбери обдув 5", "choose airflow level 5 on the standing fan", 5),
        ("сделай скорость вентилятора два", "make the fan speed two", 2),
        ("пусть вентилятор дует на уровне четыре", "have the fan blow at level four", 4),
        ("убавь скорость напольного вентилятора до 1", "bring the standing fan speed down to 1", 1),
        ("мощность обдува вентилятора выставь на 6", "set the fan power to 6", 6),
        ("настрой вентилятор на скорость семь", "give me fan speed seven", 7),
        ("подними уровень обдува вентилятора до 8", "turn the fan speed up to 8", 8),
        ("прибавь вентилятору одну скорость", "turn the fan up one speed"),
        ("отключи вентилятор через 5 минут", "turn off the fan in 5 minutes"),
        ("включи ночной режим вентилятора", "switch the fan to night mode"),
        ("на какой скорости сейчас вентилятор", "what speed is the fan on now"),
        ("выбери скорость вентилятора 3 нет оставь как есть", "choose fan speed 3 no leave it alone"),
        ("не ставь вентилятор на скорость семь", "don't set the fan speed to seven"),
    ),
    "set_fan_swing": (
        ("установи угол поворота вентилятора 90 градусов", "set the fan oscillation angle to 90 degrees", 90),
        ("пусть вентилятор качается в пределах 45 градусов", "make the fan sweep through 45 degrees", 45),
        ("выбери для вентилятора сектор обдува шестьдесят градусов", "choose a sixty degree swing for the fan", 60),
        ("размах поворота напольного вентилятора сделай 120 градусов", "give the standing fan a 120 degree sweep", 120),
        ("настрой вентилятор на поворот из стороны в сторону на тридцать градусов", "set the fan to swing side to side through thirty degrees", 30),
        ("уменьши угол качания вентилятора до 60 градусов", "reduce the fan swing angle to 60 degrees", 60),
        ("расширь сектор поворота вентилятора до 90 градусов", "widen the fan sweep to 90 degrees", 90),
        ("на вентиляторе поставь угол колебаний 75 градусов", "put the fan oscillation range at 75 degrees", 75),
        ("поверни вентилятор влево на 30 градусов", "point the fan 30 degrees to the left"),
        ("наклони вентилятор вниз на 15 градусов", "tilt the fan down 15 degrees"),
        ("останови качание вентилятора", "stop the fan swinging"),
        ("увеличь угол качания вентилятора ещё на 10 градусов", "increase the fan swing angle by another 10 degrees"),
        ("поставь поворот вентилятора 90 градусов стоп не надо", "set fan oscillation to 90 degrees wait never mind"),
        ("не меняй угол качания вентилятора на 60 градусов", "don't change the fan sweep to 60 degrees"),
    ),
    "reserve_table_now": (
        ("забронируй на сейчас столик на 4 в ресторане Олива", "reserve a table for 4 at Olive right now", ("олива", "olive"), 4),
        ("закажи в кафе Бриз столик на 2 человека", "book a table for 2 at Breeze", ("бриз", "breeze"), 2),
        ("в ресторане Лимон забронируй стол на три человека", "book a table for three at Lemon", ("лимон", "lemon"), 3),
        ("хочу сейчас забронировать столик в кафе Мята на 5 человек", "I'd like a table booked now at Mint for 5 people", ("мята", "mint"), 5),
        ("закажи стол на шесть персон в ресторане Кедр", "reserve a table for six at Cedar", ("кедр", "cedar"), 6),
        ("нас семь нужна бронь столика в кафе Бамбук", "there are seven of us book a table at Bamboo", ("бамбук", "bamboo"), 7),
        ("попроси в ресторане Арка придержать нам стол на 2", "have Arch hold a table for 2 for us", ("арка", "arch"), 2),
        ("в кафе Парус оформи бронь на четыре человека прямо сейчас", "make a reservation at Sail for four right now", ("парус", "sail"), 4),
        ("много свободных столиков в кафе Бриз", "how many tables are free at Breeze"),
        ("отмени бронь столика на 4 в ресторане Олива", "cancel the reservation for 4 at Olive"),
        ("на завтра забронируй столик на 3 в кафе Парус", "reserve a table for 3 at Sail for tomorrow"),
        ("покажи меню ресторана Кедр", "show the menu at Cedar"),
        ("закажи столик на пять в кафе Мята нет отбой", "book a table for five at Mint wait cancel that"),
        ("не бронируй стол на 6 в ресторане Арка", "don't reserve a table for 6 at Arch"),
    ),
    "join_table_waitlist": (
        ("добавь нас в лист ожидания кафе Мята нас пять", "add us to the Mint waitlist there are five of us", ("мята", "mint"), 5),
        ("поставь в очередь за столиком на 2 в ресторане Арка", "put us in line for a table for 2 at Arch", ("арка", "arch"), 2),
        ("запиши в очередь ресторана Кедр шесть человек", "join the Cedar waiting list for six people", ("кедр", "cedar"), 6),
        ("в кафе Парус встань за нас в очередь нас 4", "get in line at Sail for our party of 4", ("парус", "sail"), 4),
        ("хочу попасть в список ожидания ресторана Олива на четыре места", "I want on the Olive waitlist for four seats", ("олива", "olive"), 4),
        ("в кафе Бамбук добавь 7 человек в очередь на столик", "queue up for a table at Bamboo for 7 people", ("бамбук", "bamboo"), 7),
        ("нас 3 можем подождать запиши в очередь ресторана Лимон", "we're a party of 3 put us on the Lemon waitlist", ("лимон", "lemon"), 3),
        ("внеси нас в лист ожидания кафе Бриз на 2 человека", "get us on the waiting list at Breeze for 2", ("бриз", "breeze"), 2),
        ("сколько ждать столик на 4 в ресторане Олива", "how long is the wait for 4 at Olive"),
        ("убери нас из листа ожидания кафе Бриз", "take us off the waitlist at Breeze"),
        ("какой у нас номер в очереди ресторана Арка", "where are we on the Arch waiting list"),
        ("поменяй число гостей в листе ожидания кафе Мята на 4", "change our party size on the Mint waitlist to 4"),
        ("поставь в очередь ресторана Лимон на 3 нет мы уходим", "join the Lemon waitlist for 3 no we're leaving"),
        ("не записывай нас в очередь кафе Бамбук на 7 человек", "don't join the waiting list at Bamboo for 7"),
    ),
    "album_cloud_backup": (
        ("включи резервное копирование фотоальбома Море в облако", "enable cloud backup for the Sea photo album", ("море", "sea"), True),
        ("отключи облачную копию альбома Весна", "turn off cloud backup for the Spring album", ("весна", "spring"), False),
        ("автоматически сохраняй в облаке фотографии из альбома Сад", "automatically back up pictures from the Garden album to the cloud", ("сад", "garden"), True),
        ("перестань делать резервные копии фотоальбома Каникулы в облаке", "stop backing up the Holidays album to the cloud", ("каникулы", "holidays"), False),
        ("для альбома Дети настрой автоматическое копирование в облако", "set up automatic cloud backup for the Kids album", ("дети", "kids"), True),
        ("убери фотоальбом Горы из облачного резервного копирования", "exclude the Mountains album from cloud backups", ("горы", "mountains"), False),
        ("пусть новые фото альбома Поход попадают в резервную копию", "include new photos from the Hiking album in cloud backups", ("поход", "hiking"), True),
        ("выключи автозагрузку в облако для альбома Закаты", "disable automatic cloud uploads for the Sunsets album", ("закаты", "sunsets"), False),
        ("восстанови альбом Сад из облака", "recover the Garden album from the cloud"),
        ("удали резервную копию альбома Море", "delete the backup of the Sea album"),
        ("когда делали резервную копию альбома Горы", "when was the Mountains album last backed up"),
        ("скачай фотоальбом Поход из облака", "download the Hiking album from the cloud"),
        ("включи облачное копирование альбома Дети нет передумала", "enable cloud backup for Kids actually I changed my mind"),
        ("не отключай резервные копии фотоальбома Весна", "don't disable cloud backup for the Spring album"),
    ),
    "album_link_sharing": (
        ("разреши просмотр альбома Сад по ссылке", "allow viewing the Garden album by link", ("сад", "garden"), True),
        ("закрой доступ по ссылке к фотоальбому Дети", "disable link access to the Kids album", ("дети", "kids"), False),
        ("открой альбом Весна всем у кого есть ссылка", "let anyone with the link view the Spring album", ("весна", "spring"), True),
        ("выключи общий доступ по ссылке для альбома Море", "turn off link sharing for the Sea album", ("море", "sea"), False),
        ("сделай фотоальбом Горы доступным по ссылке", "make the Mountains photo album accessible via link", ("горы", "mountains"), True),
        ("запрети просмотр фотографий альбома Поход по общей ссылке", "block viewing photos from the Hiking album through the shared link", ("поход", "hiking"), False),
        ("включи доступ по ссылке для альбома Закаты", "enable link sharing on the Sunsets album", ("закаты", "sunsets"), True),
        ("пусть ссылка на альбом Каникулы перестанет работать", "make the shared link to the Holidays album stop working", ("каникулы", "holidays"), False),
        ("скопируй ссылку на альбом Дети", "copy the link to the Kids album"),
        ("отправь маме ссылку на фотоальбом Море", "send mom the link to the Sea photo album"),
        ("разреши редактирование альбома Весна по ссылке", "allow editing the Spring album through the link"),
        ("кто открывал альбом Закаты по ссылке", "who accessed the Sunsets album by link"),
        ("закрой доступ по ссылке к альбому Поход стой отмени", "disable link sharing on Hiking wait cancel that"),
        ("не включай доступ по ссылке к фотоальбому Горы", "don't enable link sharing for the Mountains album"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel18/menus-v1")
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
