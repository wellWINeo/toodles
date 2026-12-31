"""Public schemas for the unseen-catalog evaluation. Adjacent actions are rivals."""

def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def label(ru, en):
        return ru if lang == "ru" else en

    def tool(name, ru, en, *fields):
        props = {k:dict(type=t, description=label(r,e)) for k,t,r,e in fields}
        return dict(name=name, description=label(ru,en),
                    parameters=dict(type="object", required=list(props), properties=props))

    tag = ("tag", "string", "Однословная метка", "One-word label")
    degrees = ("degrees", "integer", "Угол поворота в градусах", "Rotation angle in degrees")
    row = ("row", "integer", "Номер строки", "Row number")
    project = ("project", "string", "Название проекта", "Name of the project")
    minutes = ("minutes", "integer", "Время в минутах", "Duration in minutes")
    return [
        tool("eject_disc", "Выдвинуть лоток дисковода", "Eject the optical drive tray"),
        tool("close_tray", "Задвинуть лоток дисковода", "Close the optical drive tray"),
        tool("accept_call", "Ответить на входящий телефонный звонок", "Answer the incoming phone call"),
        tool("reject_call", "Отклонить входящий телефонный звонок", "Decline the incoming phone call"),
        tool("tag_note", "Добавить метку текущей заметке", "Add a tag to the current note", tag),
        tool("untag_note", "Удалить метку с текущей заметки", "Remove a tag from the current note", tag),
        tool("rotate_left", "Повернуть изображение влево", "Rotate the image to the left", degrees),
        tool("rotate_right", "Повернуть изображение вправо", "Rotate the image to the right", degrees),
        tool("insert_row", "Вставить пустую строку в таблицу по номеру", "Insert a blank spreadsheet row at a row number", row),
        tool("delete_row", "Удалить строку таблицы по номеру", "Delete a spreadsheet row by number", row),
        tool("log_work", "Записать время работы над проектом", "Log time spent working on a project", project, minutes),
        tool("log_break", "Записать время перерыва в проекте", "Log time spent on a break for a project", project, minutes),
    ]
