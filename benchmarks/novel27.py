"""Paired RU/EN requests held out from experiment 27 development."""
import random

from benchmarks.catalog27 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "browser_history_back": (
        ("вернись на предыдущую страницу в браузере", "go back to the previous page in the browser"),
        ("нажми назад в этой вкладке", "hit back in this tab"),
        ("покажи страницу с которой я сюда перешёл", "show me the page I just came from"),
        ("в истории браузера на шаг назад", "go back one step in browser history"),
        ("давай обратно на прошлую веб страницу", "take me back to the last web page"),
        ("открой предыдущую страницу в этой же вкладке", "open the previous page in the same tab"),
        ("в браузере верни меня туда где я был", "take me back to where I was in the browser"),
        ("щёлкни стрелку назад в браузере", "click the back arrow in the browser"),
        ("перейди на предыдущую вкладку", "switch to the previous tab"),
        ("вернись на две страницы назад в браузере", "go back two pages in the browser"),
        ("покажи историю посещённых страниц", "show my browsing history"),
        ("открой домашнюю страницу браузера", "load the browser home page"),
        ("нажми назад в браузере нет оставайся тут", "hit back in the browser no stay here"),
        ("не возвращайся к предыдущей странице", "don't go back to the previous page"),
    ),
    "browser_history_forward": (
        ("перейди вперёд по истории браузера", "go forward in browser history"),
        ("нажми в браузере стрелку вперёд", "click the forward arrow in the browser"),
        ("верни страницу с которой я только что вышел кнопкой назад", "restore the page I just left by pressing back"),
        ("шаг вперёд в этой вкладке", "go forward one step in this tab"),
        ("после возврата назад открой снова следующую страницу", "go forward to the page I was on before going back"),
        ("выбери следующую страницу в истории вкладки", "open the next page in the tab history"),
        ("в браузере давай на страницу вперёд", "move forward a page in the browser"),
        ("верни в браузере страницу после нажатия назад", "undo going back in the browser"),
        ("открой следующую вкладку", "open the next tab"),
        ("обнови страницу в браузере", "refresh the browser page"),
        ("перейди по первой ссылке на странице", "follow the first link on this page"),
        ("пролистай страницу до конца", "scroll to the end of the page"),
        ("перейди на страницу вперёд в браузере хотя нет забудь", "go forward a page in the browser actually forget it"),
        ("не нажимай вперёд в этой вкладке", "don't press forward in this tab"),
    ),
    "place_reader_bookmark": (
        ("поставь закладку на этой странице книги", "bookmark this page of the book"),
        ("запомни где я читаю добавь закладку", "save my reading spot with a bookmark"),
        ("в читалке отметь текущую страницу", "mark the current page in the reading app"),
        ("добавь это место в книге в закладки", "add this spot in the book to my bookmarks"),
        ("хочу заложить страницу на которой остановился", "I want to bookmark the page where I stopped reading"),
        ("сохрани закладку здесь в электронной книге", "save a bookmark here in the ebook"),
        ("отметь где я сейчас в книге закладкой", "mark my place in the book with a bookmark"),
        ("сделай закладку на открытой странице романа", "put a bookmark on the open page of the novel"),
        ("поставь закладку на следующей странице книги", "bookmark the next page of the book"),
        ("выдели текст на странице книги", "highlight text on the book page"),
        ("добавь заметку к текущей странице в читалке", "attach a note to the current page in the reader"),
        ("покажи мои закладки в книге", "show my bookmarks in the book"),
        ("добавь закладку на эту страницу книги стой не надо", "bookmark this book page wait never mind"),
        ("не ставь закладку в книге", "don't put a bookmark in the book"),
    ),
    "remove_reader_bookmark": (
        ("сними закладку с этой страницы книги", "remove the bookmark on this book page"),
        ("удали здесь закладку в читалке", "delete the bookmark here in the reader"),
        ("убери отметку с текущей страницы электронной книги", "unmark the current page of the ebook"),
        ("вычеркни эту страницу из закладок книги", "take this page out of my book's bookmarks"),
        ("хочу удалить закладку там где читаю сейчас", "I want to clear the bookmark where I'm reading now"),
        ("в книге убери отсюда закладку", "clear the bookmark from this spot in the book"),
        ("удали закладку на открытой странице романа", "remove the bookmark from the open page of the novel"),
        ("здесь в книге закладка больше не нужна удали её", "I don't need this bookmark in the book anymore delete it"),
        ("удали все закладки из книги", "delete all the bookmarks in the book"),
        ("перейди к предыдущей закладке в читалке", "jump to the previous bookmark in the reader"),
        ("переименуй закладку на этой странице", "rename the bookmark on this page"),
        ("верни удалённую закладку в книгу", "restore the deleted book bookmark"),
        ("удали текущую закладку в книге нет оставь", "delete this bookmark in the book actually keep it"),
        ("не убирай закладку с этой страницы книги", "don't remove the bookmark on this book page"),
    ),
    "last_call_from_contact": (
        ("когда мне в последний раз звонила Анна", "when did Anna last call me", ("анна", "anna")),
        ("покажи последний входящий вызов от Максима", "show me the last incoming call from Max", ("максима", "max")),
        ("во сколько мне последний раз набирал Олег", "what time did Oleg last ring me", ("олег", "oleg")),
        ("найди время последнего звонка от Лены", "find the time of the most recent call from Helen", ("лены", "helen")),
        ("когда был крайний входящий от Бориса", "when was the latest incoming call from Boris", ("бориса", "boris")),
        ("посмотри когда Вера мне звонила в прошлый раз", "check when Vera phoned me last", ("вера", "vera")),
        ("скажи дату и время последнего вызова от Ивана", "tell me the date and time of Ivan's last call to me", ("ивана", "ivan")),
        ("по журналу звонков когда Катя последний раз со мной связывалась по телефону", "in my call history when did Kate last phone me", ("катя", "kate")),
        ("сколько раз мне звонила Анна сегодня", "how many times did Anna call me today"),
        ("перезвони Максиму", "call Max back"),
        ("когда был последний пропущенный звонок от Лены", "when was the last missed call from Helen"),
        ("покажи все входящие от Олега", "show all incoming calls from Oleg"),
        ("когда мне последний раз звонила Вера хотя нет не надо", "when did Vera last call me actually never mind"),
        ("не показывай последнюю входящую запись от Бориса", "don't show the last incoming call from Boris"),
    ),
    "last_call_to_contact": (
        ("когда я в последний раз звонил Олегу", "when did I last call Oleg", ("олегу", "oleg")),
        ("посмотри последний исходящий вызов Анне", "check my last outgoing call to Anna", ("анне", "anna")),
        ("во сколько я крайний раз набирал Максима", "what time did I last dial Max", ("максима", "max")),
        ("скажи когда я последний раз позвонил Кате", "tell me when I last phoned Kate", ("кате", "kate")),
        ("дай время последнего исходящего звонка Ивану", "give me the time of my last outgoing call to Ivan", ("ивану", "ivan")),
        ("когда я звонила Лене в прошлый раз", "when was the last time I rang Helen", ("лене", "helen")),
        ("в журнале вызовов найди мой последний звонок Вере", "find my most recent call to Vera in the call log", ("вере", "vera")),
        ("какого числа и во сколько я последний раз звонил Борису", "what date and time did I last call Boris", ("борису", "boris")),
        ("позвони Анне по телефону", "place a phone call to Anna"),
        ("сколько длился мой последний звонок Максиму", "how long was my last call to Max"),
        ("удали последний исходящий звонок Вере", "delete my last outgoing call to Vera"),
        ("покажи мои исходящие звонки за неделю", "show my outgoing calls from the past week"),
        ("найди мой последний звонок Олегу а нет забудь", "find my last call to Oleg actually forget it"),
        ("не проверяй когда я звонил Кате", "don't check when I called Kate"),
    ),
    "favorite_music_album": (
        ("добавь альбом Волна в избранное", "add the album Wave to my favorites", ("волна", "wave")),
        ("отметь как любимый альбом Маяк", "mark the album Beacon as a favorite", ("маяк", "beacon")),
        ("поставь сердечко на альбоме Север", "give the album North a heart", ("север", "north")),
        ("хочу сохранить в любимых весь альбом Океан", "I want to favorite the whole album Ocean", ("океан", "ocean")),
        ("занеси музыкальный альбом Мечта в избранные", "put the album Dream in my favorites", ("мечта", "dream")),
        ("альбом Дождь мне нравится поставь лайк", "I like the album Rain mark it as liked", ("дождь", "rain")),
        ("пусть альбом Рассвет будет в списке любимых", "put Dawn on my list of favorite albums", ("рассвет", "dawn")),
        ("выбери звёздочку избранного для альбома Город", "tap the favorite star for the album City", ("город", "city")),
        ("убери альбом Мечта из избранного", "remove the album Dream from favorites"),
        ("какие альбомы у меня в избранном", "which albums are in my favorites"),
        ("поставь лайк первой песне из альбома Маяк", "like the first song on the album Beacon"),
        ("поделись альбомом Океан", "share the album Ocean"),
        ("добавь альбом Север в избранное погоди отмена", "favorite the album North wait cancel that"),
        ("не ставь лайк альбому Дождь", "don't like the album Rain"),
    ),
    "offline_music_album": (
        ("скачай альбом Север для прослушивания без сети", "download North for offline listening", ("север", "north")),
        ("сохрани музыку с альбома Мечта на телефон", "save the music from Dream to my phone", ("мечта", "dream")),
        ("сделай альбом Маяк доступным офлайн", "make the album Beacon available offline", ("маяк", "beacon")),
        ("загрузи весь альбом Дождь на устройство", "download the entire album Rain to the device", ("дождь", "rain")),
        ("хочу слушать альбом Волна без интернета", "I want to listen to the album Wave without internet", ("волна", "wave")),
        ("включи офлайн доступ для альбома Рассвет", "enable offline access for the album Dawn", ("рассвет", "dawn")),
        ("альбом Город закачай мне пожалуйста", "please download the album City for me", ("город", "city")),
        ("помести альбом Океан в загрузки чтобы слушать в дороге", "put Ocean in downloads so I can listen on the road", ("океан", "ocean")),
        ("удали скачанную копию альбома Город", "remove the downloaded copy of the album City"),
        ("сколько памяти займёт альбом Рассвет", "how much space will the album Dawn take up"),
        ("скачай только последнюю песню альбома Волна", "download just the last track on the album Wave"),
        ("проверь можно ли слушать Мечту без сети", "check if the album Dream is available offline"),
        ("скачай альбом Океан нет я передумал", "download the album Ocean no I changed my mind"),
        ("не загружай альбом Маяк на телефон", "don't download the album Beacon to my phone"),
    ),
    "price_with_tax": (
        ("прибавь к этой цене налог 15 процентов", "add 15 percent tax to this price", 15),
        ("посчитай сумму с налогом в 8 процентов", "calculate the total with 8 percent tax", 8),
        ("сколько получится с учётом налога 20 процентов", "what will it come to including 20 percent tax", 20),
        ("начисли на цену налог по ставке 5 процентов", "apply tax at a rate of 5 percent to the price", 5),
        ("добавь сверху 12 процентов налога", "put 12 percent tax on top", 12),
        ("какая будет итоговая цена с налогом 10 процентов", "what's the final price after 10 percent tax", 10),
        ("пересчитай сумму на экране с учётом налога 7 процентов", "work out the price on screen with 7 percent tax", 7),
        ("увеличь стоимость на налог в 18 процентов", "increase the cost by 18 percent for tax", 18),
        ("выдели налог 20 процентов из этой суммы", "extract the 20 percent tax already included in this price"),
        ("какая ставка налога здесь действует", "what tax rate applies here"),
        ("скажи только размер налога при ставке 8 процентов", "give me just the tax amount at 8 percent"),
        ("прибавь к цене 10 процентов чаевых", "add a 10 percent tip to the price"),
        ("добавь налог 15 процентов нет отбой", "add 15 percent tax actually cancel that"),
        ("не прибавляй к сумме налог 5 процентов", "don't add 5 percent tax to the total"),
    ),
    "price_with_discount": (
        ("сделай скидку 20 процентов на эту цену", "apply a 20 percent discount to this price", 20),
        ("скажи сколько выйдет со скидкой в 15 процентов", "tell me how much it'll be with 15 percent off", 15),
        ("вычти скидку 8 процентов из суммы", "subtract an 8 percent discount from the total", 8),
        ("уменьши стоимость на 10 процентов", "reduce the price by 10 percent", 10),
        ("какую цену получим после скидки 12 процентов", "what price do we get after a 12 percent discount", 12),
        ("сними с цены на экране 5 процентов", "take 5 percent off the displayed price", 5),
        ("пересчитай сумму со скидкой 7 процентов", "recalculate the amount with a 7 percent discount", 7),
        ("хочу знать цену со скидкой в 18 процентов", "I'd like the price with 18 percent off", 18),
        ("сколько я сэкономлю при скидке 20 процентов", "how much will I save with a 20 percent discount"),
        ("верни цену до скидки в 15 процентов", "restore the price before the 15 percent discount"),
        ("найди промокод на скидку 10 процентов", "find a coupon code for 10 percent off"),
        ("вычти скидку в 8 рублей", "subtract a discount of 8 dollars"),
        ("посчитай со скидкой 12 процентов постой не надо", "work it out with 12 percent off wait never mind"),
        ("не применяй скидку в 5 процентов", "don't apply the 5 percent discount"),
    ),
    "drink_coffee_volume": (
        ("задай в рецепте 60 миллилитров кофе", "set the coffee amount in the recipe to 60 milliliters", 60),
        ("на кофемашине поставь порцию кофе 90 миллилитров", "set the coffee portion on the machine to 90 milliliters", 90),
        ("хочу чтобы в этом напитке было 120 миллилитров кофе", "I want this drink to have 120 milliliters of coffee", 120),
        ("для выбранного напитка сделай объём кофе 40 миллилитров", "make the coffee volume for this drink 40 milliliters", 40),
        ("уменьши в рецепте количество кофе до 50 миллилитров", "reduce the coffee in the recipe to 50 milliliters", 50),
        ("измени порцию кофе на 80 миллилитров", "change the coffee serving size to 80 milliliters", 80),
        ("пусть в чашку по этому рецепту идёт 100 миллилитров кофе", "use 100 milliliters of coffee per cup for this recipe", 100),
        ("установи объём кофейной части напитка в 70 миллилитров", "set the coffee part of the drink to 70 milliliters", 70),
        ("добавь в рецепт ещё 40 миллилитров кофе", "add another 40 milliliters of coffee to the recipe"),
        ("сделай кофе в этом напитке покрепче", "make the coffee in this drink stronger"),
        ("сколько кофе в выбранном рецепте", "how much coffee is in this recipe"),
        ("выставь температуру кофе на 80 градусов", "set the coffee temperature to 80 degrees"),
        ("задай в рецепте 90 миллилитров кофе нет оставь как было", "set the coffee amount to 90 milliliters no leave it as it was"),
        ("не меняй объём кофе на 60 миллилитров", "don't change the coffee volume to 60 milliliters"),
    ),
    "drink_milk_volume": (
        ("поставь в рецепте молоко 90 миллилитров", "set the milk in the recipe to 90 milliliters", 90),
        ("сделай объём молока для напитка 60 миллилитров", "make the milk volume for this drink 60 milliliters", 60),
        ("на кофемашине выставь порцию молока 80 миллилитров", "put the machine's milk serving at 80 milliliters", 80),
        ("хочу в этом рецепте 100 миллилитров молока", "I want 100 milliliters of milk in this recipe", 100),
        ("увеличь количество молока до 120 миллилитров", "increase the milk amount to 120 milliliters", 120),
        ("пусть в выбранный напиток идёт 50 миллилитров молока", "use 50 milliliters of milk in the selected drink", 50),
        ("уменьши в рецепте молоко до 40 миллилитров", "cut the milk in the recipe down to 40 milliliters", 40),
        ("измени молочную часть напитка на 70 миллилитров", "change the milk portion of the drink to 70 milliliters", 70),
        ("замени молоко на овсяное", "replace the milk with oat milk"),
        ("сколько миллилитров молока заложено в рецепте", "how many milliliters of milk does the recipe call for"),
        ("уменьши порцию молока на 50 миллилитров", "reduce the milk portion by 50 milliliters"),
        ("взбей 100 миллилитров молока в пену", "froth 100 milliliters of milk"),
        ("поставь молоко 80 миллилитров в этом рецепте нет забудь", "set milk to 80 milliliters for this recipe no forget it"),
        ("не увеличивай порцию молока до 120 миллилитров", "don't increase the milk portion to 120 milliliters"),
    ),
    "record_stock_receipt": (
        ("оформи поступление на склад 25 коробок", "record the receipt of 25 boxes at the warehouse", ("коробок", "boxes"), 25),
        ("прими на склад 12 ламп", "check 12 lamps into the warehouse", ("ламп", "lamps"), 12),
        ("привезли 40 блокнотов занеси в приход", "40 notebooks arrived log them as incoming stock", ("блокнотов", "notebooks"), 40),
        ("оприходуй партию из 8 клавиатур", "book in a shipment of 8 keyboards", ("клавиатур", "keyboards"), 8),
        ("отметь что на склад поступило 16 стульев", "mark 16 chairs as received at the warehouse", ("стульев", "chairs"), 16),
        ("в складском учёте запиши приход 30 кружек", "enter 30 mugs as received in the inventory system", ("кружек", "mugs"), 30),
        ("зарегистрируй приёмку 10 мониторов на складе", "register delivery of 10 monitors into stock", ("мониторов", "monitors"), 10),
        ("добавь в журнал поступлений 50 конвертов", "add 50 envelopes to the incoming stock log", ("конвертов", "envelopes"), 50),
        ("закажи для склада 12 ламп", "order 12 lamps for the warehouse"),
        ("проверь поступили ли 25 коробок", "check whether 25 boxes arrived"),
        ("сколько сейчас блокнотов на складе", "how many notebooks are in stock now"),
        ("отмени приход 8 клавиатур", "reverse the receipt of 8 keyboards"),
        ("прими на склад 30 кружек отбой", "receive 30 mugs into the warehouse cancel that"),
        ("не оформляй поступление 10 мониторов", "don't record the receipt of 10 monitors"),
    ),
    "record_stock_dispatch": (
        ("зарегистрируй отгрузку 12 коробок со склада", "record the dispatch of 12 boxes from the warehouse", ("коробок", "boxes"), 12),
        ("оформи выдачу со склада 25 кружек", "log 25 mugs as shipped from the warehouse", ("кружек", "mugs"), 25),
        ("со склада отправили 8 мониторов запиши", "we sent out 8 monitors enter that in the inventory", ("мониторов", "monitors"), 8),
        ("внеси 16 ламп в журнал отгрузок", "enter 16 lamps in the dispatch log", ("ламп", "lamps"), 16),
        ("проведи по складу отправку 50 блокнотов", "book an outbound shipment of 50 notebooks", ("блокнотов", "notebooks"), 50),
        ("отметь как отгруженные 10 клавиатур", "mark 10 keyboards as shipped", ("клавиатур", "keyboards"), 10),
        ("занеси в расход по складу 40 конвертов", "log 40 envelopes as outgoing stock", ("конвертов", "envelopes"), 40),
        ("зафиксируй что со склада отгрузили 30 стульев", "record that 30 chairs left the warehouse", ("стульев", "chairs"), 30),
        ("сколько ламп отгрузили сегодня", "how many lamps were shipped today"),
        ("подготовь накладную на 25 кружек", "prepare a delivery note for 25 mugs"),
        ("отмени отгрузку 8 мониторов", "cancel the dispatch of 8 monitors"),
        ("перемести 10 клавиатур на другую полку", "move 10 keyboards to a different shelf"),
        ("запиши отгрузку 12 коробок стоп отмена", "record the shipment of 12 boxes stop cancel it"),
        ("не отмечай 30 стульев как отгруженные", "don't mark 30 chairs as shipped"),
    ),
    "repository_issue_alerts": (
        ("включи уведомления о новых задачах в репозитории Атлас", "enable new issue notifications for the Atlas repository", ("атлас", "atlas"), True),
        ("отключи оповещения о задачах в репозитории Мост", "turn off issue alerts for the Bridge repository", ("мост", "bridge"), False),
        ("сообщай когда в проекте Орбита заводят новую задачу", "tell me when a new issue is opened in Orbit", ("орбита", "orbit"), True),
        ("перестань присылать уведомления о новых задачах из Севера", "stop sending new issue notifications from North", ("севера", "north"), False),
        ("для репозитория Факел подпиши меня на создание задач", "subscribe me to new issues in the Torch repository", ("факел", "torch"), True),
        ("отпиши меня от оповещений о задачах в проекте Поиск", "unsubscribe me from issue alerts in Search", ("поиск", "search"), False),
        ("хочу узнавать о каждой новой задаче в репозитории Порт", "I'd like alerts for every new issue in Port", ("порт", "port"), True),
        ("убери уведомления о появлении задач в проекте Луч", "disable notifications when issues are created in Ray", ("луч", "ray"), False),
        ("покажи новые задачи репозитория Атлас", "show new issues in the Atlas repository"),
        ("сообщай когда в проекте Орбита закрывают задачу", "notify me when issues are closed in Orbit"),
        ("проверь подписан ли я на задачи в репозитории Поиск", "check if I'm subscribed to issues in Search"),
        ("создай новую задачу в проекте Мост", "create a new issue in Bridge"),
        ("включи уведомления о задачах в проекте Луч нет передумал", "enable issue alerts in Ray no I changed my mind"),
        ("не отключай уведомления о задачах в репозитории Порт", "don't turn off issue notifications in Port"),
    ),
    "repository_merge_alerts": (
        ("включи уведомления о запросах на слияние в репозитории Мост", "turn on pull request notifications in the Bridge repository", ("мост", "bridge"), True),
        ("отключи оповещения о новых пул реквестах в проекте Луч", "disable alerts for new pull requests in Ray", ("луч", "ray"), False),
        ("подпиши меня на новые запросы на слияние в Атласе", "subscribe me to new merge requests in Atlas", ("атласе", "atlas"), True),
        ("перестань сообщать о пул реквестах в репозитории Порт", "stop notifying me about pull requests in Port", ("порт", "port"), False),
        ("хочу знать когда в проекте Поиск открывают запрос на слияние", "let me know when a pull request is opened in Search", ("поиск", "search"), True),
        ("убери уведомления о запросах на слияние в репозитории Орбита", "turn off merge request notifications for Orbit", ("орбита", "orbit"), False),
        ("сообщай о каждом новом пул реквесте в проекте Север", "notify me of every new pull request in North", ("север", "north"), True),
        ("отпиши меня от оповещений про запросы на слияние в Факеле", "unsubscribe me from merge request alerts in Torch", ("факеле", "torch"), False),
        ("покажи открытые запросы на слияние из проекта Луч", "list open pull requests in Ray"),
        ("уведомляй только о моих пул реквестах в проекте Порт", "notify me only about my own pull requests in Port"),
        ("закрой последний запрос на слияние в Атласе", "close the most recent pull request in Atlas"),
        ("сообщи когда одобрят мой запрос на слияние в проекте Мост", "tell me when my pull request in Bridge is approved"),
        ("подпиши меня на пул реквесты в проекте Север хотя нет забудь", "subscribe me to pull requests in North actually forget it"),
        ("не включай уведомления о запросах на слияние в проекте Поиск", "don't enable pull request alerts in Search"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel27/menus-v1")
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
