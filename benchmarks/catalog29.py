"""Public voice actions and localized argument descriptions for experiment 29."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    river = ("river", "string", "Название реки", "River name")
    film = ("film", "string", "Название фильма", "Film title")
    brightness = ("percent", "integer", "Яркость подсветки в процентах", "Light intensity as a percentage")
    miles = ("miles", "integer", "Расстояние в милях", "Distance in miles")
    kilometers = ("kilometers", "integer", "Расстояние в километрах", "Distance in kilometers")
    garment = ("garment", "string", "Предмет одежды на выкройке", "Garment in the sewing pattern")
    change = ("centimeters", "integer", "Изменение длины в сантиметрах", "Change in length in centimeters")
    channel = ("channel", "string", "Название телеканала", "TV channel name")
    subtitles = ("enabled", "boolean", "Показывать ли субтитры", "Whether to show subtitles")
    narration = ("enabled", "boolean", "Описывать ли происходящее на экране", "Whether to describe the action on screen")
    return [
        action("open_stage_curtain", "Полностью открыть главный занавес на сцене",
               "Fully open the main stage curtain"),
        action("close_stage_curtain", "Полностью закрыть главный занавес на сцене",
               "Fully close the main stage curtain"),
        action("game_quick_save", "Сделать быстрое сохранение текущей игры",
               "Make a quick save of the current game"),
        action("game_quick_load", "Загрузить последнее быстрое сохранение игры",
               "Load the most recent quick save of the game"),
        action("river_source", "Узнать где берёт начало указанная река",
               "Find where a river starts", river),
        action("river_mouth", "Узнать куда впадает указанная река",
               "Find where a river empties", river),
        action("film_director", "Назвать режиссёра фильма",
               "Identify the director of a film", film),
        action("film_runtime", "Узнать продолжительность фильма",
               "Look up the running time of a film", film),
        action("aquarium_day_light", "Задать яркость освещения аквариума в дневном режиме",
               "Set the brightness of the aquarium lights in day mode", brightness),
        action("aquarium_night_light", "Задать яркость освещения аквариума в ночном режиме",
               "Set the brightness of the aquarium lights in night mode", brightness),
        action("miles_to_kilometers", "Перевести расстояние из миль в километры",
               "Convert a distance from miles to kilometers", miles),
        action("kilometers_to_miles", "Перевести расстояние из километров в мили",
               "Convert a distance from kilometers to miles", kilometers),
        action("shorten_garment", "Укоротить изделие на выкройке на указанную величину",
               "Shorten a garment in the sewing pattern by a given amount", garment, change),
        action("lengthen_garment", "Удлинить изделие на выкройке на указанную величину",
               "Lengthen a garment in the sewing pattern by a given amount", garment, change),
        action("channel_subtitles", "Включить или отключить субтитры для телеканала",
               "Turn subtitles on or off for a TV channel", channel, subtitles),
        action("channel_audio_description", "Включить или отключить тифлокомментарий для телеканала",
               "Turn audio description on or off for a TV channel", channel, narration),
    ]
