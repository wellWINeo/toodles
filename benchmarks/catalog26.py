"""Public voice actions and localized argument descriptions for experiment 26."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    artist = ("artist", "string", "Имя музыканта или название группы", "Name of the artist or band")
    country = ("country", "string", "Название страны", "Name of the country")
    light = ("percent", "integer", "Яркость изображения в процентах", "Picture brightness as a percentage")
    color = ("percent", "integer", "Насыщенность цветов в процентах", "Color saturation as a percentage")
    length = ("minutes", "integer", "Продолжительность встречи в минутах", "Length of the meeting in minutes")
    advance = ("minutes", "integer", "За сколько минут предупредить о встрече", "Minutes of advance notice for the meeting")
    city = ("city", "string", "Город прогноза погоды", "City for the weather forecast")
    offset = ("days", "integer", "Количество дней от сегодняшнего дня", "Number of days from today")
    alarm = ("alarm", "string", "Название будильника", "Alarm label")
    vibration = ("enabled", "boolean", "Вибрировать ли при срабатывании будильника", "Whether to vibrate when the alarm rings")
    snooze = ("enabled", "boolean", "Можно ли отложить сигнал при срабатывании", "Whether the alarm can be snoozed")
    return [
        action("lock_vehicle_doors", "Запереть все двери автомобиля центральным замком",
               "Lock all car doors using the central locking system"),
        action("unlock_vehicle_doors", "Открыть замки всех дверей автомобиля",
               "Unlock all the doors of the car"),
        action("read_web_page", "Прочитать вслух текст текущей страницы в браузере",
               "Read the text of the current web page aloud"),
        action("web_page_pdf", "Сохранить текущую страницу браузера в виде файла PDF",
               "Save the current web page as a PDF file"),
        action("latest_music_release", "Найти самый свежий музыкальный релиз исполнителя",
               "Find the most recent music release by an artist", artist),
        action("popular_music_tracks", "Показать самые популярные песни исполнителя",
               "List the most popular tracks by an artist", artist),
        action("country_capital", "Узнать название столицы страны",
               "Look up the capital city of a country", country),
        action("country_currency", "Узнать название денежной единицы страны",
               "Look up the currency used in a country", country),
        action("projector_brightness", "Отрегулировать яркость картинки на проекторе",
               "Set the brightness of the projected image", light),
        action("projector_saturation", "Отрегулировать насыщенность цветов изображения на проекторе",
               "Set the color saturation of the projected image", color),
        action("calendar_meeting_duration", "Изменить продолжительность выбранной встречи в календаре",
               "Change the duration of the selected calendar meeting", length),
        action("calendar_meeting_notice", "Задать время напоминания перед началом выбранной встречи в календаре",
               "Set how long before the selected calendar meeting to send a reminder", advance),
        action("forecast_high", "Узнать максимальную температуру воздуха в городе на указанный день в будущем",
               "Look up the forecast high temperature in a city for a future day", city, offset),
        action("forecast_low", "Узнать минимальную температуру воздуха в городе на указанный день в будущем",
               "Look up the forecast low temperature in a city for a future day", city, offset),
        action("alarm_vibration", "Включить или отключить вибрацию для будильника по названию",
               "Enable or disable vibration for a named alarm", alarm, vibration),
        action("alarm_snooze", "Включить или отключить возможность отложить сигнал будильника по названию",
               "Enable or disable the snooze option for a named alarm", alarm, snooze),
    ]
