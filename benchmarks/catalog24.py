"""Public voice actions and localized argument descriptions for experiment 24."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    person = ("person", "string", "Имя сотрудника", "Team member name")
    city = ("city", "string", "Название города", "Name of the city")
    ticket = ("ticket_id", "integer", "Номер обращения в поддержку", "Support request number")
    heat = ("degrees", "integer", "Температура в градусах Цельсия", "Temperature in degrees Celsius")
    delay = ("minutes", "integer", "Через сколько минут прекратить обогрев", "Minutes until heating stops")
    project = ("project", "string", "Название проекта", "Project name")
    hours = ("hours", "integer", "Количество рабочих часов", "Number of work hours")
    site = ("site", "string", "Название сайта в браузере", "Website name in the browser")
    pop = ("allowed", "boolean", "Разрешить ли открывать всплывающие окна", "Whether to allow popups")
    cookie = ("allowed", "boolean", "Разрешить ли файлы cookie сторонних сайтов", "Whether to allow third party cookies")
    return [
        action("selection_uppercase", "Перевести выделенный текст в верхний регистр",
               "Convert the selected text to uppercase"),
        action("selection_lowercase", "Перевести выделенный текст в нижний регистр",
               "Convert the selected text to lowercase"),
        action("capture_full_screen", "Сделать снимок всего экрана компьютера",
               "Take a screenshot of the entire computer screen"),
        action("capture_active_window", "Сделать снимок только активного окна приложения",
               "Take a screenshot of just the active application window"),
        action("assign_task_owner", "Назначить сотрудника исполнителем открытой задачи",
               "Assign a team member to carry out the current task", person),
        action("assign_task_reviewer", "Назначить сотрудника проверяющим открытой задачи",
               "Assign a team member to review the current task", person),
        action("city_clock", "Узнать который сейчас час в городе по местному времени",
               "Tell the current local time in a city", city),
        action("city_timezone", "Узнать часовой пояс указанного города",
               "Identify the time zone of a city", city),
        action("support_request_details", "Показать подробности обращения в службу поддержки по номеру",
               "Show the details of a support ticket by number", ticket),
        action("resolve_support_request", "Закрыть обращение в службу поддержки с указанным номером как решённое",
               "Close the numbered support ticket as resolved", ticket),
        action("blanket_heat", "Установить температуру нагрева электрического одеяла",
               "Set the heating temperature of the electric blanket", heat),
        action("blanket_shutoff", "Настроить таймер автоматического отключения электрического одеяла",
               "Set the automatic shutoff timer on the electric blanket", delay),
        action("project_estimate", "Задать общую оценку трудозатрат на проект в часах",
               "Set the total estimated hours of work for a project", project, hours),
        action("project_timesheet", "Внести в табель фактически отработанные часы по проекту",
               "Log hours actually worked on a project in the timesheet", project, hours),
        action("site_popups", "Разрешить или заблокировать всплывающие окна для указанного сайта",
               "Allow or block popup windows on a website", site, pop),
        action("site_external_cookies", "Разрешить или заблокировать сторонние файлы cookie на указанном сайте",
               "Allow or block third party cookies on a website", site, cookie),
    ]
