"""Public voice actions and localized argument descriptions for experiment 30."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    planet = ("planet", "string", "Название планеты", "Planet name")
    tree = ("tree", "string", "Вид дерева", "Kind of tree")
    diameter = ("pixels", "integer", "Диаметр кисти в пикселях", "Brush diameter in pixels")
    opacity = ("percent", "integer", "Непрозрачность кисти в процентах", "Brush opacity as a percentage")
    lines = ("lines", "integer", "Число строк журнала", "Number of log lines")
    track = ("track", "string", "Название дорожки в микшере", "Track name in the mixer")
    pan = ("percent", "integer", "Отклонение от центра в процентах", "Percentage away from the center")
    chart = ("chart", "string", "Название круговой диаграммы", "Pie chart name")
    names = ("enabled", "boolean", "Показывать ли названия категорий", "Whether to display category names")
    shares = ("enabled", "boolean", "Показывать ли доли в процентах", "Whether to display percentage shares")
    return [
        action("inflate_air_mattress", "Полностью накачать надувной матрас встроенным насосом",
               "Fully inflate the air mattress using its built-in pump"),
        action("deflate_air_mattress", "Полностью выпустить воздух из матраса встроенным насосом",
               "Fully deflate the air mattress using its built-in pump"),
        action("open_poll", "Открыть голосование в текущем опросе",
               "Open the current poll for voting"),
        action("close_poll", "Завершить голосование в текущем опросе",
               "Close the current poll to further votes"),
        action("planet_moon_count", "Узнать число естественных спутников планеты",
               "Find the number of natural satellites of a planet", planet),
        action("planet_orbital_period", "Узнать сколько времени занимает оборот планеты вокруг Солнца",
               "Find how long a planet takes to orbit the Sun", planet),
        action("tree_leaf_photo", "Показать фотографию листьев указанного дерева",
               "Show a photo of the leaves of a given tree", tree),
        action("tree_bark_photo", "Показать фотографию коры указанного дерева",
               "Show a photo of the bark of a given tree", tree),
        action("paintbrush_diameter", "Изменить диаметр текущей кисти для рисования",
               "Set the diameter of the current paintbrush", diameter),
        action("paintbrush_opacity", "Задать непрозрачность текущей кисти для рисования",
               "Set the opacity of the current paintbrush", opacity),
        action("log_first_lines", "Показать первые несколько строк текущего журнала событий",
               "Display the first few lines of the current event log", lines),
        action("log_last_lines", "Показать последние несколько строк текущего журнала событий",
               "Display the last few lines of the current event log", lines),
        action("pan_track_left", "Выставить панораму дорожки влево от центра на указанный процент",
               "Pan a mixer track to a given percentage left of center", track, pan),
        action("pan_track_right", "Выставить панораму дорожки вправо от центра на указанный процент",
               "Pan a mixer track to a given percentage right of center", track, pan),
        action("chart_category_labels", "Показать или скрыть названия категорий на круговой диаграмме",
               "Show or hide category names on a pie chart", chart, names),
        action("chart_percentage_labels", "Показать или скрыть проценты на круговой диаграмме",
               "Show or hide percentages on a pie chart", chart, shares),
    ]
