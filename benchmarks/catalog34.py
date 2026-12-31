"""Public voice actions and localized argument descriptions for experiment 34."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    pharmacy = ("pharmacy", "string", "Название аптеки", "Pharmacy name")
    student = ("student", "string", "Имя ученика", "Student's first name")
    interval = ("semitones", "integer", "Число полутонов", "Number of semitones")
    thickness = ("millimeters", "integer", "Толщина ломтика в миллиметрах", "Slice thickness in millimeters")
    count = ("slices", "integer", "Количество ломтиков хлеба", "Number of slices of bread")
    dog = ("dog", "string", "Кличка собаки", "Dog's name")
    weight = ("kilograms", "integer", "Вес в килограммах", "Weight in kilograms")
    height = ("centimeters", "integer", "Высота в холке в сантиметрах", "Height at the shoulder in centimeters")
    destination = ("destination", "string", "Город назначения", "Destination city")
    nonstop = ("enabled", "boolean", "Только рейсы без пересадок", "Restrict results to nonstop flights")
    baggage = ("enabled", "boolean", "Только билеты с багажом в цене", "Require checked baggage in the fare")
    return [
        action("light_fireplace", "Разжечь огонь в газовом камине",
               "Light the gas fireplace"),
        action("extinguish_fireplace", "Погасить огонь в газовом камине",
               "Put out the fire in the gas fireplace"),
        action("check_selection_spelling", "Проверить орфографию в выделенном тексте",
               "Check the spelling of the selected text"),
        action("check_selection_punctuation", "Проверить пунктуацию в выделенном тексте",
               "Check the punctuation of the selected text"),
        action("pharmacy_street_address", "Узнать адрес аптеки по названию",
               "Look up a pharmacy's street address by name", pharmacy),
        action("pharmacy_phone_number", "Узнать номер телефона аптеки по названию",
               "Look up a pharmacy's phone number by name", pharmacy),
        action("mark_student_present", "Отметить в журнале присутствие ученика на текущем уроке",
               "Mark a student present for the current class", student),
        action("mark_student_absent", "Отметить в журнале отсутствие ученика на текущем уроке",
               "Mark a student absent for the current class", student),
        action("karaoke_key_up", "Повысить тональность фонограммы в караоке",
               "Raise the key of the karaoke backing track", interval),
        action("karaoke_key_down", "Понизить тональность фонограммы в караоке",
               "Lower the key of the karaoke backing track", interval),
        action("bread_slice_thickness", "Задать толщину ломтика на хлеборезке",
               "Set the slice thickness on the bread slicer", thickness),
        action("bread_slice_count", "Задать количество ломтиков на хлеборезке",
               "Set the number of slices on the bread slicer", count),
        action("log_dog_weight", "Записать вес собаки в её карточку",
               "Record a dog's weight in its profile", dog, weight),
        action("log_dog_height", "Записать рост собаки в холке в её карточку",
               "Record a dog's height at the shoulder in its profile", dog, height),
        action("flight_nonstop_filter", "Включить или снять фильтр прямых рейсов при поиске билетов в город",
               "Turn the nonstop filter on or off for flights to a city", destination, nonstop),
        action("flight_baggage_filter", "Включить или снять фильтр билетов с включённым багажом для рейсов в город",
               "Turn the baggage included filter on or off for flights to a city", destination, baggage),
    ]
