"""Public voice actions and localized argument descriptions for experiment 23."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    word = ("word", "string", "Слово из запроса", "Word from the request")
    mountain = ("mountain", "string", "Название горной вершины", "Mountain name")
    music = ("percent", "integer", "Процент от максимальной громкости музыки", "Percentage of maximum music volume")
    call = ("percent", "integer", "Процент от максимальной громкости разговора", "Percentage of maximum call volume")
    radius = ("millimeters", "integer", "Радиус в миллиметрах", "Radius in millimeters")
    side = ("millimeters", "integer", "Длина стороны в миллиметрах", "Side length in millimeters")
    child = ("child", "string", "Имя ребёнка в семейном профиле", "Child's name in the family profile")
    time = ("minutes", "integer", "Сколько минут разрешено в день", "Allowed minutes per day")
    sport = ("sport", "string", "Вид спортивной тренировки", "Workout type")
    pause = ("enabled", "boolean", "Включена ли автоматическая пауза при остановке", "Whether to pause automatically when motion stops")
    track = ("enabled", "boolean", "Сохранять ли пройденный путь по спутниковым координатам", "Whether to record the GPS route")
    return [
        action("accept_meeting_invite", "Принять открытое приглашение на встречу и подтвердить участие",
               "Accept the meeting invitation on screen and confirm attendance"),
        action("decline_meeting_invite", "Отклонить открытое приглашение на встречу и сообщить об отказе",
               "Decline the meeting invitation on screen and send a negative response"),
        action("read_wallet_balance", "Назвать текущий остаток средств в электронном кошельке",
               "Read out the current balance of the digital wallet"),
        action("read_last_wallet_payment", "Назвать сумму последней совершённой оплаты электронным кошельком",
               "Read out the amount of the last payment made with the digital wallet"),
        action("spell_aloud", "Произнести слово по буквам в правильном порядке",
               "Spell a word out loud one letter at a time", word),
        action("count_syllables", "Подсчитать количество слогов в слове",
               "Count how many syllables a word contains", word),
        action("peak_elevation", "Узнать высоту горной вершины над уровнем моря",
               "Find how high a mountain peak is above sea level", mountain),
        action("peak_country", "Узнать в какой стране находится горная вершина",
               "Find which country a mountain peak is in", mountain),
        action("headset_media_level", "Настроить громкость воспроизведения музыки в наушниках",
               "Adjust the music playback volume in the headset", music),
        action("headset_call_level", "Настроить громкость голоса собеседника в наушниках при звонках",
               "Adjust how loud the other person sounds on headset phone calls", call),
        action("draw_circle", "Нарисовать на чертеже окружность заданного радиуса",
               "Draw a circle of the requested radius on the drawing", radius),
        action("draw_square", "Нарисовать на чертеже квадрат с заданной длиной стороны",
               "Draw a square with the specified side length on the drawing", side),
        action("weekday_device_limit", "Задать ребёнку ежедневный лимит экранного времени в будние дни",
               "Set a child's daily screen time limit for weekdays", child, time),
        action("weekend_device_limit", "Задать ребёнку ежедневный лимит экранного времени в выходные дни",
               "Set a child's daily screen time limit for weekends", child, time),
        action("workout_auto_pause", "Включить или отключить автопаузу при остановках для выбранного вида тренировок",
               "Enable or disable automatic pausing when stopped for a workout type", sport, pause),
        action("workout_route_recording", "Включить или отключить запись маршрута по GPS для выбранного вида тренировок",
               "Enable or disable GPS route recording for a workout type", sport, track),
    ]
