"""Public voice actions and localized argument descriptions for experiment 15."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    word = ("word", "string", "Исходное слово для поиска в словаре", "Word to look up in the dictionary")
    shop = ("shop", "string", "Название магазина", "Shop name")
    towels = ("count", "integer", "Количество дополнительных полотенец", "Number of extra towels")
    pillows = ("count", "integer", "Количество дополнительных подушек", "Number of extra pillows")
    angle = ("degrees", "integer", "Угол от горизонтали в градусах", "Angle above horizontal in degrees")
    category = ("category", "string", "Название категории расходов", "Spending category name")
    spent = ("amount", "integer", "Сумма покупки в валюте бюджета", "Purchase amount in the budget currency")
    limit = ("amount", "integer", "Лимит на месяц в валюте бюджета", "Monthly limit in the budget currency")
    network = ("network", "string", "Название сохранённой сети Wi-Fi", "Name of the saved Wi-Fi network")
    join = ("enabled", "boolean", "Подключаться ли автоматически", "Whether to join automatically")
    save = ("enabled", "boolean", "Экономить ли трафик", "Whether to reduce data usage")
    return [
        action("open_garage_door", "Полностью поднять гаражные ворота",
               "Open the garage door all the way"),
        action("close_garage_door", "Полностью опустить гаражные ворота",
               "Close the garage door completely"),
        action("fill_bathtub", "Набрать ванну до обычного уровня с сохранённой температурой воды",
               "Fill the bathtub to the usual level at the saved water temperature"),
        action("drain_bathtub", "Открыть слив и спустить всю воду из ванны",
               "Open the drain to empty the bathtub"),
        action("find_synonyms", "Подобрать в словаре синонимы к слову",
               "Look up words with the same meaning as the given word", word),
        action("find_antonyms", "Подобрать в словаре антонимы к слову",
               "Look up words with the opposite meaning to the given word", word),
        action("store_opening_time", "Узнать время открытия указанного магазина сегодня",
               "Check what time a named store opens today", shop),
        action("store_closing_time", "Узнать время закрытия указанного магазина сегодня",
               "Check what time a named store closes today", shop),
        action("request_hotel_towels", "Попросить принести в текущий гостиничный номер дополнительные полотенца",
               "Request extra towels for the current hotel room", towels),
        action("request_hotel_pillows", "Попросить принести в текущий гостиничный номер дополнительные подушки",
               "Request extra pillows for the current hotel room", pillows),
        action("set_bed_head_angle", "Настроить наклон изголовья регулируемой кровати",
               "Set the angle of the head section of the adjustable bed", angle),
        action("set_bed_foot_angle", "Настроить наклон секции для ног у регулируемой кровати",
               "Set the angle of the foot section of the adjustable bed", angle),
        action("log_expense", "Записать одну трату в указанную категорию личного бюджета",
               "Log a single expense in a personal budget category", category, spent),
        action("set_monthly_budget", "Задать месячный лимит расходов в одной категории личного бюджета",
               "Set the monthly spending limit for a personal budget category", category, limit),
        action("wifi_auto_join", "Включить или отключить автоматическое подключение телефона к выбранной сети Wi-Fi",
               "Enable or disable automatic connection to a saved Wi-Fi network on the phone", network, join),
        action("wifi_low_data_mode", "Включить или отключить на телефоне режим экономии данных в выбранной сети Wi-Fi",
               "Turn low data mode on or off for a saved Wi-Fi network on the phone", network, save),
    ]
