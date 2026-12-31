"""Schema-independent pointer candidates for one observed word prefix.

Spoken numbers use the position of their first word. Recompute on each
revision: a prefix ending in "three" can later become "three hundred".
"""

_ROOM_FORMS = {
    "en": {
        "kitchen": "kitchen kitchens",
        "bedroom": "bedroom bedrooms",
        "office": "office offices",
        "hall": "hall halls",
    },
    "ru": {
        "kitchen": "кухня кухни кухне кухню кухней кухнею кухонь кухням кухнями кухнях",
        "bedroom": "спальня спальни спальне спальню спальней спальнею спален спальням спальнями спальнях",
        "office": "кабинет кабинета кабинету кабинетом кабинете кабинеты кабинетов кабинетам кабинетами кабинетах",
        "hall": "коридор коридора коридору коридором коридоре коридоры коридоров коридорам коридорами коридорах",
    },
}
_ROOMS = {lang: {word: room for room, forms in names.items() for word in forms.split()}
          for lang, names in _ROOM_FORMS.items()}


def _numbers(small, tens, hundreds):
    return {
        **{word: n for n, word in enumerate(small.split())},
        **{word: 10 * n for n, word in enumerate(tens.split(), 2)},
        **{word: 100 * n for n, word in enumerate(hundreds.split(), 1)},
    }


_NUMBERS = {
    "en": _numbers(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen "
        "fourteen fifteen sixteen seventeen eighteen nineteen",
        "twenty thirty forty fifty sixty seventy eighty ninety", "hundred"),
    "ru": _numbers(
        "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать "
        "тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать",
        "двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто",
        "сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот"),
}
_NUMBERS["ru"].update(одна=1, одно=1, одну=1, одного=1, одной=1, две=2, двух=2,
                      трех=3, четырех=4, пяти=5, шести=6, семи=7, восьми=8, девяти=9, десяти=10)


def _number(words, start, lang):
    """Return a value and exclusive end. Digit tokens always stand alone."""
    word = words[start]
    end = start + 1
    if word.isdecimal():
        return int(word), end

    def at(i):
        return _NUMBERS[lang].get(words[i].replace("ё", "е")) if i < len(words) else None

    value = at(start)
    if value is None:
        return None, end
    if lang == "en" and 1 <= value <= 9 and at(end) == 100:
        value *= 100
        end += 1
    if value >= 100:
        tail = end + int(lang == "en" and end < len(words) and words[end] == "and")
        n = at(tail)
        if n is not None and 1 <= n < 100:
            value += n
            end = tail + 1
    if value % 100 >= 20 and value % 10 == 0:
        n = at(end)
        if n is not None and 1 <= n <= 9:
            value += n
            end += 1
    return value, end


def candidates(words: list[str], lang: str) -> list[tuple[int, str, object]]:
    """Emit every applicable operation in source order, preserving corrections."""
    if lang not in _NUMBERS:
        raise ValueError(f"Unknown language: {lang}")
    result = [(-1, "null", None), (-1, "false", False), (-1, "true", True)]
    tokens = [word.lower() for word in words]
    pos = 0
    while pos < len(tokens):
        value, end = _number(tokens, pos, lang)
        if value is None:
            word = tokens[pos]
            result.append((pos, "copy", word))
            room = _ROOMS[lang].get(word)
            if room is not None:
                result.append((pos, "room", room))
        else:
            result.append((pos, "number", value))
            result.append((pos, "mul60", value * 60))
            if value % 60 == 0:
                result.append((pos, "div60", value // 60))
        pos = end
    return result
