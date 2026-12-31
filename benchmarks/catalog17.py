"""Public voice actions and localized argument descriptions for experiment 17."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    sign = ("sign", "string", "Знак зодиака в запросе", "Zodiac sign as spoken")
    show = ("podcast", "string", "Название подкаста", "Podcast title")
    dice = ("count", "integer", "Сколько кубиков бросить", "Number of dice to roll")
    coins = ("count", "integer", "Сколько монет подбросить", "Number of coins to flip")
    tempo = ("bpm", "integer", "Темп в ударах в минуту", "Tempo in beats per minute")
    meter = ("beats", "integer", "Сколько долей в каждом такте", "Number of beats per bar")
    place = ("place", "string", "Ориентир, от которого искать", "Landmark at the center of the search")
    radius = ("meters", "integer", "Радиус поиска в метрах", "Search radius in meters")
    child = ("child", "string", "Имя детского профиля", "Child profile name")
    spending = ("allowed", "boolean", "Разрешены ли покупки в играх", "Whether in-game purchases are allowed")
    online = ("allowed", "boolean", "Доступна ли сетевая игра", "Whether online multiplayer is allowed")
    return [
        action("brew_espresso", "Приготовить одну стандартную порцию эспрессо в кофемашине",
               "Make one standard espresso in the coffee machine"),
        action("brew_cappuccino", "Приготовить одну стандартную чашку капучино в кофемашине",
               "Make one standard cappuccino in the coffee machine"),
        action("call_elevator_up", "Вызвать лифт на текущий этаж для поездки вверх",
               "Call an elevator to this floor to go up"),
        action("call_elevator_down", "Вызвать лифт на текущий этаж для поездки вниз",
               "Call an elevator to this floor to go down"),
        action("todays_horoscope", "Рассказать гороскоп на сегодня для заданного знака зодиака",
               "Read today's horoscope for a zodiac sign", sign),
        action("tomorrows_horoscope", "Рассказать гороскоп на завтра для заданного знака зодиака",
               "Read tomorrow's horoscope for a zodiac sign", sign),
        action("subscribe_to_podcast", "Подписаться на новые выпуски подкаста по названию",
               "Follow a podcast by name to receive new episodes", show),
        action("unsubscribe_from_podcast", "Отменить подписку на подкаст по названию",
               "Stop following a podcast by name", show),
        action("roll_dice", "Бросить несколько обычных шестигранных кубиков и назвать результаты",
               "Roll a given number of six-sided dice and report the results", dice),
        action("flip_coins", "Подбросить указанное количество монет и назвать результаты",
               "Flip a given number of coins and report heads or tails for each", coins),
        action("set_metronome_tempo", "Изменить темп метронома в ударах в минуту",
               "Set the metronome tempo in beats per minute", tempo),
        action("set_metronome_beats", "Задать количество долей в такте метронома",
               "Set the number of beats in each bar on the metronome", meter),
        action("find_rental_bikes", "Найти свободные прокатные велосипеды в заданном радиусе от ориентира",
               "Find available rental bikes within a given radius of a landmark", place, radius),
        action("find_rental_scooters", "Найти свободные прокатные самокаты в заданном радиусе от ориентира",
               "Find available rental scooters within a given radius of a landmark", place, radius),
        action("allow_game_purchases", "Разрешить или запретить покупки внутри игр в детском профиле",
               "Allow or block in-game purchases for a child profile", child, spending),
        action("allow_multiplayer", "Разрешить или запретить игру по сети с другими игроками в детском профиле",
               "Allow or block online multiplayer for a child profile", child, online),
    ]
