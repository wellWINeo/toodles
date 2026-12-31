"""Public voice actions and localized argument descriptions for experiment 14."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    author = ("author", "string", "Фамилия автора книги", "Book author's surname")
    narrator = ("narrator", "string", "Фамилия чтеца аудиокниги", "Audiobook narrator's surname")
    destination = ("destination", "string", "Место назначения на карте", "Destination on the map")
    heat = ("degrees", "integer", "Температура духовки в градусах Цельсия", "Oven temperature in Celsius")
    time = ("minutes", "integer", "Время приготовления в минутах", "Cooking time in minutes")
    steps = ("steps", "integer", "Сколько шагов проходить за день", "Target number of steps per day")
    active = ("minutes", "integer", "Целевое число минут активности в день", "Daily target in active minutes")
    pet = ("pet", "string", "Кличка питомца", "Pet's name")
    portion = ("grams", "integer", "Вес одной порции в граммах", "Weight of one portion in grams")
    ration = ("grams", "integer", "Сколько граммов корма выдавать за сутки", "Total grams of food per day")
    club = ("club", "string", "Название футбольного клуба", "Football club name")
    kickoff = ("enabled", "boolean", "Сообщать ли о начале матчей", "Whether to send kickoff alerts")
    score = ("enabled", "boolean", "Присылать ли итоговый счёт", "Whether to send final scores")
    return [
        action("tare_kitchen_scale", "Обнулить кухонные весы с учётом веса тары",
               "Set the kitchen scale to zero with the current container on it"),
        action("read_kitchen_scale", "Озвучить текущее показание кухонных весов",
               "Read the current weight on the kitchen scale aloud"),
        action("select_front_camera", "Переключить камеру телефона на фронтальную для селфи",
               "Switch to the phone's front camera for selfies"),
        action("select_rear_camera", "Переключить камеру телефона на основную с задней стороны",
               "Switch to the main camera on the back of the phone"),
        action("find_audiobooks_by_author", "Найти в библиотеке аудиокниги по фамилии писателя",
               "Search the audiobook library for works written by a given author", author),
        action("find_audiobooks_by_narrator", "Найти в библиотеке аудиокниги по фамилии того, кто их озвучил",
               "Search the audiobook library for books read by a particular narrator", narrator),
        action("walking_directions", "Построить пеший маршрут от текущего местоположения до нужного места",
               "Get walking directions from here to a destination", destination),
        action("driving_directions", "Построить автомобильный маршрут от текущего местоположения до нужного места",
               "Get driving directions from here to a destination", destination),
        action("set_oven_temperature", "Задать температуру нагрева духовки",
               "Set the target temperature of the oven", heat),
        action("set_oven_cook_time", "Задать длительность приготовления блюда в духовке",
               "Set how long the oven should cook the food", time),
        action("set_daily_step_goal", "Изменить дневную цель по шагам в фитнес-трекере",
               "Set the daily step goal on the fitness tracker", steps),
        action("set_daily_activity_goal", "Изменить дневную цель по минутам активности в фитнес-трекере",
               "Set the daily goal for active minutes on the fitness tracker", active),
        action("dispense_pet_food", "Сейчас выдать питомцу одну порцию корма из автоматической кормушки",
               "Dispense a single portion of food for a pet from the automatic feeder now", pet, portion),
        action("set_daily_pet_ration", "Задать в автоматической кормушке суточную норму корма для питомца",
               "Set the daily food allowance for a pet on the automatic feeder", pet, ration),
        action("set_kickoff_alerts", "Включить или отключить уведомления о начале матчей футбольного клуба",
               "Enable or disable alerts when a football club's matches start", club, kickoff),
        action("set_final_score_alerts", "Включить или отключить уведомления с итоговым счётом матчей футбольного клуба",
               "Enable or disable alerts with the final score of a football club's matches", club, score),
    ]
