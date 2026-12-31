"""Public voice actions and localized argument descriptions for experiment 16."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    airport = ("airport", "string", "Название аэропорта", "Airport name")
    contact = ("contact", "string", "Имя человека из контактов", "Name of a saved contact")
    cruise = ("speed", "integer", "Поддерживаемая скорость в километрах в час", "Cruising speed in km/h")
    warning = ("speed", "integer", "Порог предупреждения в километрах в час", "Alert threshold in km/h")
    episode = ("episode", "integer", "Номер серии в текущем сезоне", "Episode number in the current season")
    product = ("product", "string", "Название товара в запросе", "Product name as spoken")
    count = ("count", "integer", "На сколько единиц изменить количество", "Number of units to add or remove")
    city = ("city", "string", "Город для прогноза", "City for the forecast")
    rain = ("enabled", "boolean", "Предупреждать ли о дожде", "Whether to send rain alerts")
    wind = ("enabled", "boolean", "Предупреждать ли о сильном ветре", "Whether to send high wind alerts")
    return [
        action("record_stopwatch_lap", "Отметить круг на работающем секундомере без остановки отсчёта",
               "Record a lap on the running stopwatch without stopping it"),
        action("reset_stopwatch", "Сбросить показания секундомера до нуля вместе со всеми кругами",
               "Reset the stopwatch to zero and clear all lap times"),
        action("read_clipboard_aloud", "Прочитать вслух текст из буфера обмена телефона",
               "Read the text currently on the phone's clipboard aloud"),
        action("clear_clipboard", "Удалить текущее содержимое буфера обмена телефона",
               "Clear the current contents of the phone's clipboard"),
        action("airport_arrivals", "Показать текущее табло прибывающих рейсов выбранного аэропорта",
               "Show the live arrivals board for an airport", airport),
        action("airport_departures", "Показать текущее табло вылетающих рейсов выбранного аэропорта",
               "Show the live departures board for an airport", airport),
        action("contact_birthday", "Найти дату рождения человека в адресной книге",
               "Look up a contact's birthday in the address book", contact),
        action("contact_phone_number", "Найти номер телефона человека в адресной книге",
               "Look up a contact's phone number in the address book", contact),
        action("set_cruise_speed", "Задать скорость, которую поддерживает круиз-контроль автомобиля",
               "Set the speed the car's cruise control should maintain", cruise),
        action("set_speed_warning", "Установить порог предупреждения водителя о превышении скорости",
               "Set the speed above which the car warns the driver", warning),
        action("play_series_episode", "Начать просмотр серии по номеру в текущем сезоне выбранного сериала",
               "Play a numbered episode from the current season of the selected TV show", episode),
        action("download_series_episode", "Скачать серию по номеру из текущего сезона для просмотра без интернета",
               "Download a numbered episode from the current season for offline viewing", episode),
        action("add_cart_units", "Добавить указанное количество товара в корзину интернет-магазина",
               "Add a number of units of a product to the online shopping cart", product, count),
        action("remove_cart_units", "Убрать указанное количество единиц товара из корзины интернет-магазина",
               "Remove a number of units of a product from the online shopping cart", product, count),
        action("set_rain_alerts", "Включить или выключить уведомления о прогнозируемом дожде в указанном городе",
               "Enable or disable notifications when rain is forecast for a city", city, rain),
        action("set_wind_alerts", "Включить или выключить уведомления о прогнозируемом сильном ветре в указанном городе",
               "Enable or disable notifications when high winds are forecast for a city", city, wind),
    ]
