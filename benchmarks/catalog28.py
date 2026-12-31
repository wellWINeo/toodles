"""Public voice actions and localized argument descriptions for experiment 28."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    element = ("element", "string", "Название химического элемента", "Chemical element name")
    ingredient = ("ingredient", "string", "Название ингредиента", "Name of the ingredient")
    bib = ("bib", "integer", "Стартовый номер бегуна", "Runner's bib number")
    minutes = ("minutes", "integer", "Сколько минут длится один полив", "Minutes per watering cycle")
    days = ("days", "integer", "Период полива в днях", "Interval between watering cycles in days")
    course = ("course", "string", "Название курса в учебном центре", "Course name")
    count = ("students", "integer", "Число учеников в группе", "Number of students per group")
    language = ("language", "string", "Язык раскладки клавиатуры", "Keyboard language")
    correct = ("enabled", "boolean", "Исправлять ли опечатки", "Whether to correct typos")
    caps = ("enabled", "boolean", "Начинать ли предложения с заглавной буквы", "Whether to capitalize sentences")
    return [
        action("raise_virtual_hand", "Поднять мою виртуальную руку на видеоконференции",
               "Raise my virtual hand in the video meeting"),
        action("lower_virtual_hand", "Опустить мою виртуальную руку на видеоконференции",
               "Lower my virtual hand in the video meeting"),
        action("scan_fronts", "Отсканировать только лицевую сторону каждого листа в податчике сканера",
               "Scan just the front of each sheet in the scanner feeder"),
        action("scan_both_sides", "Отсканировать обе стороны каждого листа в податчике сканера",
               "Scan both sides of each sheet in the scanner feeder"),
        action("element_symbol", "Назвать символ химического элемента в таблице Менделеева",
               "Look up the symbol of a chemical element in the periodic table", element),
        action("element_number", "Назвать порядковый номер химического элемента в таблице Менделеева",
               "Look up the atomic number of a chemical element in the periodic table", element),
        action("menu_with_ingredient", "Показать в меню ресторана только блюда с указанным ингредиентом",
               "Show only restaurant menu items that contain a given ingredient", ingredient),
        action("menu_without_ingredient", "Показать в меню ресторана только блюда без указанного ингредиента",
               "Show only restaurant menu items that do not contain a given ingredient", ingredient),
        action("race_finish_time", "Узнать итоговое время участника забега по стартовому номеру",
               "Find a runner's finish time by bib number", bib),
        action("race_finish_place", "Узнать итоговое место участника забега по стартовому номеру",
               "Find a runner's finishing position by bib number", bib),
        action("lawn_watering_duration", "Задать длительность одного полива газона",
               "Set the duration of each lawn watering cycle", minutes),
        action("lawn_watering_frequency", "Настроить как часто поливать газон",
               "Set how often the lawn gets watered", days),
        action("course_minimum", "Задать минимальный размер группы для учебного курса",
               "Set the minimum class size for a course", course, count),
        action("course_maximum", "Задать максимальный размер группы для учебного курса",
               "Set the maximum class size for a course", course, count),
        action("keyboard_autocorrect", "Включить или отключить автоматическое исправление опечаток при наборе на указанном языке",
               "Enable or disable keyboard autocorrect for a language", language, correct),
        action("keyboard_auto_capitals", "Включить или отключить автоматическую заглавную букву в начале предложения для языка клавиатуры",
               "Enable or disable automatic capitalization at the start of sentences for a keyboard language", language, caps),
    ]
