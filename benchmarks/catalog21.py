"""Public voice actions and localized argument descriptions for experiment 21."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    animal = ("animal", "string", "Вид животного", "Kind of animal")
    club = ("club", "string", "Название футбольного клуба", "Name of the soccer club")
    humidity = ("percent", "integer", "Желаемая влажность воздуха в процентах", "Desired air humidity as a percentage")
    mist = ("percent", "integer", "Доля максимальной мощности распылителя в процентах", "Mist output as a percentage of maximum power")
    interval = ("seconds", "integer", "На сколько секунд переместиться", "Number of seconds to jump")
    file = ("document", "string", "Название файла с документом", "Document file name")
    copies = ("copies", "integer", "Сколько копий напечатать", "Number of copies to print")
    group = ("group", "string", "Название группового чата", "Group chat name")
    post = ("allowed", "boolean", "Могут ли обычные участники писать сообщения", "Whether regular members can post messages")
    invite = ("allowed", "boolean", "Могут ли обычные участники добавлять новых людей", "Whether regular members can add new people")
    return [
        action("pause_voice_memo", "Временно приостановить текущую запись на диктофоне с возможностью продолжить",
               "Pause the current voice recording so it can be resumed later"),
        action("finish_voice_memo", "Завершить текущую запись диктофона и сохранить аудиофайл",
               "Finish the current voice recording and save the audio file"),
        action("read_compass_heading", "Назвать текущее направление по компасу в градусах",
               "Read out the current compass heading in degrees"),
        action("calibrate_compass", "Запустить калибровку встроенного компаса",
               "Start calibration of the built-in compass"),
        action("play_animal_call", "Воспроизвести звуки, которые издаёт указанное животное",
               "Play a sample of the sound an animal makes", animal),
        action("describe_animal_habitat", "Рассказать о естественной среде обитания указанного животного",
               "Describe an animal's natural habitat", animal),
        action("club_league_position", "Узнать текущее место футбольного клуба в таблице чемпионата",
               "Look up a soccer club's current position in the league standings", club),
        action("club_next_match", "Узнать дату и время ближайшего матча футбольного клуба",
               "Find the date and time of a soccer club's next match", club),
        action("humidifier_target", "Задать целевой уровень влажности воздуха для увлажнителя",
               "Set the air humidity target for the humidifier", humidity),
        action("humidifier_output", "Отрегулировать интенсивность подачи тумана из увлажнителя",
               "Adjust how much mist the humidifier releases", mist),
        action("seek_video_forward", "Перемотать текущее видео вперёд на указанное время",
               "Skip ahead in the current video by a specified interval", interval),
        action("seek_video_backward", "Перемотать текущее видео назад на указанное время",
               "Rewind the current video by a specified interval", interval),
        action("print_color_copies", "Распечатать заданное число экземпляров документа в цвете",
               "Print the requested number of copies of a document in color", file, copies),
        action("print_monochrome_copies", "Распечатать заданное число чёрно-белых экземпляров документа",
               "Print the requested number of black and white copies of a document", file, copies),
        action("member_posting", "Разрешить или запретить обычным участникам группы отправлять сообщения в чат",
               "Allow or prevent regular members from sending messages in a group chat", group, post),
        action("member_invites", "Разрешить или запретить обычным участникам чата приглашать новых людей в группу",
               "Allow or prevent regular members from inviting people to a group chat", group, invite),
    ]
