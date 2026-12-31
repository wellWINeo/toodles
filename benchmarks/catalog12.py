"""Public RU and EN device menus for the second 16-action transfer check."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    headphones = ("headphones", "string", "Имя наушников", "Headphone device name")
    preset = ("preset", "string", "Название пресета", "Preset name")
    heat = ("degrees", "integer", "Температура воды в градусах Цельсия", "Water temperature in Celsius")
    rpm = ("rpm", "integer", "Обороты в минуту", "Revolutions per minute")
    level = ("level", "integer", "Уровень от нуля до ста", "Level from zero to one hundred")
    blinds = ("blinds", "string", "Название жалюзи", "Blind name")
    opening = ("percent", "integer", "Процент открытия", "Percentage open")
    tilt = ("degrees", "integer", "Угол наклона в градусах", "Tilt angle in degrees")
    camera = ("camera", "string", "Имя камеры", "Camera name")
    enabled = ("enabled", "boolean", "Включить ли функцию", "Whether the feature is enabled")
    return [
        action("find_tv_remote", "Подать звуковой сигнал на пульте телевизора для поиска",
               "Make the TV remote beep so it can be found"),
        action("silence_tv_remote", "Остановить сигнал поиска на пульте телевизора",
               "Stop the locator sound on the TV remote"),
        action("serve_ice_cubes", "Выдать порцию кубиков льда из холодильника",
               "Dispense a serving of ice cubes from the fridge"),
        action("serve_crushed_ice", "Выдать порцию дроблёного льда из холодильника",
               "Dispense a serving of crushed ice from the fridge"),
        action("connect_headphones", "Подключить выбранные беспроводные наушники к телефону",
               "Connect a named pair of wireless headphones to the phone", headphones),
        action("disconnect_headphones", "Отключить выбранные беспроводные наушники от телефона",
               "Disconnect a named pair of wireless headphones from the phone", headphones),
        action("save_piano_preset", "Сохранить текущие настройки звучания цифрового пианино под именем",
               "Save the current digital piano sound settings as a named preset", preset),
        action("load_piano_preset", "Применить сохранённые настройки звука цифрового пианино",
               "Load a saved sound preset on the digital piano", preset),
        action("washer_temperature", "Задать температуру воды для стирки",
               "Set the wash temperature on the washing machine", heat),
        action("washer_spin_speed", "Задать скорость отжима стиральной машины",
               "Set the spin speed on the washing machine", rpm),
        action("monitor_contrast", "Настроить контрастность изображения на мониторе",
               "Set the monitor's picture contrast", level),
        action("monitor_sharpness", "Настроить резкость изображения на мониторе",
               "Set the monitor's picture sharpness", level),
        action("blinds_opening", "Выставить степень открытия выбранных жалюзи",
               "Set how far a named window blind is open", blinds, opening),
        action("blinds_tilt", "Задать угол поворота планок выбранных жалюзи",
               "Set the slat tilt angle on a named window blind", blinds, tilt),
        action("camera_night_vision", "Включить или отключить ночное видение выбранной камеры",
               "Enable or disable night vision on a named camera", camera, enabled),
        action("camera_date_stamp", "Включить или отключить отображение даты на изображении с выбранной камеры",
               "Enable or disable the date stamp in a named camera's picture", camera, enabled),
    ]
