"""Localized schemas for the independent experiment 11 benchmark."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def label(ru, en):
        return ru if lang == "ru" else en

    def tool(name, ru, en, *fields):
        props = {key: dict(type=kind, description=label(r, e)) for key, kind, r, e in fields}
        return dict(name=name, description=label(ru, en),
                    parameters=dict(type="object", required=list(props), properties=props))

    sender = ("sender", "string", "Имя отправителя", "Sender's display name")
    keyword = ("keyword", "string", "Слово из темы письма", "Word in the subject line")
    layer = ("layer", "string", "Название слоя", "Layer name")
    mm = ("millimeters", "integer", "Размер поля в миллиметрах", "Margin width in millimeters")
    level = ("level", "integer", "Уровень сопротивления", "Resistance level")
    minutes = ("minutes", "integer", "Длительность в минутах", "Duration in minutes")
    team = ("team", "string", "Название команды", "Team name")
    points = ("points", "integer", "Количество очков", "Number of points")
    app = ("app", "string", "Название приложения", "App name")
    enabled = ("enabled", "boolean", "Показывать ли уведомления", "Whether to show notifications")

    # Each adjacent pair describes different actions on the same system.
    return [
        tool("start_screen_share", "Начать демонстрацию всего экрана на видеовстрече",
             "Share the entire screen in the current video meeting"),
        tool("stop_screen_share", "Завершить демонстрацию экрана на видеовстрече",
             "Stop sharing the screen in the current video meeting"),
        tool("dock_vacuum", "Отправить робот-пылесос на зарядную станцию",
             "Send the robot vacuum back to its charging dock"),
        tool("empty_vacuum", "Запустить выгрузку мусора из робота-пылесоса в контейнер станции",
             "Empty the robot vacuum's dust bin into the dock's collection bag"),
        tool("mail_by_sender", "Найти письма от указанного отправителя",
             "Find emails from a particular sender", sender),
        tool("mail_by_subject", "Найти письма со словом в теме",
             "Find emails containing a keyword in the subject", keyword),
        tool("show_layer", "Сделать слой видимым в графическом редакторе",
             "Make a layer visible in the graphics editor", layer),
        tool("hide_layer", "Скрыть слой в графическом редакторе",
             "Hide a layer in the graphics editor", layer),
        tool("set_left_margin", "Установить левое поле страниц документа",
             "Set the left page margin of the document", mm),
        tool("set_top_margin", "Установить верхнее поле страниц документа",
             "Set the top page margin of the document", mm),
        tool("bike_resistance", "Выбрать уровень нагрузки на велотренажёре",
             "Set the pedal resistance level on the exercise bike", level),
        tool("bike_duration", "Задать длительность тренировки на велотренажёре",
             "Set the workout duration on the exercise bike", minutes),
        tool("award_points", "Прибавить очки команде в викторине",
             "Add points to a team's score in the quiz", team, points),
        tool("deduct_points", "Снять очки с команды в викторине",
             "Subtract points from a team's score in the quiz", team, points),
        tool("watch_notifications", "Включить или отключить уведомления приложения на умных часах",
             "Turn app notifications on or off on the smartwatch", app, enabled),
        tool("desktop_notifications", "Включить или отключить уведомления приложения на компьютере",
             "Turn desktop notifications on or off for an app", app, enabled),
    ]
