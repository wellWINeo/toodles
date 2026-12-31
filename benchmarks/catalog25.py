"""Public voice actions and localized argument descriptions for experiment 25."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    item = ("product", "string", "Название товара", "Product name")
    term = ("word", "string", "Слово для перевода", "Word to translate")
    slide = ("slide", "integer", "Порядковый номер слайда", "Slide number")
    bass = ("percent", "integer", "Уровень низких частот в процентах", "Bass level as a percentage")
    treble = ("percent", "integer", "Уровень высоких частот в процентах", "Treble level as a percentage")
    folder = ("folder", "string", "Название папки с файлами", "File folder name")
    age = ("days", "integer", "Возраст файла в днях", "Age of the file in days")
    list_name = ("playlist", "string", "Название плейлиста", "Playlist name")
    shuffle = ("enabled", "boolean", "Воспроизводить ли треки в случайном порядке", "Whether to play tracks in random order")
    loop = ("enabled", "boolean", "Повторять ли весь список после последнего трека", "Whether to play the whole list again when it ends")
    return [
        action("map_center_here", "Переместить центр карты в моё текущее местоположение",
               "Center the map on my current location"),
        action("map_north_up", "Повернуть карту так, чтобы север оказался вверху",
               "Rotate the map so that north points up"),
        action("save_mail_draft", "Сохранить текущее письмо в черновиках почты без отправки",
               "Save the current email as a draft without sending it"),
        action("send_composed_mail", "Немедленно отправить составленное письмо указанным в нём адресатам",
               "Send the composed email to its listed recipients right now"),
        action("store_item_price", "Узнать текущую цену товара в выбранном магазине",
               "Check the current price of an item at the selected store", item),
        action("store_item_availability", "Проверить есть ли товар в наличии в выбранном магазине",
               "Check if an item is in stock at the selected store", item),
        action("translate_to_french", "Перевести указанное слово на французский язык",
               "Translate a given word into French", term),
        action("translate_to_german", "Перевести указанное слово на немецкий язык",
               "Translate a given word into German", term),
        action("edit_slide_number", "Открыть слайд с указанным номером для редактирования",
               "Open a numbered slide in the presentation editor", slide),
        action("present_from_slide", "Запустить полноэкранный показ презентации с указанного слайда",
               "Start the full screen slide show from a given slide", slide),
        action("equalizer_bass", "Настроить уровень низких частот эквалайзера",
               "Set the bass level in the audio equalizer", bass),
        action("equalizer_treble", "Настроить уровень высоких частот эквалайзера",
               "Set the treble level in the audio equalizer", treble),
        action("folder_retention_delete", "Настроить автоматическое удаление файлов из папки по достижении указанного возраста",
               "Configure a folder to automatically delete files once they reach a certain age", folder, age),
        action("folder_retention_archive", "Настроить автоматический перенос файлов из папки в архив по достижении указанного возраста",
               "Configure a folder to automatically move files to the archive once they reach a certain age", folder, age),
        action("playlist_shuffle_mode", "Включить или отключить случайный порядок песен в плейлисте",
               "Turn shuffle playback on or off for a playlist", list_name, shuffle),
        action("playlist_repeat_mode", "Включить или отключить циклический повтор всего плейлиста",
               "Turn repeat playback of the entire playlist on or off", list_name, loop),
    ]
