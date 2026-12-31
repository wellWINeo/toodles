"""Public voice actions and localized argument descriptions for experiment 22."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    meal = ("dish", "string", "Название блюда", "Name of the dish")
    city = ("destination", "string", "Город назначения", "Destination city")
    delay = ("seconds", "integer", "Задержка перед снимком в секундах", "Delay in seconds before taking a photo")
    interval = ("seconds", "integer", "Время между снимками в секундах", "Seconds between photos")
    work = ("seconds", "integer", "Длительность активного этапа в секундах", "Duration of the active phase in seconds")
    rest = ("seconds", "integer", "Длительность паузы между упражнениями в секундах", "Duration of the break between exercises in seconds")
    place = ("venue", "string", "Название места посещения", "Name of the venue")
    tickets = ("quantity", "integer", "Количество входных билетов", "Number of admission tickets")
    person = ("contact", "string", "Имя собеседника", "Contact name")
    online = ("visible", "boolean", "Показывать ли собеседнику статус в сети", "Whether the contact can see online status")
    read = ("enabled", "boolean", "Отправлять ли этому человеку отметки о прочтении", "Whether to send read receipts to this person")
    return [
        action("fold_side_mirrors", "Сложить наружные зеркала автомобиля к дверям",
               "Fold the car's side mirrors in toward the doors"),
        action("unfold_side_mirrors", "Разложить наружные зеркала автомобиля в рабочее положение",
               "Unfold the car's side mirrors into driving position"),
        action("sum_selected_cells", "Посчитать сумму чисел в выделенных ячейках таблицы",
               "Calculate the sum of numbers in the selected spreadsheet cells"),
        action("average_selected_cells", "Найти среднее арифметическое чисел в выделенных ячейках таблицы",
               "Calculate the arithmetic mean of numbers in the selected spreadsheet cells"),
        action("recipe_ingredients", "Перечислить продукты для приготовления блюда по рецепту",
               "List the ingredients needed for a dish from its recipe", meal),
        action("recipe_directions", "Объяснить по шагам как приготовить блюдо по рецепту",
               "Explain how to prepare a dish with step by step cooking instructions", meal),
        action("next_train_departure", "Узнать время отправления ближайшего поезда из текущего города в указанный город",
               "Find the next train departure time from here to a destination city", city),
        action("next_coach_departure", "Узнать время отправления ближайшего междугороднего автобуса из текущего города в указанный город",
               "Find the next intercity bus departure time from here to a destination city", city),
        action("configure_shutter_delay", "Задать задержку автоспуска камеры перед съёмкой",
               "Set the camera self timer delay before taking a picture", delay),
        action("configure_capture_interval", "Задать промежуток между снимками при интервальной съёмке на камеру",
               "Set the spacing between successive photos in camera interval mode", interval),
        action("training_active_duration", "Установить продолжительность каждого упражнения в интервальной тренировке",
               "Set the length of each exercise in an interval workout", work),
        action("training_break_duration", "Установить продолжительность каждого отдыха между упражнениями в интервальной тренировке",
               "Set the length of each rest between exercises in an interval workout", rest),
        action("book_adult_admission", "Забронировать взрослые входные билеты в указанное место",
               "Reserve adult admission tickets for a venue", place, tickets),
        action("book_child_admission", "Забронировать детские входные билеты в указанное место",
               "Reserve child admission tickets for a venue", place, tickets),
        action("contact_online_visibility", "Показать или скрыть от выбранного собеседника мой статус в сети в мессенджере",
               "Show or hide my online status from a specific contact in the messaging app", person, online),
        action("contact_read_receipts", "Включить или отключить отправку выбранному собеседнику отчётов о прочтении сообщений",
               "Turn read receipts on or off for a specific contact in the messaging app", person, read),
    ]
