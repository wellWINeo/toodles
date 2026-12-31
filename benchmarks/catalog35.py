"""Public voice actions and localized argument descriptions for experiment 35."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    lake = ("lake", "string", "Название озера", "Lake name")
    seller = ("seller", "string", "Имя продавца", "Seller's name")
    category = ("category", "string", "Категория товаров", "Product category")
    exhibit = ("exhibit", "integer", "Номер музейного экспоната", "Museum exhibit number")
    score = ("score", "integer", "Новый счёт команды", "New score for the team")
    book = ("book", "string", "Название книги", "Book title")
    pages = ("pages", "integer", "Количество прочитанных страниц", "Number of pages read")
    minutes = ("minutes", "integer", "Время чтения в минутах", "Time spent reading in minutes")
    pizza = ("pizza", "string", "Название пиццы", "Pizza name")
    cheese = ("extra", "boolean", "Нужна ли дополнительная порция сыра", "Whether to include extra cheese")
    sauce = ("spicy", "boolean", "Добавлять ли острый соус", "Whether to include hot sauce")
    return [
        action("simulator_retract_gear", "Убрать шасси самолёта в авиасимуляторе",
               "Retract the aircraft's landing gear in the flight simulator"),
        action("simulator_extend_gear", "Выпустить шасси самолёта в авиасимуляторе",
               "Extend the aircraft's landing gear in the flight simulator"),
        action("center_paragraph", "Выровнять текущий абзац по центру",
               "Center the current paragraph"),
        action("justify_paragraph", "Выровнять текущий абзац по ширине страницы",
               "Justify the current paragraph along both margins"),
        action("lake_surface_area", "Узнать площадь поверхности озера",
               "Look up the surface area of a lake", lake),
        action("lake_maximum_depth", "Узнать максимальную глубину озера",
               "Look up the maximum depth of a lake", lake),
        action("classifieds_by_seller", "Найти объявления о продаже по имени продавца",
               "Search classified ads by seller name", seller),
        action("classifieds_by_category", "Найти объявления о продаже по категории товаров",
               "Search classified ads by product category", category),
        action("museum_play_commentary", "Включить рассказ аудиогида о музейном экспонате по номеру",
               "Play the museum audio guide commentary for a numbered exhibit", exhibit),
        action("museum_show_photo", "Показать фотографию музейного экспоната по номеру",
               "Show a photo of a numbered museum exhibit", exhibit),
        action("scoreboard_home", "Установить счёт команды хозяев на табло",
               "Set the home team's score on the scoreboard", score),
        action("scoreboard_away", "Установить счёт команды гостей на табло",
               "Set the away team's score on the scoreboard", score),
        action("log_reading_pages", "Записать в дневник чтения число страниц книги за один сеанс",
               "Log the number of pages of a book read in one sitting", book, pages),
        action("log_reading_time", "Записать в дневник время чтения книги за один сеанс",
               "Log the number of minutes spent reading a book in one sitting", book, minutes),
        action("pizza_extra_cheese", "Добавить или убрать дополнительную порцию сыра на пицце",
               "Add or remove extra cheese on a pizza", pizza, cheese),
        action("pizza_hot_sauce", "Добавить или убрать острый соус на пицце",
               "Add or remove hot sauce on a pizza", pizza, sauce),
    ]
