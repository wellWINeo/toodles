"""Public voice actions and localized argument descriptions for experiment 33."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    mineral = ("mineral", "string", "Название минерала", "Name of the mineral")
    subject = ("subject", "string", "Предмет изучения", "Subject to study")
    language = ("language", "string", "Язык преподавания", "Language of instruction")
    line = ("line", "integer", "Номер строки в открытом файле", "Line number in the open file")
    rows = ("rows", "integer", "Число рядов в зале", "Number of rows in the venue")
    seats = ("seats", "integer", "Количество мест в одном ряду", "Number of seats per row")
    flower = ("flower", "string", "Вид цветов в букете", "Type of flower in the bouquet")
    count = ("count", "integer", "Число цветов в букете", "Number of flowers in the bouquet")
    section = ("section", "string", "Название рубрики новостей", "News section name")
    homepage = ("enabled", "boolean", "Показывать ли рубрику на главной", "Whether to show the section on the homepage")
    digest = ("enabled", "boolean", "Включать ли рубрику в рассылку", "Whether to include the section in the newsletter")
    return [
        action("enable_airplane_mode", "Включить режим полёта на телефоне",
               "Turn on airplane mode on the phone"),
        action("disable_airplane_mode", "Отключить режим полёта на телефоне",
               "Turn off airplane mode on the phone"),
        action("merge_cells", "Объединить выделенные ячейки таблицы в одну",
               "Merge the selected spreadsheet cells into one cell"),
        action("unmerge_cells", "Отменить объединение выделенных ячеек таблицы",
               "Unmerge the selected spreadsheet cells"),
        action("mineral_hardness", "Узнать твёрдость минерала по шкале Мооса",
               "Look up a mineral's hardness on the Mohs scale", mineral),
        action("mineral_colors", "Узнать, каких цветов бывает минерал",
               "Look up the colors a mineral occurs in", mineral),
        action("courses_by_subject", "Найти учебные курсы по заданному предмету",
               "Find courses on a particular subject", subject),
        action("courses_by_language", "Найти учебные курсы на заданном языке преподавания",
               "Find courses taught in a particular language", language),
        action("add_breakpoint", "Поставить точку останова на строке кода",
               "Set a breakpoint on a line of code", line),
        action("remove_breakpoint", "Убрать точку останова со строки кода",
               "Remove a breakpoint from a line of code", line),
        action("seating_plan_rows", "Задать количество рядов на схеме зрительного зала",
               "Set the number of rows on the venue seating plan", rows),
        action("seating_plan_seats", "Задать число мест в каждом ряду на схеме зрительного зала",
               "Set the number of seats in each row on the venue seating plan", seats),
        action("order_bouquet_delivery", "Заказать букет цветов с доставкой",
               "Order a bouquet of flowers for delivery", flower, count),
        action("order_bouquet_pickup", "Заказать букет цветов с самовывозом",
               "Order a bouquet of flowers for pickup", flower, count),
        action("news_homepage_section", "Показать или скрыть рубрику на главной странице новостей",
               "Show or hide a section on the news homepage", section, homepage),
        action("news_digest_section", "Добавить рубрику в ежедневную рассылку новостей или убрать её оттуда",
               "Include or exclude a section in the daily news email", section, digest),
    ]
