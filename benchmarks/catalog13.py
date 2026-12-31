"""Public application actions and localized argument descriptions for experiment 13."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    folder = ("folder", "string", "Имя папки назначения", "Destination folder name")
    playlist = ("playlist", "string", "Название плейлиста", "Playlist name")
    zoom = ("percent", "integer", "Масштаб в процентах", "Zoom percentage")
    font = ("points", "integer", "Кегль в пунктах", "Font size in points")
    page = ("page", "integer", "Номер страницы", "Page number")
    event = ("event", "string", "Название события", "Event title")
    shift = ("minutes", "integer", "На сколько минут сдвинуть", "Number of minutes to shift by")
    calendar = ("calendar", "string", "Название календаря", "Calendar name")
    visible = ("visible", "boolean", "Показывать ли события", "Whether to display events")
    alerts = ("enabled", "boolean", "Разрешить ли напоминания", "Whether reminders are enabled")
    return [
        action("reopen_closed_tab", "Восстановить последнюю закрытую вкладку браузера",
               "Reopen the most recently closed browser tab"),
        action("close_other_tabs", "Закрыть в браузере все вкладки кроме текущей",
               "Close every browser tab except the active one"),
        action("mark_email_read", "Пометить текущее письмо как прочитанное",
               "Mark the selected email as read"),
        action("mark_email_unread", "Пометить текущее письмо как непрочитанное",
               "Mark the selected email as unread"),
        action("move_file_to_folder", "Переместить выбранный файл в другую папку",
               "Move the selected file to a folder", folder),
        action("copy_file_to_folder", "Скопировать выбранный файл в другую папку",
               "Copy the selected file into a folder", folder),
        action("add_track_to_playlist", "Добавить текущий трек в указанный плейлист",
               "Add the current track to a playlist", playlist),
        action("remove_track_from_playlist", "Убрать текущий трек из указанного плейлиста",
               "Remove the current track from a playlist", playlist),
        action("document_zoom", "Выбрать масштаб просмотра документа в текстовом редакторе",
               "Set the document zoom in the word processor", zoom),
        action("selection_font_size", "Изменить размер шрифта выделенного текста",
               "Set the font size of the selected text", font),
        action("go_to_pdf_page", "Перейти на страницу открытого PDF",
               "Jump to a page in the open PDF", page),
        action("print_pdf_page", "Напечатать одну страницу открытого PDF",
               "Print a single page of the open PDF", page),
        action("move_event_earlier", "Сдвинуть событие в календаре на несколько минут раньше",
               "Move a named calendar event earlier by a number of minutes", event, shift),
        action("move_event_later", "Сдвинуть событие в календаре на несколько минут позже",
               "Move a named calendar event later by a number of minutes", event, shift),
        action("calendar_visibility", "Показать или скрыть события одного календаря в общем расписании",
               "Show or hide a calendar's events in the combined schedule", calendar, visible),
        action("calendar_reminders", "Включить или отключить напоминания о событиях одного календаря",
               "Enable or disable event reminders for one calendar", calendar, alerts),
    ]
