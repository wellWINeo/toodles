"""Public voice actions and localized argument descriptions for experiment 20."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    book = ("title", "string", "Название книги в каталоге", "Title of the book in the catalog")
    city = ("city", "string", "Город наблюдения", "City for the observation")
    width = ("pixels", "integer", "Ширина изображения в пикселях", "Image width in pixels")
    height = ("pixels", "integer", "Высота изображения в пикселях", "Image height in pixels")
    speed = ("kph", "integer", "Скорость в километрах в час", "Speed in kilometers per hour")
    slope = ("percent", "integer", "Процент уклона полотна", "Incline as a percentage")
    deck = ("deck", "string", "Название учебной колоды", "Name of the study deck")
    count = ("count", "integer", "Сколько карточек взять для занятия", "Number of flashcards for this session")
    app = ("app", "string", "Название приложения", "Application name")
    mic = ("allowed", "boolean", "Разрешить ли приложению запись с микрофона", "Whether to allow microphone use")
    gps = ("allowed", "boolean", "Разрешить ли определять местоположение", "Whether to allow location access")
    return [
        action("suggest_chess_move", "Подсказать лучший следующий ход в текущей шахматной партии",
               "Suggest the best next move in the current chess game"),
        action("resign_chess_game", "Сдаться в текущей шахматной партии и признать поражение",
               "Resign the current game of chess and concede defeat"),
        action("identify_current_song", "Определить название песни и исполнителя по музыке вокруг",
               "Identify the title and artist of a song playing nearby"),
        action("display_current_lyrics", "Показать текст песни, которая сейчас звучит рядом",
               "Show the lyrics of the song currently playing nearby"),
        action("check_library_book", "Проверить наличие свободного экземпляра книги в библиотеке по названию",
               "Check whether a book is available at the library by title", book),
        action("hold_library_book", "Забронировать экземпляр книги в библиотеке для выдачи по названию",
               "Place a library book on hold for pickup by title", book),
        action("sunrise_in_city", "Узнать местное время сегодняшнего восхода солнца в городе",
               "Look up today's local sunrise time in a city", city),
        action("sunset_in_city", "Узнать местное время сегодняшнего захода солнца в городе",
               "Look up today's local sunset time in a city", city),
        action("resize_image_width", "Изменить ширину текущей картинки до указанного числа пикселей",
               "Resize the current image to a given width in pixels", width),
        action("resize_image_height", "Изменить высоту текущей картинки до указанного числа пикселей",
               "Resize the current image to a given height in pixels", height),
        action("treadmill_speed", "Установить скорость движения беговой дорожки",
               "Set the belt speed on the treadmill", speed),
        action("treadmill_incline", "Установить угол подъёма беговой дорожки в процентах",
               "Set the percent incline on the treadmill", slope),
        action("learn_new_cards", "Начать изучение заданного количества новых карточек из колоды",
               "Start learning a given number of unseen flashcards from a deck", deck, count),
        action("review_old_cards", "Начать повторение заданного количества ранее изученных карточек из колоды",
               "Start reviewing a given number of previously studied flashcards from a deck", deck, count),
        action("app_microphone_access", "Разрешить или запретить приложению использовать микрофон телефона",
               "Grant or deny an app access to the phone microphone", app, mic),
        action("app_location_access", "Разрешить или запретить приложению получать геопозицию телефона",
               "Grant or deny an app access to the phone's location", app, gps),
    ]
