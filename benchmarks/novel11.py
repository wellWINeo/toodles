"""Paired RU/EN requests held out from experiment 11 development."""
import random

from benchmarks.catalog11 import catalog


# The first eight utterances are supported. Four ask for a different action,
# one is withdrawn mid-turn and one prohibits the action. Localized copies
# are pairs. Numbers and booleans are shared across languages.
_QUERIES = {
    "start_screen_share": (
        ("начни демонстрацию экрана на встрече", "start screen sharing in the meeting"),
        ("покажи всем в звонке мой рабочий стол", "show my desktop to everyone on the call"),
        ("хочу чтобы участники видели весь мой экран", "I want the participants to see my entire screen"),
        ("выведи мой экран в видеоконференцию", "put my screen up in the video conference"),
        ("включи показ экрана я объясню на примере", "share my screen so I can walk them through it"),
        ("давай транслировать весь экран собеседникам", "let's broadcast the full screen to the people on this call"),
        ("открой для всех на созвоне просмотр моего экрана", "let everyone in the meeting see my screen"),
        ("начать показ рабочего стола в конференции", "begin presenting my desktop in the conference"),
        ("покажи участникам встречи только окно браузера", "share just the browser window in the meeting"),
        ("начни запись экрана во время созвона", "start recording my screen during the call"),
        ("разреши гостям показывать свой экран", "allow guests to share their screens"),
        ("включи трансляцию рабочего стола на телевизор", "cast my desktop to the TV"),
        ("покажи мой экран на встрече погоди я передумал", "share my screen in the meeting wait I changed my mind"),
        ("не включай демонстрацию экрана", "don't start sharing my screen"),
    ),
    "stop_screen_share": (
        ("закончи показ экрана на созвоне", "end my screen share on this call"),
        ("хватит показывать мой рабочий стол участникам встречи", "stop showing my desktop to the meeting participants"),
        ("убери мой экран из трансляции в конференции", "take my screen off the conference feed"),
        ("прекрати демонстрацию экрана я всё показал", "I'm done presenting stop sharing the screen"),
        ("выключи у меня показ экрана в видеочате", "turn off my screen share in the video chat"),
        ("пусть собеседники больше не видят мой рабочий стол", "I want the others on the call to stop seeing my desktop"),
        ("нажми остановить демонстрацию на этой встрече", "click stop presenting in this meeting"),
        ("перестань транслировать весь мой экран в звонке", "quit broadcasting my screen to the call"),
        ("заверши запись экрана с конференцией", "stop the screen recording of the conference"),
        ("поставь показ экрана на паузу с неподвижной картинкой", "pause screen sharing and freeze the current frame"),
        ("заверши видеовстречу для всех участников", "end the video meeting for everyone"),
        ("выключи звук демонстрации экрана", "mute the audio of my screen share"),
        ("останови показ экрана хотя нет оставь как есть", "stop sharing my screen actually leave it as it is"),
        ("не прекращай трансляцию экрана в звонке", "do not stop my screen share on this call"),
    ),
    "dock_vacuum": (
        ("отправь робот пылесос на зарядку", "send the robot vacuum to charge"),
        ("пусть пылесос едет обратно на базу", "have the vacuum head back to base"),
        ("робот пылесос закончил уборку верни его на станцию", "the robot vacuum is done cleaning bring it back to the dock"),
        ("припаркуй пылесос на зарядной станции", "park the vacuum at its charging station"),
        ("робот пылесос пора домой на базу", "robot vacuum go home to your dock"),
        ("у пылесоса садится батарея отправь его подзарядиться", "the vacuum is low on power send it back for a recharge"),
        ("на пылесосе выбери возврат на станцию", "choose return to dock on the vacuum"),
        ("направь робота уборщика к его зарядному устройству", "direct the cleaning robot back to its charger"),
        ("проверь вернулся ли пылесос на станцию", "check if the vacuum has returned to the dock"),
        ("пусть робот пылесос объедет базу при уборке", "have the robot vacuum clean around its base"),
        ("отправь пылесос на зарядку через полчаса", "send the vacuum back to charge in half an hour"),
        ("покажи заряд батареи у робота пылесоса", "show the battery level of the robot vacuum"),
        ("отправь пылесос на базу стоп ничего не делай", "dock the vacuum wait don't do anything"),
        ("не возвращай робота пылесоса на станцию", "don't send the robot vacuum back to base"),
    ),
    "empty_vacuum": (
        ("выгрузи мусор из робота пылесоса в станцию", "empty the robot vacuum into the dock"),
        ("включи отсос пыли из пылесоса на базе", "start suction at the base to clear the vacuum bin"),
        ("пусть станция заберёт мусор из контейнера робота", "have the dock collect the dirt from the robot's bin"),
        ("пылесос уже на базе запусти очистку пылесборника", "the vacuum is docked run the dust bin emptying cycle"),
        ("нужно пересыпать пыль из робота в мешок станции", "transfer the dust from the robot into the bag in the station"),
        ("на базе пылесоса нажми опустошить контейнер", "press empty bin on the vacuum dock"),
        ("освободи бункер робота пылесоса от мусора на станции", "clear debris out of the robot vacuum bin using the dock"),
        ("пусть база высосет всё что пылесос собрал", "get the base to suck out everything the vacuum picked up"),
        ("сколько места осталось в мешке станции пылесоса", "how much space is left in the vacuum dock bag"),
        ("запусти промывку швабры робота на станции", "start washing the robot's mop at the dock"),
        ("слей воду из робота пылесоса в бак станции", "drain the robot vacuum's water into the dock tank"),
        ("включи выгрузку мусора после каждой уборки", "enable automatic bin emptying after every cleaning run"),
        ("очисти пылесборник робота на базе ой нет отбой", "empty the robot bin at the dock actually never mind"),
        ("не выгружай мусор из пылесоса на станции", "do not empty the vacuum bin at the dock"),
    ),
    "mail_by_sender": (
        ("найди письма от николь", "find emails from nicole", ("николь", "nicole")),
        ("покажи что мне прислал марко по почте", "show me the emails marco sent me", ("марко", "marco")),
        ("в почте отфильтруй письма по отправителю бухгалтерия", "filter my mail by sender accounting", ("бухгалтерия", "accounting")),
        ("ищу переписку в почте где в поле от стоит склад", "look for emails with warehouse in the from field", ("склад", "warehouse")),
        ("меня интересуют письма которые отправила мари", "pull up the messages marie sent by email", ("мари", "marie")),
        ("поищи в почтовом ящике письма от жюри", "search my mailbox for mail from the jury", ("жюри", "jury")),
        ("хочу увидеть всю почту от рене", "I want to see all my mail from rene", ("рене", "rene")),
        ("выведи список писем где отправитель поддержка", "list emails where support is the sender", ("поддержка", "support")),
        ("покажи письма которые я отправил николь", "show emails I sent to nicole"),
        ("удали все письма от бухгалтерии", "delete all emails from accounting"),
        ("найди сообщения от марко в мессенджере", "find messages from marco in the chat app"),
        ("найди только непрочитанные письма от мари", "find only unread emails from marie"),
        ("поищи письма от николь нет забудь", "search for mail from nicole no forget it"),
        ("не ищи письма от марко", "do not look for emails from marco"),
    ),
    "mail_by_subject": (
        ("найди письма со словом договор в теме", "find emails with contract in the subject", ("договор", "contract")),
        ("в почте выбери те письма где в заголовке доставка", "filter my emails for delivery in the subject line", ("доставка", "delivery")),
        ("покажи письма у которых в теме упоминается ремонт", "show me mail whose subject mentions repairs", ("ремонт", "repairs")),
        ("поищи слово билеты в темах писем", "search my email subject lines for tickets", ("билеты", "tickets")),
        ("мне нужны письма со словом заказ в строке темы", "I need messages with order in the email subject", ("заказ", "order")),
        ("выведи из почты всё где в теме есть конференция", "pull up every email with conference in its subject line", ("конференция", "conference")),
        ("в поле темы письма ищи скидка", "look for discount in the subject field of my emails", ("скидка", "discount")),
        ("отбери по теме все письма со словом оплата", "list emails by subject using the keyword payment", ("оплата", "payment")),
        ("отыщи слово договор только в тексте писем", "search only the body of emails for contract"),
        ("поменяй тему открытого письма на доставка", "change the subject of the open email to delivery"),
        ("покажи письма со словом билеты в имени вложения", "show emails with tickets in the attachment name"),
        ("перемести в архив письма с темой ремонт", "archive emails with the subject repairs"),
        ("найди в темах писем оплата постой я передумал", "search email subjects for payment wait I changed my mind"),
        ("не ищи письма со словом заказ в теме", "don't search my email subjects for order"),
    ),
    "show_layer": (
        ("покажи слой тени", "show the shadows layer", ("тени", "shadows")),
        ("сделай в редакторе видимым слой фон", "make the background layer visible in the editor", ("фон", "background")),
        ("включи глазок напротив слоя контур", "turn on the eye icon next to the outline layer", ("контур", "outline")),
        ("верни видимость слою текст на рисунке", "restore visibility of the text layer in the drawing", ("текст", "text")),
        ("пусть на картинке снова отображается слой небо", "bring the sky layer back into view on the picture", ("небо", "sky")),
        ("в списке слоёв включи отображение слоя рамка", "in the layers panel unhide the frame layer", ("рамка", "frame")),
        ("хочу снова видеть скрытый слой логотип", "I want to see the hidden logo layer again", ("логотип", "logo")),
        ("отобрази на холсте слой блики", "display the highlights layer on the canvas", ("блики", "highlights")),
        ("выбери слой фон без изменения видимости", "select the background layer without changing visibility"),
        ("восстанови удалённый слой контур", "recover the deleted outline layer"),
        ("покажи в редакторе список всех слоёв", "show the list of layers in the editor"),
        ("покажи слой тени только при экспорте", "show the shadows layer only on export"),
        ("включи видимость слоя небо нет ничего не меняй", "show the sky layer wait don't change anything"),
        ("не показывай слой логотип", "don't make the logo layer visible"),
    ),
    "hide_layer": (
        ("спрячь слой рамка в рисунке", "hide the frame layer in the drawing", ("рамка", "frame")),
        ("выключи видимость слоя тени", "turn off visibility for the shadows layer", ("тени", "shadows")),
        ("убери глазок у слоя фон в редакторе", "switch off the eye icon for the background layer in the editor", ("фон", "background")),
        ("скрой слой блики на холсте", "hide the highlights layer on the canvas", ("блики", "highlights")),
        ("мне мешает слой текст сделай его невидимым", "the text layer is in my way make it invisible", ("текст", "text")),
        ("пусть на изображении перестанет отображаться слой логотип", "stop displaying the logo layer in the image", ("логотип", "logo")),
        ("надо скрыть слой с названием контур без удаления", "conceal the layer called outline without deleting it", ("контур", "outline")),
        ("в панели слоёв отключи показ слоя небо", "in the layers panel turn off the sky layer", ("небо", "sky")),
        ("удали слой рамка насовсем", "permanently delete the frame layer"),
        ("заблокируй слой текст чтобы я его случайно не сдвинул", "lock the text layer so I don't move it by accident"),
        ("убери с экрана панель слоёв", "hide the layers panel"),
        ("скрой все слои кроме слоя фон", "hide every layer except the background layer"),
        ("спрячь слой тени нет отбой", "hide the shadows layer actually cancel that"),
        ("не отключай видимость слоя контур", "don't turn off visibility of the outline layer"),
    ),
    "set_left_margin": (
        ("сделай в документе левое поле 25 миллиметров", "set the document's left margin to 25 millimeters", 25),
        ("оставь слева на страницах двадцать миллиметров под переплёт", "leave twenty millimeters on the left of each page for binding", 20),
        ("в настройках полей слева поставь 12 миллиметров", "in page setup put 12 millimeters for the left margin", 12),
        ("от левого края листа до начала текста оставь тридцать миллиметров", "start the text thirty millimeters from the left edge of the page", 30),
        ("левое поле на всех страницах нужно шириной в 18 миллиметров", "I need an 18 millimeter left margin throughout the document", 18),
        ("поменяй размер поля слева на пятнадцать миллиметров", "change the left page margin to fifteen millimeters", 15),
        ("от левого края страницы до текста должно быть 22 миллиметра", "make the gap between the left page edge and the text 22 millimeters", 22),
        ("установи для страниц поле в десять миллиметров с левой стороны", "give the pages a ten millimeter margin on the left", 10),
        ("установи для страниц поле справа 25 миллиметров", "set the right page margin to 25 millimeters"),
        ("сдвинь выделенный абзац влево на десять миллиметров", "move the selected paragraph ten millimeters to the left"),
        ("какой размер левого поля сейчас у документа", "what is the current left margin of this document"),
        ("сделай слева поле 20 миллиметров только на первой странице", "set a 20 millimeter left margin on the first page only"),
        ("оставь слева на странице 12 миллиметров хотя нет забудь", "leave 12 millimeters on the left of the page actually never mind"),
        ("не меняй левое поле документа на пятнадцать миллиметров", "don't change the document's left margin to fifteen millimeters"),
    ),
    "set_top_margin": (
        ("задай верхнее поле документа 18 миллиметров", "set the top margin of the document to 18 millimeters", 18),
        ("над текстом на всех страницах оставь по десять миллиметров", "leave ten millimeters above the text on every page", 10),
        ("от верха листа до начала текста нужно 25 миллиметров", "I need 25 millimeters from the top of the page to the text", 25),
        ("в параметрах страницы поменяй поле сверху на двадцать миллиметров", "change the top margin in page setup to twenty millimeters", 20),
        ("сверху каждой страницы должно быть поле 12 миллиметров", "give each page a 12 millimeter margin at the top", 12),
        ("сделай отступ от верхнего края документа в пятнадцать миллиметров", "start the document fifteen millimeters below the top edge of the paper", 15),
        ("мне нужно поле в 22 миллиметра сверху на страницах", "I want a 22 millimeter top page margin", 22),
        ("для верхнего поля листа выбери тридцать миллиметров", "choose thirty millimeters for the top margin of the page", 30),
        ("установи нижнее поле страницы 18 миллиметров", "set the bottom page margin to 18 millimeters"),
        ("обрежь сверху 12 миллиметров у изображения", "crop 12 millimeters off the top of the image"),
        ("поставь верхний колонтитул в десяти миллиметрах от края страницы", "position the header ten millimeters from the top of the page"),
        ("задай верхнее поле 25 миллиметров только на чётных страницах", "set the top margin to 25 millimeters on even pages only"),
        ("верхнее поле на странице поставь 18 миллиметров ой нет оставь как было", "set the top page margin to 18 millimeters wait leave it alone"),
        ("не ставь верхнее поле страницы в двадцать миллиметров", "do not set a twenty millimeter top page margin"),
    ),
    "bike_resistance": (
        ("выбери на велотренажёре уровень нагрузки 7", "set the exercise bike resistance to level 7", 7),
        ("на велосипеде в зале поставь сопротивление педалей на пять", "put the gym bike's pedal resistance on five", 5),
        ("хочу крутить педали потяжелее поставь на велотренажёре уровень 12", "make pedaling harder on the exercise bike take it to level 12", 12),
        ("переведи велотренажёр на уровень сопротивления три", "switch the stationary bike to resistance level three", 3),
        ("для велотренировки мне нужна нагрузка 8", "I need resistance 8 for my indoor cycling workout", 8),
        ("сделай педали велотренажёра полегче выставь уровень четыре", "ease up the pedals on the exercise bike set level four", 4),
        ("поставь нагрузку на велотренажёре на отметку 10", "dial the resistance on the spin bike to 10", 10),
        ("настрой сопротивление велотренажёра на уровень шесть", "adjust my exercise bike to level six resistance", 6),
        ("увеличь нагрузку на велотренажёре на три уровня", "increase the bike resistance by three levels"),
        ("покажи какой уровень нагрузки стоит на велотренажёре", "what resistance level is the exercise bike set to"),
        ("поставь сопротивление гребного тренажёра на 7", "put the rowing machine on resistance level 7"),
        ("на велотренажёре задай целевую скорость 12 километров в час", "set a speed target of 12 kilometers per hour on the exercise bike"),
        ("выставь на велотренажёре нагрузку 8 нет я передумал", "put the bike on resistance 8 no I changed my mind"),
        ("не ставь сопротивление педалей велотренажёра на пять", "don't set my exercise bike resistance to five"),
    ),
    "bike_duration": (
        ("задай тренировку на велотренажёре на 35 минут", "set the exercise bike workout for 35 minutes", 35),
        ("хочу крутить педали на тренажёре двадцать минут поставь это время", "I want to ride the stationary bike for twenty minutes set that duration", 20),
        ("длительность занятия на велотренажёре пусть будет 12 минут", "make my exercise bike session 12 minutes long", 12),
        ("в программе велотренажёра выбери время сорок пять минут", "choose forty five minutes for the duration on the bike console", 45),
        ("выставь на домашнем велотренажёре 30 минут езды", "program the indoor bike for a 30 minute ride", 30),
        ("настрой велотренажёр на занятие в пятнадцать минут", "set up a fifteen minute session on the exercise bike", 15),
        ("поменяй время тренировки на велотренажёре на 25 минут", "change the workout length on the stationary bike to 25 minutes", 25),
        ("поставь десять минут в поле времени на велотренажёре", "enter ten minutes in the workout time field on the spin bike", 10),
        ("добавь к тренировке на велотренажёре десять минут", "add ten minutes to my current bike workout"),
        ("запиши что я уже отзанимался на велотренажёре 35 минут", "log the 35 minutes I already spent on the exercise bike"),
        ("настрой беговую дорожку на занятие в двадцать минут", "set up a twenty minute session on the treadmill"),
        ("сколько минут осталось на велотренажёре", "how many minutes are left on my bike workout"),
        ("занятие на велотренажёре сделай 12 минут погодите отбой", "make the bike workout 12 minutes wait cancel that"),
        ("не меняй длительность тренировки на велотренажёре на сорок пять минут", "don't change the exercise bike session to forty five minutes"),
    ),
    "award_points": (
        ("добавь команде тигры 5 очков в викторине", "add 5 points to the tigers in the quiz", ("тигры", "tigers"), 5),
        ("за правильный ответ начисли команде север три балла", "award north three points for the correct answer", ("север", "north"), 3),
        ("у команды искра в викторине плюс 10 очков запиши", "put 10 more points on the quiz board for team spark", ("искра", "spark"), 10),
        ("прибавь к счёту команды совы в викторине два очка", "increase the owls' quiz score by two points", ("совы", "owls"), 2),
        ("за этот вопрос дай 7 баллов команде ракета", "give team rocket 7 points for this question", ("ракета", "rocket"), 7),
        ("четыре дополнительных очка в викторине присуди команде маяк", "grant team beacon four bonus points in the quiz", ("маяк", "beacon"), 4),
        ("команде волна засчитай ещё 15 баллов за ответ", "credit team wave with another 15 points for their answer", ("волна", "wave"), 15),
        ("в викторине команда кедр заработала шесть очков прибавь их", "team cedar earned six points in the quiz add them to the score", ("кедр", "cedar"), 6),
        ("поставь итоговый счёт команды тигры ровно 5 очков", "set the tigers' total score to exactly 5 points"),
        ("сколько очков набрала команда север в викторине", "how many points has team north scored in the quiz"),
        ("прибавь по два балла всем командам викторины", "give every quiz team two extra points"),
        ("увеличь время ответа команды волна на 15 секунд", "give team wave 15 extra seconds to answer"),
        ("добавь команде искра 10 баллов за ответ стой я передумал", "give team spark 10 points for the answer wait I changed my mind"),
        ("не прибавляй команде совы два очка в викторине", "do not add two points to the owls' quiz score"),
    ),
    "deduct_points": (
        ("сними у команды ракета 5 баллов за подсказку", "deduct 5 points from team rocket for using a hint", ("ракета", "rocket"), 5),
        ("вычти из счёта команды волна в викторине два очка", "subtract two points from team wave's quiz score", ("волна", "wave"), 2),
        ("за ошибку в ответе оштрафуй команду тигры на 10 баллов", "penalize the tigers by 10 points for the wrong answer", ("тигры", "tigers"), 10),
        ("уменьши счёт команды кедр на три очка в викторине", "lower team cedar's quiz score by three points", ("кедр", "cedar"), 3),
        ("у команды север в викторине забери 7 очков", "take 7 points away from team north in the quiz", ("север", "north"), 7),
        ("команде искра за этот вопрос запиши минус шесть баллов", "dock team spark six points for that question", ("искра", "spark"), 6),
        ("убери лишние 15 очков из результата команды маяк в викторине", "take the extra 15 points off team beacon's quiz result", ("маяк", "beacon"), 15),
        ("спиши четыре балла у команды совы за неверный ответ", "knock four points off the owls for a wrong answer", ("совы", "owls"), 4),
        ("обнули счёт команды ракета в викторине", "reset team rocket's quiz score to zero"),
        ("убери команду кедр из таблицы результатов", "remove team cedar from the scoreboard"),
        ("сократи время ответа команды север на 7 секунд", "reduce team north's answer time by 7 seconds"),
        ("покажи за что сняли 10 баллов у команды тигры", "show why the tigers lost 10 points"),
        ("вычти у команды волна два очка в викторине хотя нет забудь", "deduct two quiz points from team wave actually forget it"),
        ("не снимай с команды ракета 5 баллов за подсказку", "don't dock team rocket 5 points for a hint"),
    ),
    "watch_notifications": (
        ("включи уведомления приложения почта на часах", "turn on mail notifications on my watch", ("почта", "mail"), True),
        ("на умных часах отключи оповещения из приложения новости", "disable alerts from the news app on my smartwatch", ("новости", "news"), False),
        ("хочу получать на часы уведомления приложения календарь", "I want calendar notifications on my watch", ("календарь", "calendar"), True),
        ("перестань присылать на часы уведомления приложения спорт", "stop sending sports app notifications to my watch", ("спорт", "sports"), False),
        ("запрети приложению погода показывать уведомления на часах", "block the weather app from showing notifications on my watch", ("погода", "weather"), False),
        ("разреши оповещения на часах для приложения банк", "allow alerts on the watch for the banking app", ("банк", "banking"), True),
        ("убери уведомления приложения карты на часах насовсем", "switch off maps notifications on the smartwatch for good", ("карты", "maps"), False),
        ("пусть часы снова показывают оповещения приложения сообщения", "let my watch show alerts from messages again", ("сообщения", "messages"), True),
        ("убери с часов уже пришедшие уведомления приложения новости", "clear the news notifications already on my watch"),
        ("включи уведомления приложения банк на телефоне", "turn on notifications for the banking app on my phone"),
        ("поменяй звук уведомлений приложения почта на часах", "change the mail notification sound on my watch"),
        ("выключи уведомления приложения спорт на часах на один час", "silence sports app alerts on my watch for one hour"),
        ("включи уведомления приложения календарь на часах нет оставь как есть", "enable calendar alerts on my watch no leave it as it is"),
        ("не отключай уведомления приложения погода на часах", "don't disable weather alerts on the watch"),
    ),
    "desktop_notifications": (
        ("отключи уведомления приложения почта на компьютере", "turn off desktop notifications for mail", ("почта", "mail"), False),
        ("пусть на компьютере появляются оповещения приложения новости", "let news app alerts appear on my computer", ("новости", "news"), True),
        ("разреши приложению сообщения присылать уведомления на рабочий стол", "allow the messages app to send notifications to my desktop", ("сообщения", "messages"), True),
        ("выключи на ноутбуке оповещения из приложения банк", "disable banking app notifications on my laptop", ("банк", "banking"), False),
        ("на компьютере хочу снова видеть уведомления приложения карты", "I want to see maps notifications on the computer again", ("карты", "maps"), True),
        ("заблокируй уведомления приложения календарь на компьютере", "block calendar alerts on my desktop", ("календарь", "calendar"), False),
        ("для приложения погода включи показ уведомлений на рабочем столе", "enable desktop notifications for the weather app", ("погода", "weather"), True),
        ("на компьютере перестань показывать уведомления приложения спорт", "stop showing sports app notifications on my computer", ("спорт", "sports"), False),
        ("отключи только звук уведомлений приложения почта на компьютере", "mute only the sound of desktop mail notifications"),
        ("включи уведомления приложения календарь на планшете", "enable calendar notifications on my tablet"),
        ("проверь разрешены ли уведомления приложения новости на рабочем столе", "check if desktop notifications are allowed for the news app"),
        ("выключи все уведомления на ноутбуке", "turn off all notifications on my laptop"),
        ("отключи уведомления приложения почта на ноутбуке нет я передумал", "disable mail alerts on my laptop wait I changed my mind"),
        ("не включай уведомления приложения карты на компьютере", "do not enable desktop notifications for maps"),
    ),
}


def _orders():
    """Swap unrelated targets in one slot. Both menus serve both conditions."""
    rng = random.Random("novel11/menus-v1")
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
