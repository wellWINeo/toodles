"""Paired RU/EN requests held out from experiment 25 development."""
import random

from benchmarks.catalog25 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "map_center_here": (
        ("поставь моё местоположение в центр карты", "center the map on my location"),
        ("верни карту туда где я сейчас", "bring the map back to where I am"),
        ("покажи меня в середине карты", "show me in the middle of the map"),
        ("сдвинь карту на мою текущую позицию", "move the map to my current position"),
        ("найди меня на карте и отцентрируй", "find me on the map and center it"),
        ("хочу снова видеть свою точку в центре", "I want my dot back in the center of the map"),
        ("на карте перейди к моему положению", "jump to my position on the map"),
        ("совмести центр карты с моими координатами", "line up the map center with my coordinates"),
        ("сохрани мою текущую позицию на карте", "save my current position on the map"),
        ("поделись моими координатами", "share my current coordinates"),
        ("приблизь карту в два раза", "zoom the map in twice as far"),
        ("поставь мой дом в центр карты", "center the map on my home"),
        ("перейди на карте ко мне нет не надо", "bring the map to me no never mind"),
        ("не центрируй карту на моей позиции", "don't center the map on my position"),
    ),
    "map_north_up": (
        ("разверни карту севером вверх", "turn the map so north is up"),
        ("поставь на карте север наверх", "put north at the top of the map"),
        ("хочу чтобы север был сверху на карте", "I want north pointing up on the map"),
        ("верни карте ориентацию по северу", "reset the map to north up"),
        ("поверни карту так чтобы сверху был север", "rotate the map to put north at the top"),
        ("сориентируй карту верхним краем на север", "align the top edge of the map with north"),
        ("карта пусть север смотрит вверх", "map make north point straight up"),
        ("выровняй карту по направлению на север", "align the map to face north"),
        ("поверни карту по ходу движения", "rotate the map to match my direction of travel"),
        ("передвинь карту чуть севернее", "pan the map a little farther north"),
        ("где на карте север", "which way is north on the map"),
        ("заблокируй вращение карты", "lock map rotation"),
        ("разверни карту на север нет оставь как есть", "turn the map north actually leave it as it is"),
        ("не поворачивай карту севером вверх", "don't rotate the map to north up"),
    ),
    "save_mail_draft": (
        ("сохрани это письмо в черновиках", "save this email in drafts"),
        ("оставь текущее письмо как черновик", "keep the current email as a draft"),
        ("хочу дописать потом сохрани черновик письма", "I'll finish writing later save an email draft"),
        ("отложи письмо в папку черновиков", "put the email aside in the drafts folder"),
        ("пока не отправляй сохрани это письмо в черновиках", "don't send it yet save this email as a draft"),
        ("запиши то что я набрал как почтовый черновик", "save what I've typed as a mail draft"),
        ("сохрани письмо буду редактировать позже", "save the email so I can edit it later"),
        ("сделай из этого письма черновик", "make a draft of this email"),
        ("удали черновик письма", "discard the email draft"),
        ("покажи последний черновик в почте", "show my latest mail draft"),
        ("создай копию черновика", "make a copy of the draft"),
        ("открой папку с черновиками писем", "open the mail drafts folder"),
        ("оставь это письмо в черновиках нет отбой", "keep this email as a draft no cancel that"),
        ("не сохраняй письмо в черновиках", "don't save the email as a draft"),
    ),
    "send_composed_mail": (
        ("отправь это письмо сейчас", "send this email right now"),
        ("отошли письмо всем указанным получателям", "send the email to all the listed recipients"),
        ("всё готово нажми отправить в почте", "it's ready hit send in the mail app"),
        ("можешь уже отправлять то письмо что я написал", "go ahead and send the email I wrote"),
        ("пусть это письмо уйдёт прямо сейчас", "have this email go out immediately"),
        ("доставь текущее письмо адресатам", "deliver the current email to its recipients"),
        ("закончил писать отправляй письмо", "I'm done writing send the email"),
        ("хочу отослать составленное письмо", "I'd like to send the composed message by email"),
        ("отправь это письмо завтра утром", "send this email tomorrow morning"),
        ("покажи кому я отправляю письмо", "show me who I'm sending this email to"),
        ("проверь орфографию перед отправкой письма", "check the spelling before sending the email"),
        ("отмени отправку последнего письма", "undo sending the last email"),
        ("отправляй письмо стой забыл вложение", "send the email wait I forgot the attachment"),
        ("не отправляй это письмо", "don't send this email"),
    ),
    "store_item_price": (
        ("сколько стоит молоко в этом магазине", "how much is milk at this store", ("молоко", "milk")),
        ("узнай цену на бананы", "check the price of bananas", ("бананы", "bananas")),
        ("почём сейчас кофе в выбранном магазине", "what's the current price of coffee in this store", ("кофе", "coffee")),
        ("покажи ценник на сахар", "show me the price tag for sugar", ("сахар", "sugar")),
        ("во сколько мне обойдётся хлеб", "what will bread cost me", ("хлеб", "bread")),
        ("по какой цене продают рис", "what price is rice selling for", ("рис", "rice")),
        ("интересует стоимость йогурта в магазине", "I'd like the price of yogurt at the shop", ("йогурта", "yogurt")),
        ("посмотри какая сейчас цена на сыр", "look up what cheese costs right now", ("сыр", "cheese")),
        ("сравни цены на молоко в соседних магазинах", "compare milk prices at nearby stores"),
        ("какая была цена на кофе вчера", "what was the price of coffee yesterday"),
        ("предупреди если подешевеет сахар", "notify me if sugar gets cheaper"),
        ("есть ли скидка на бананы", "are bananas on sale"),
        ("посмотри цену на рис хотя нет забудь", "look up the rice price actually forget it"),
        ("не узнавай сколько стоит сыр", "don't check what cheese costs"),
    ),
    "store_item_availability": (
        ("есть ли в магазине кофе", "does the shop have coffee in stock", ("кофе", "coffee")),
        ("проверь наличие сыра", "check if cheese is available", ("сыра", "cheese")),
        ("посмотри остался ли на полках хлеб", "see whether there's any bread left on the shelves", ("хлеб", "bread")),
        ("можно ли сейчас купить молоко в этом магазине", "can I buy milk in this store right now", ("молоко", "milk")),
        ("бананы ещё есть в продаже", "are bananas still in stock", ("бананы", "bananas")),
        ("в выбранном магазине не закончился рис", "is there still rice at the selected store", ("рис", "rice")),
        ("хочу узнать есть ли в наличии сахар", "I'd like to know whether sugar is in stock", ("сахар", "sugar")),
        ("скажи остался в магазине йогурт или нет", "tell me if the store has any yogurt left", ("йогурт", "yogurt")),
        ("когда снова появится кофе", "when will coffee be back in stock"),
        ("в каком отделе искать молоко", "which aisle has the milk"),
        ("зарезервируй мне сыр в этом магазине", "hold some cheese for me at this store"),
        ("сообщи когда завезут хлеб", "let me know when bread comes in"),
        ("проверь есть ли бананы нет пока не нужно", "check if bananas are available no never mind"),
        ("не проверяй наличие йогурта", "don't check yogurt availability"),
    ),
    "translate_to_french": (
        ("переведи слово весна на французский", "translate spring into French", ("весна", "spring")),
        ("как по-французски будет окно", "how do you say window in French", ("окно", "window")),
        ("скажи спасибо на французском языке", "say thanks in French", ("спасибо", "thanks")),
        ("нужен французский перевод слова улица", "I need the French translation of street", ("улица", "street")),
        ("книга как это сказать на французском", "book what's that in French", ("книга", "book")),
        ("найди как французы называют дождь", "find the French word for rain", ("дождь", "rain")),
        ("подскажи перевод слова яблоко на французский", "tell me how to translate apple into French", ("яблоко", "apple")),
        ("хочу узнать как будет ключ по-французски", "I'd like to know how to say key in French", ("ключ", "key")),
        ("переведи слово окно на итальянский", "translate window into Italian"),
        ("что означает французское слово bonjour", "what does the French word bonjour mean"),
        ("переведи весь документ на французский", "translate the entire document into French"),
        ("покажи примеры французских предложений со словом книга", "show examples of French sentences using the word book"),
        ("переведи дождь на французский нет отмена", "translate rain into French no cancel that"),
        ("не переводи слово улица на французский", "don't translate street into French"),
    ),
    "translate_to_german": (
        ("как сказать книга на немецком", "how do you say book in German", ("книга", "book")),
        ("переведи на немецкий слово окно", "translate the word window into German", ("окно", "window")),
        ("нужен перевод слова дождь на немецкий язык", "I need a German translation of rain", ("дождь", "rain")),
        ("скажи по-немецки спасибо", "say thanks in German", ("спасибо", "thanks")),
        ("найди немецкое слово для яблока", "find the German word for apple", ("яблока", "apple")),
        ("весна как это будет по-немецки", "spring what's that in German", ("весна", "spring")),
        ("дай немецкий перевод слова ключ", "give me the German translation of key", ("ключ", "key")),
        ("подскажи как немцы называют улицу", "tell me what Germans call a street", ("улицу", "street")),
        ("переведи немецкое слово для ключа на английский", "translate the German word for key into English"),
        ("как произносится немецкое слово Haus", "how is the German word Haus pronounced"),
        ("переведи этот абзац на немецкий язык", "translate this paragraph into German"),
        ("какой артикль у немецкого слова окно", "what's the article for the German word for window"),
        ("скажи по-немецки книга стоп передумал", "say book in German stop I changed my mind"),
        ("не переводи спасибо на немецкий", "don't translate thanks into German"),
    ),
    "edit_slide_number": (
        ("открой для редактирования слайд 12", "open slide 12 for editing", 12),
        ("в редакторе презентации перейди к слайду 5", "go to slide 5 in the presentation editor", 5),
        ("хочу поправить слайд номер 18 открой его", "I want to change slide number 18 open it up", 18),
        ("покажи в режиме правки слайд 7", "bring up slide 7 in edit mode", 7),
        ("давай редактировать слайд 24", "let's edit slide 24", 24),
        ("переключи редактор на слайд номер 3", "switch the editor to slide number 3", 3),
        ("для внесения изменений выбери слайд 15", "select slide 15 so I can make changes", 15),
        ("слайд 9 мне нужен в редакторе", "I need slide 9 in the editor", 9),
        ("удали слайд 12 из презентации", "delete slide 12 from the presentation"),
        ("перенеси слайд 5 в начало", "move slide 5 to the beginning"),
        ("покажи комментарии к слайду 7", "show comments on slide 7"),
        ("создай копию слайда 18", "make a copy of slide 18"),
        ("открой слайд 3 для правки погоди не надо", "open slide 3 for editing wait never mind"),
        ("не переходи к слайду 15 в редакторе", "don't go to slide 15 in the editor"),
    ),
    "present_from_slide": (
        ("запусти показ со слайда 5", "start the slide show from slide 5", 5),
        ("начни презентацию со слайда номер 12", "begin presenting at slide number 12", 12),
        ("слайд 7 открой на весь экран и начни показ", "put slide 7 full screen and start the show", 7),
        ("хочу показывать презентацию начиная со слайда 3", "I want to present starting on slide 3", 3),
        ("включи демонстрацию со слайда 18", "launch the presentation from slide 18", 18),
        ("показываем с 9 слайда на весь экран", "let's present full screen starting at slide 9", 9),
        ("начни полноэкранный просмотр со слайда 24", "start full screen presentation mode at slide 24", 24),
        ("в режиме показа стартуй со слайда 15", "kick off the slide show at slide 15", 15),
        ("останови показ на слайде 5", "stop presenting when you reach slide 5"),
        ("поставь время показа слайда 12 секунд", "set the slide display time to 12 seconds"),
        ("скрой слайд 7 при показе", "hide slide 7 during the presentation"),
        ("запиши видео презентации со слайда 9", "record the presentation from slide 9 as a video"),
        ("запусти демонстрацию со слайда 18 нет отмени", "start presenting from slide 18 no cancel that"),
        ("не начинай показ со слайда 3", "don't start the slide show from slide 3"),
    ),
    "equalizer_bass": (
        ("выставь басы на 60 процентов", "set bass to 60 percent", 60),
        ("в эквалайзере поставь низкие частоты на 45 процентов", "set the low frequencies to 45 percent in the equalizer", 45),
        ("прибавь басов до 75 процентов", "turn the bass up to 75 percent", 75),
        ("сделай уровень низов 35 процентов", "make the low end level 35 percent", 35),
        ("хочу бас на 80 процентов мощности", "I want the bass at 80 percent power", 80),
        ("опусти низкие частоты до 25 процентов", "lower the bass frequencies to 25 percent", 25),
        ("отрегулируй бас в эквалайзере до 55 процентов", "adjust the equalizer bass to 55 percent", 55),
        ("низкие на 40 процентов пожалуйста", "put the lows at 40 percent please", 40),
        ("усиль басы на 10 процентов", "increase the bass by 10 percent"),
        ("включи режим усиления басов", "turn on bass boost mode"),
        ("сбрось настройки эквалайзера", "reset the equalizer settings"),
        ("покажи текущий уровень басов", "show the current bass level"),
        ("поставь басы на 60 процентов нет оставь как есть", "set bass to 60 percent actually leave it as it is"),
        ("не поднимай низкие частоты до 75 процентов", "don't raise the bass to 75 percent"),
    ),
    "equalizer_treble": (
        ("задай высокие частоты 45 процентов", "set treble to 45 percent", 45),
        ("поставь верха в эквалайзере на 60 процентов", "put the highs at 60 percent in the equalizer", 60),
        ("убери высокие до 25 процентов", "bring the treble down to 25 percent", 25),
        ("хочу уровень верхних частот 55 процентов", "I want the high frequency level at 55 percent", 55),
        ("подними высокие частоты до 80 процентов", "boost the treble to 80 percent", 80),
        ("отрегулируй верха до 40 процентов", "adjust the highs to 40 percent", 40),
        ("для высоких частот поставь значение 35 процентов", "give the high frequencies a value of 35 percent", 35),
        ("эквалайзер высокие на 75 процентов", "equalizer treble at 75 percent", 75),
        ("прибавь высоких частот на 15 процентов", "raise treble by 15 percent"),
        ("выставь средние частоты на 45 процентов", "set the midrange frequencies to 45 percent"),
        ("сколько процентов сейчас на верхах", "what percentage is the treble at now"),
        ("отключи эквалайзер", "switch off the equalizer"),
        ("подними верха до 60 процентов а нет передумал", "turn the highs up to 60 percent actually I changed my mind"),
        ("не снижай высокие частоты до 35 процентов", "don't lower treble to 35 percent"),
    ),
    "folder_retention_delete": (
        ("удаляй автоматически файлы из папки Загрузки через 30 дней", "automatically delete files from Downloads after 30 days", ("загрузки", "downloads"), 30),
        ("для папки Сканы настрой удаление файлов старше 90 дней", "set Scans to delete files older than 90 days", ("сканы", "scans"), 90),
        ("пусть в папке Черновики всё удаляется через 14 дней", "have everything in Drafts deleted after 14 days", ("черновики", "drafts"), 14),
        ("включи автоочистку в папке Чеки для файлов старше 60 дней", "enable automatic deletion for files over 60 days old in Receipts", ("чеки", "receipts"), 60),
        ("храни документы в папке Отчёты 180 дней потом удаляй", "keep documents in Reports for 180 days then delete them", ("отчеты", "reports"), 180),
        ("задать правило для папки Фото удалять файлы через 7 дней", "set a rule for Photos to delete files after 7 days", ("фото", "photos"), 7),
        ("из папки Обмен стирай всё что лежит дольше 10 дней", "remove anything that stays in Exchange for more than 10 days", ("обмен", "exchange"), 10),
        ("настрой папку Копии чтобы файлы удалялись через 45 дней", "configure Backups so files get deleted after 45 days", ("копии", "backups"), 45),
        ("покажи в папке Сканы файлы старше 90 дней", "list files older than 90 days in Scans"),
        ("удали папку Черновики через 14 дней", "delete the Drafts folder in 14 days"),
        ("отключи автоматическое удаление файлов из папки Чеки", "turn off automatic deletion in Receipts"),
        ("удаляй из папки Фото только видео старше 30 дней", "only delete videos older than 30 days from Photos"),
        ("удаляй из папки Обмен файлы через 7 дней нет стоп", "delete files from Exchange after 7 days no stop"),
        ("не включай в папке Загрузки автоудаление через 30 дней", "don't enable auto deletion after 30 days in Downloads"),
    ),
    "folder_retention_archive": (
        ("переноси файлы из папки Сканы в архив через 30 дней", "move files from Scans to the archive after 30 days", ("сканы", "scans"), 30),
        ("настрой автоархивацию для папки Отчёты через 90 дней", "set Reports to auto archive files after 90 days", ("отчеты", "reports"), 90),
        ("пусть файлы в папке Загрузки попадают в архив спустя 60 дней", "send files in Downloads to the archive once they're 60 days old", ("загрузки", "downloads"), 60),
        ("для папки Фото задай правило архивировать всё старше 180 дней", "set a rule for Photos to archive anything older than 180 days", ("фото", "photos"), 180),
        ("автоматически отправляй в архив файлы из папки Чеки через 45 дней", "automatically archive files from Receipts after 45 days", ("чеки", "receipts"), 45),
        ("в папке Черновики включи перенос в архив через 10 дней", "enable moving files from Drafts to the archive after 10 days", ("черновики", "drafts"), 10),
        ("из папки Копии убирай в архив файлы старше 14 дней", "archive files over 14 days old from Backups", ("копии", "backups"), 14),
        ("файлы папки Обмен храни 7 дней затем перемещай в архив", "keep files in Exchange for 7 days then move them to the archive", ("обмен", "exchange"), 7),
        ("верни из архива файлы папки Отчёты", "restore files from the archive to Reports"),
        ("упакуй папку Загрузки в один архив", "compress the Downloads folder into a single archive"),
        ("проверь когда архивируются файлы в папке Сканы", "check when files in Scans get archived"),
        ("настрой архивирование папки Фото каждую пятницу", "set Photos to archive every Friday"),
        ("переноси файлы из папки Копии в архив через 30 дней нет отбой", "archive files from Backups after 30 days no cancel that"),
        ("не архивируй содержимое папки Чеки через 60 дней", "don't archive the contents of Receipts after 60 days"),
    ),
    "playlist_shuffle_mode": (
        ("включи случайный порядок в плейлисте Утро", "enable shuffle on the Morning playlist", ("утро", "morning"), True),
        ("отключи перемешивание песен в списке Джаз", "turn off shuffle for Jazz", ("джаз", "jazz"), False),
        ("пусть треки из плейлиста Дорога играют вразброс", "play tracks in the Road playlist in random order", ("дорога", "road"), True),
        ("проигрывай плейлист Фокус строго по порядку", "play the Focus playlist in order", ("фокус", "focus"), False),
        ("для сборника Спорт активируй воспроизведение вперемешку", "turn on shuffled playback for Sports", ("спорт", "sports"), True),
        ("убери случайный порядок в плейлисте Лето", "disable random ordering on the Summer playlist", ("лето", "summer"), False),
        ("перемешай песни при воспроизведении плейлиста Вечер", "shuffle the songs when playing Evening", ("вечер", "evening"), True),
        ("выключи режим шафл для плейлиста Рок", "switch shuffle off for the Rock playlist", ("рок", "rock"), False),
        ("перемешай текущую очередь воспроизведения", "shuffle the current playback queue"),
        ("проверь включён ли случайный порядок для плейлиста Утро", "check if shuffle is on for Morning"),
        ("отсортируй по алфавиту треки в плейлисте Джаз", "sort tracks alphabetically in the Jazz playlist"),
        ("включи случайное воспроизведение для всех плейлистов", "turn shuffle on for all playlists"),
        ("включи перемешивание в плейлисте Дорога нет не надо", "enable shuffle for Road no never mind"),
        ("не отключай случайный порядок в плейлисте Вечер", "don't turn off shuffle for Evening"),
    ),
    "playlist_repeat_mode": (
        ("включи повтор всего плейлиста Джаз", "turn on repeat for the whole Jazz playlist", ("джаз", "jazz"), True),
        ("выключи циклическое воспроизведение плейлиста Утро", "turn off looping for the Morning playlist", ("утро", "morning"), False),
        ("пусть плейлист Фокус после последней песни начинается заново", "have Focus start over after the last song", ("фокус", "focus"), True),
        ("отключи повтор списка Дорога", "disable repeat for the Road playlist", ("дорога", "road"), False),
        ("поставь плейлист Лето на повтор", "put the Summer playlist on repeat", ("лето", "summer"), True),
        ("убери зацикливание сборника Вечер", "stop looping the Evening playlist", ("вечер", "evening"), False),
        ("проигрывай весь плейлист Рок по кругу", "loop the entire Rock playlist", ("рок", "rock"), True),
        ("пусть музыка остановится в конце плейлиста Спорт без повтора", "stop at the end of Sports without repeating the playlist", ("спорт", "sports"), False),
        ("повторяй одну текущую песню из плейлиста Джаз", "repeat just the current song from Jazz"),
        ("сколько раз уже проигрался плейлист Дорога", "how many times has Road played through"),
        ("проиграй сборник Утро два раза", "play the Morning playlist twice"),
        ("включи плейлист Рок с самого начала", "play the Rock playlist from the beginning"),
        ("поставь Лето на повтор а нет забудь", "put Summer on repeat actually forget it"),
        ("не зацикливай плейлист Фокус", "don't loop the Focus playlist"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel25/menus-v1")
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
