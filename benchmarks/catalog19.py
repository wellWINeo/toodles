"""Public voice actions and localized argument descriptions for experiment 19."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    city = ("city", "string", "Город проведения мероприятия", "City hosting the event")
    parcel = ("parcel", "string", "Название посылки в приложении доставки", "Parcel label in the delivery app")
    dim = ("seconds", "integer", "Секунды до снижения яркости", "Seconds of inactivity before dimming")
    lock = ("seconds", "integer", "Секунды до автоматической блокировки", "Seconds of inactivity before locking")
    height = ("centimeters", "integer", "Высота столешницы в сантиметрах", "Desktop height in centimeters")
    food = ("food", "string", "Название продукта в запросе", "Food name as spoken")
    weight = ("grams", "integer", "Масса продукта в граммах", "Food weight in grams")
    plant = ("plant", "string", "Название растения", "Plant name")
    water = ("enabled", "boolean", "Напоминать ли о поливе", "Whether to send watering reminders")
    feed = ("enabled", "boolean", "Напоминать ли о подкормке", "Whether to send fertilizer reminders")
    return [
        action("show_intercom_video", "Показать живое видео с домофона на входе",
               "Display live video from the front door intercom"),
        action("start_intercom_talk", "Включить двустороннюю голосовую связь через домофон",
               "Start a two-way voice conversation on the door intercom"),
        action("save_parking_spot", "Запомнить текущее местоположение как место парковки автомобиля",
               "Save the current location as the car's parking spot"),
        action("show_parking_spot", "Показать на карте сохранённое место парковки автомобиля",
               "Show the saved parking location on the map"),
        action("find_concerts", "Найти предстоящие концерты в указанном городе",
               "Find upcoming live music concerts in a city", city),
        action("find_plays", "Найти предстоящие театральные спектакли в указанном городе",
               "Find upcoming theater plays in a city", city),
        action("locate_parcel", "Узнать последнее известное местоположение посылки по названию",
               "Look up the last known location of a named parcel", parcel),
        action("parcel_delivery_time", "Узнать ожидаемую дату или время доставки посылки по названию",
               "Check the expected delivery time of a named parcel", parcel),
        action("set_screen_dim_delay", "Задать время бездействия до автоматического затемнения экрана планшета",
               "Set how long the tablet waits before dimming the screen when idle", dim),
        action("set_tablet_lock_delay", "Задать время бездействия до автоматической блокировки планшета",
               "Set how long the tablet waits before locking automatically when idle", lock),
        action("save_seated_desk_height", "Сохранить высоту регулируемого стола для работы сидя",
               "Save the adjustable desk height preset for sitting", height),
        action("save_standing_desk_height", "Сохранить высоту регулируемого стола для работы стоя",
               "Save the adjustable desk height preset for standing", height),
        action("food_calories", "Узнать калорийность порции продукта указанной массы",
               "Look up the calories in a given weight of food", food, weight),
        action("food_protein", "Узнать содержание белка в порции продукта указанной массы",
               "Look up the protein content in a given weight of food", food, weight),
        action("plant_watering_reminders", "Включить или отключить напоминания о поливе комнатного растения",
               "Enable or disable reminders to water a houseplant", plant, water),
        action("plant_fertilizer_reminders", "Включить или отключить напоминания об удобрении комнатного растения",
               "Enable or disable reminders to fertilize a houseplant", plant, feed),
    ]
