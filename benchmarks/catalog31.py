"""Public voice actions and localized argument descriptions for experiment 31."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    painter = ("painter", "string", "Фамилия художника", "Painter's last name")
    employer = ("employer", "string", "Название компании", "Company name")
    role = ("role", "string", "Название должности", "Job title")
    temperature = ("degrees", "integer", "Температура воды в градусах Цельсия", "Water temperature in degrees Celsius")
    hours = ("hours", "integer", "Число часов работы за сутки", "Number of operating hours per day")
    preset = ("preset", "integer", "Номер ячейки памяти радиоприёмника", "Radio preset number")
    restaurant = ("restaurant", "string", "Название ресторана", "Restaurant name")
    score = ("score", "integer", "Оценка по десятибалльной шкале", "Rating on a scale of one to ten")
    city = ("city", "string", "Город на карте", "City on the map")
    traffic = ("enabled", "boolean", "Показывать ли пробки", "Whether to display traffic congestion")
    cycling = ("enabled", "boolean", "Показывать ли велодорожки", "Whether to display bike paths")
    return [
        action("robot_stand_up", "Попросить робота встать на ноги",
               "Make the robot stand up"),
        action("robot_sit_down", "Попросить робота сесть",
               "Make the robot sit down"),
        action("expand_file_tree", "Развернуть все ветви дерева файлов",
               "Expand every branch of the file tree"),
        action("collapse_file_tree", "Свернуть все ветви дерева файлов",
               "Collapse every branch of the file tree"),
        action("painter_birthplace", "Узнать место рождения художника",
               "Look up a painter's birthplace", painter),
        action("painter_birth_year", "Узнать год рождения художника",
               "Look up a painter's year of birth", painter),
        action("jobs_by_employer", "Найти открытые вакансии у конкретного работодателя",
               "Find job openings at a particular employer", employer),
        action("jobs_by_title", "Найти открытые вакансии по названию должности",
               "Find job openings by job title", role),
        action("pool_water_temperature", "Задать желаемую температуру воды в бассейне",
               "Set the target water temperature in the swimming pool", temperature),
        action("pool_filter_duration", "Задать суточную продолжительность фильтрации воды в бассейне",
               "Set how long the pool filter runs each day", hours),
        action("radio_save_preset", "Записать текущую радиостанцию в ячейку памяти приёмника",
               "Save the current radio station to a numbered preset", preset),
        action("radio_play_preset", "Включить радиостанцию из ячейки памяти приёмника",
               "Tune to a saved radio station by preset number", preset),
        action("rate_restaurant_food", "Оценить кухню ресторана",
               "Rate the food at a restaurant", restaurant, score),
        action("rate_restaurant_service", "Оценить обслуживание в ресторане",
               "Rate the service at a restaurant", restaurant, score),
        action("city_map_traffic", "Включить или отключить показ пробок на карте города",
               "Show or hide traffic congestion on the city map", city, traffic),
        action("city_map_bike_paths", "Включить или отключить показ велодорожек на карте города",
               "Show or hide bike paths on the city map", city, cycling),
    ]
