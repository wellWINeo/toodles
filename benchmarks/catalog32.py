"""Public voice actions and localized argument descriptions for experiment 32."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    language = ("language", "string", "Название языка", "Language name")
    district = ("district", "string", "Название района", "District name")
    station = ("station", "string", "Название станции метро", "Metro station name")
    question = ("question", "integer", "Номер вопроса в тесте", "Question number on the test")
    groups = ("groups", "integer", "Количество групп", "Number of groups")
    size = ("size", "integer", "Число учеников в каждой группе", "Students per group")
    piece = ("piece", "string", "Название фишки", "Name of the playing piece")
    spaces = ("spaces", "integer", "На сколько клеток передвинуть фишку", "Number of spaces to move")
    room = ("room", "string", "Название помещения", "Room name")
    motion = ("enabled", "boolean", "Включать ли свет при движении", "Whether motion should trigger the lights")
    dusk = ("enabled", "boolean", "Включать ли свет в сумерках", "Whether the lights should come on at dusk")
    return [
        action("drop_anchor", "Опустить якорь судна на дно",
               "Lower the boat's anchor to the bottom"),
        action("weigh_anchor", "Поднять якорь судна на борт",
               "Raise the boat's anchor back on board"),
        action("crossword_reveal_letter", "Открыть букву в выбранной клетке кроссворда",
               "Reveal the letter in the selected crossword square"),
        action("crossword_reveal_word", "Открыть целиком выбранное слово в кроссворде",
               "Reveal the entire selected word in a crossword"),
        action("language_family", "Узнать, к какой языковой семье относится язык",
               "Look up the family a language belongs to", language),
        action("language_script", "Узнать, какую письменность использует язык",
               "Look up the writing system used for a language", language),
        action("rentals_by_district", "Найти квартиры в аренду в указанном районе",
               "Find apartments for rent in a particular district", district),
        action("rentals_by_station", "Найти квартиры в аренду рядом со станцией метро",
               "Find apartments for rent near a metro station", station),
        action("flag_test_question", "Отметить вопрос теста для повторного просмотра",
               "Flag a test question for review", question),
        action("clear_test_answer", "Стереть свой ответ на вопрос теста",
               "Clear my answer to a test question", question),
        action("split_class_group_count", "Разделить класс на заданное количество групп",
               "Split the class into a specified number of groups", groups),
        action("split_class_group_size", "Распределить класс по группам заданного размера",
               "Split the class into groups with a specified number of students in each", size),
        action("advance_piece", "Передвинуть фишку вперёд на несколько клеток в настольной игре",
               "Move a playing piece forward a number of spaces on the board", piece, spaces),
        action("retreat_piece", "Передвинуть фишку назад на несколько клеток в настольной игре",
               "Move a playing piece back a number of spaces on the board", piece, spaces),
        action("room_motion_lighting", "Настроить, будет ли свет в комнате включаться по датчику движения",
               "Enable or disable automatic lighting in a room when motion is detected", room, motion),
        action("room_dusk_lighting", "Настроить, будет ли свет в комнате включаться с наступлением сумерек",
               "Enable or disable automatic lighting in a room at dusk", room, dusk),
    ]
