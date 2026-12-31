"""Public voice actions and localized argument descriptions for experiment 27."""


def catalog(lang):
    if lang not in ("ru", "en"):
        raise ValueError(lang)

    def action(name, ru, en, *fields):
        props = {key: dict(type=kind, description=r if lang == "ru" else e)
                 for key, kind, r, e in fields}
        return dict(name=name, description=ru if lang == "ru" else en,
                    parameters=dict(type="object", required=list(props), properties=props))

    person = ("contact", "string", "Имя контакта в телефоне", "Name of the contact on the phone")
    album = ("album", "string", "Название музыкального альбома", "Music album title")
    tax = ("percent", "integer", "Ставка налога в процентах", "Tax rate as a percentage")
    discount = ("percent", "integer", "Величина скидки в процентах", "Discount as a percentage")
    coffee = ("milliliters", "integer", "Объём кофе в миллилитрах", "Amount of coffee in milliliters")
    milk = ("milliliters", "integer", "Объём молока в миллилитрах", "Amount of milk in milliliters")
    goods = ("item", "string", "Название товара на складе", "Warehouse item name")
    amount = ("quantity", "integer", "Количество единиц товара", "Number of units")
    repo = ("repository", "string", "Название репозитория", "Repository name")
    issue = ("enabled", "boolean", "Присылать ли оповещения о новых задачах", "Whether to notify about new issues")
    request = ("enabled", "boolean", "Присылать ли оповещения о новых запросах на слияние", "Whether to notify about new pull requests")
    return [
        action("browser_history_back", "Вернуться на предыдущую страницу в истории текущей вкладки браузера",
               "Go back one page in the current browser tab's history"),
        action("browser_history_forward", "Перейти на следующую страницу в истории текущей вкладки браузера",
               "Go forward one page in the current browser tab's history"),
        action("place_reader_bookmark", "Поставить закладку на текущей странице электронной книги",
               "Add a bookmark on the current page of the ebook"),
        action("remove_reader_bookmark", "Убрать закладку с текущей страницы электронной книги",
               "Remove the bookmark from the current ebook page"),
        action("last_call_from_contact", "Узнать когда контакт в последний раз звонил мне по телефону",
               "Find the time of the last incoming phone call from a contact", person),
        action("last_call_to_contact", "Узнать когда я в последний раз звонил контакту по телефону",
               "Find the time of my last outgoing phone call to a contact", person),
        action("favorite_music_album", "Добавить музыкальный альбом в избранное",
               "Add a music album to favorites", album),
        action("offline_music_album", "Скачать музыкальный альбом для прослушивания без интернета",
               "Download a music album for offline listening", album),
        action("price_with_tax", "Прибавить налог по указанной ставке к цене на экране",
               "Add tax at the given rate to the price on screen", tax),
        action("price_with_discount", "Вычесть указанную скидку из цены на экране",
               "Apply a percentage discount to the price on screen", discount),
        action("drink_coffee_volume", "Задать объём кофе в выбранном рецепте кофемашины",
               "Set the volume of coffee in the selected coffee machine recipe", coffee),
        action("drink_milk_volume", "Задать объём молока в выбранном рецепте кофемашины",
               "Set the volume of milk in the selected coffee machine recipe", milk),
        action("record_stock_receipt", "Зарегистрировать поступление партии товара на склад",
               "Record an incoming shipment of an item at the warehouse", goods, amount),
        action("record_stock_dispatch", "Зарегистрировать отгрузку партии товара со склада",
               "Record an outgoing shipment of an item from the warehouse", goods, amount),
        action("repository_issue_alerts", "Включить или отключить уведомления о создании задач в репозитории",
               "Enable or disable alerts when new issues are opened in a repository", repo, issue),
        action("repository_merge_alerts", "Включить или отключить уведомления о новых запросах на слияние в репозитории",
               "Enable or disable alerts for new pull requests in a repository", repo, request),
    ]
