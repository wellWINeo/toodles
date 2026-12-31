"""Public voice actions and localized argument descriptions for experiment 18."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    language = ("language", "string", "Язык перевода", "Target language")
    currency = ("currency", "string", "Название иностранной валюты", "Foreign currency name")
    number = ("number", "integer", "Исходное целое число", "Integer to use in the calculation")
    speed = ("level", "integer", "Ступень скорости вентилятора", "Fan speed setting")
    angle = ("degrees", "integer", "Угол поворота в градусах", "Oscillation range in degrees")
    restaurant = ("restaurant", "string", "Название ресторана", "Restaurant name")
    guests = ("guests", "integer", "Число гостей", "Number of people in the party")
    album = ("album", "string", "Название фотоальбома", "Photo album name")
    backup = ("enabled", "boolean", "Копировать ли новые фото в облако", "Whether to back up new photos")
    link = ("enabled", "boolean", "Открывать ли доступ по ссылке", "Whether anyone with the link can view")
    return [
        action("like_current_post", "Поставить отметку «Нравится» текущей публикации в социальной сети",
               "Leave a like on the current social media post"),
        action("bookmark_current_post", "Сохранить текущую публикацию в личных закладках социальной сети",
               "Save the current social media post to private bookmarks"),
        action("empty_recycle_bin", "Безвозвратно удалить всё содержимое корзины компьютера",
               "Permanently delete everything in the computer's recycle bin"),
        action("restore_recycle_bin", "Вернуть всё из корзины компьютера в исходные папки",
               "Restore all items in the recycle bin to their original locations"),
        action("translate_selection", "Перевести выделенный текст на указанный язык",
               "Translate the selected text into a target language", language),
        action("translate_live_speech", "Запустить синхронный перевод речи с микрофона на указанный язык",
               "Start live translation of microphone speech into a target language", language),
        action("bank_buy_rate", "Узнать текущий курс, по которому банк покупает валюту у клиента",
               "Look up the current rate at which the bank buys foreign currency from a customer", currency),
        action("bank_sell_rate", "Узнать текущий курс, по которому банк продаёт валюту клиенту",
               "Look up the current rate at which the bank sells foreign currency to a customer", currency),
        action("square_number", "Возвести целое число в квадрат",
               "Calculate the square of an integer", number),
        action("square_root", "Извлечь квадратный корень из целого числа",
               "Calculate the square root of an integer", number),
        action("set_fan_speed", "Установить скорость обдува напольного вентилятора",
               "Set the airflow speed of the standing fan", speed),
        action("set_fan_swing", "Настроить размах поворота напольного вентилятора из стороны в сторону",
               "Set the horizontal oscillation angle of the standing fan", angle),
        action("reserve_table_now", "Забронировать свободный столик в ресторане на ближайшее время",
               "Reserve an available restaurant table for immediate seating", restaurant, guests),
        action("join_table_waitlist", "Записаться в очередь на освободившийся столик в ресторане",
               "Join a restaurant's waiting list for a table", restaurant, guests),
        action("album_cloud_backup", "Включить или отключить автоматическое резервное копирование фотоальбома в облако",
               "Turn automatic cloud backup on or off for a photo album", album, backup),
        action("album_link_sharing", "Разрешить или закрыть просмотр фотоальбома по общей ссылке",
               "Allow or disable viewing a photo album through a shared link", album, link),
    ]
