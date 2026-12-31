"""Larger paired-language grammar using the stage-one schema.

Train/dev/test share phrase families but never normalized utterances. Transfer
reserves entire command heads (verb + object) and question stems. Their words
can occur separately in training. Prefix labels still use only observed slots.
"""
import random

from .data import Case, LANGUAGES, LENGTH, NONE, ROOM_WORDS, VALUES, WORDS, words

# Quotas per block of 256, ordered by timer, volume and light.
QUOTAS = {"plain": (45, 34, 34), "correct": (32, 23, 24), "cancel": (12, 12, 12),
          "other": (10, 9, 9)}
PROTECTED = {(5, 1, 10), (300, 2, 10), (5, 1, 2)}

# Each entry has the ordinary and held-out alternatives, in that order.
HEADS = {
    "ru": (
        ("поставь таймер|запусти таймер|таймер|установи таймер|включи таймер|поставь мне таймер|запусти новый таймер",
         "установи мне таймер|включи новый таймер"),
        ("поставь громкость|громкость|измени громкость|установи громкость|выставь громкость|поставь уровень громкости|установи уровень громкости|настрой громкость",
         "выставь уровень громкости|измени уровень громкости"),
        ("включи свет|зажги свет|включи лампу|включи освещение|зажги лампу|включи верхний свет",
         "зажги верхний свет"),
        ("выключи свет|погаси свет|выключи лампу|выключи освещение|погаси лампу|выключи верхний свет",
         "погаси верхний свет"),
    ),
    "en": (
        ("set a timer|start a timer|set the timer|timer|start the timer|set a new timer|set me a timer",
         "start a new timer|set me a new timer"),
        ("set volume|change the volume|set the volume|volume|adjust the volume|set the volume level|set my volume|change my volume",
         "adjust my volume|change the volume level"),
        ("turn on the light|switch on the lights|turn on the lights|switch on the light|turn on the lamp|turn the light on",
         "switch on the lamp"),
        ("turn off the light|switch off the lights|turn off the lights|switch off the light|turn off the lamp|turn the light off",
         "switch off the lamp"),
    ),
}


def dataset(lang):
    if lang not in LANGUAGES:
        raise ValueError(lang)
    ru = lang == "ru"
    rng = random.Random(2731 if ru else 2641)
    nums, rooms = WORDS[lang], ROOM_WORDS[lang]

    def pick(russian, english):
        return rng.choice((russian if ru else english).split("|"))

    def candidate(family, kind, transfer):
        intro = pick("||пожалуйста|сейчас|срочно|сразу|давай|ладно|хорошо|тогда|слушай|теперь|а теперь|прямо сейчас",
                     "||please|could you|can you|would you|okay|now|hey|all right|then|please just|could you please|just")
        power = rng.choice((1, 2)) if family == 3 else 0
        head = rng.choice(HEADS[lang][family - 1 + (power == 2)][transfer].split("|"))
        if head in ("timer", "volume", "таймер", "громкость") and ("you" in intro or intro == "давай"):
            intro = "пожалуйста" if ru else "please"
        a = (intro + " " + head).strip()
        fix = pick("нет|лучше|ой нет|хотя нет|точнее|погоди|нет лучше|я имел в виду",
                   "no|actually|sorry|wait|no actually|on second thought|i mean|sorry i meant")
        initial = (family, 0, 0, 0, power)

        if family == 3:
            i, j = rng.sample(range(1, len(rooms)), 2)
            b = rooms[i]
            c = fix + " " + rooms[j]
            draft, final = (3, 0, 0, i, power), (3, 0, 0, j, power)
            negative = pick("включить свет|выключить свет|зажечь лампу|погасить свет",
                            "turn on the light|switch off the lights|turn off the lamp")
            partial = initial
        else:
            timer = family == 1
            if timer:
                i, j = rng.sample(range(1, len(nums)), 2)
                unit = rng.choice((1, 2))
                if kind == "correct" and (VALUES[i], unit, VALUES[j]) in PROTECTED:
                    return None
                if ru:
                    suffix = ("минуты" if i <= 2 else "минут") if unit == 1 else ("секунды" if i <= 2 else "секунд")
                else:
                    suffix = "minutes" if unit == 1 else "seconds"
                negative = pick("поставить таймер|запустить таймер", "set a timer|start the timer")
            else:
                i, j = rng.sample(range(3, len(nums) - 1), 2)
                unit = 0
                suffix = "процентов" if ru else "percent"
                negative = pick("установить громкость|выставить громкость", "set the volume|adjust the volume")
            prep = "на " if ru else ("for " if timer else "to ")
            b = prep + nums[i] + " " + suffix
            c = fix + (" на " if ru else " make it ") + nums[j]
            draft, final = (family, i, unit, 0, 0), (family, j, unit, 0, 0)
            partial = (family, i, 0, 0, 0)

        if kind == "other":
            if transfer:
                lead = pick("объясни мне как|расскажи можно ли", "explain how i can|tell me if i can")
            else:
                lead = pick("как|можно ли|расскажи как|объясни как|я хочу узнать как|подскажи как|я знаю как|не нужно|не надо|я забыл как",
                            "how can i|can i|tell me how to|explain how to|i know how to|do not|i forgot how to|could i|should i|i wonder if i can")
            if rng.random() < 0.22:
                if transfer:
                    lead = pick("скажи мне какая|расскажи какая", "tell me what the|do you know what the")
                else:
                    lead = pick("какая|интересно какая|скажи какая|ты знаешь какая",
                                "what is the|can you tell me what the|i wonder what the")
                topic = pick("погода|температура|влажность", "weather|temperature|humidity")
                when = pick("сегодня|завтра|сейчас|дома|на улице|в городе|в москве",
                            "today|tomorrow|right now|outside|at home|in town|in london")
                if not ru:
                    if lead == "what is the":
                        topic += " going to be" if when == "tomorrow" else ""
                    else:
                        topic += " will be" if when == "tomorrow" else " is"
                return Case((lead, topic, when), (NONE,) * 3, kind)
            if ru and lead in ("не нужно", "не надо"):
                negative = {1: "ставить таймер", 2: "устанавливать громкость", 3: "включать свет"}[family]
            if rng.random() < 0.5:
                lead = pick("а |слушай |ну ", "hey |okay |so ") + lead
            return Case((lead, negative, b), (NONE,) * 3, kind)
        if kind == "cancel":
            fix = pick("нет|ой нет|хотя нет|лучше|погоди", "no|actually|sorry|wait|on second thought")
            c = fix + " " + pick("отмени|отмена|не надо|ничего не делай|забудь|оставь как было",
                                 "cancel that|cancel|never mind|forget it|leave it alone|ignore that")
            final = NONE
        elif kind == "plain":
            b, c = b.rsplit(" ", 1)
            draft, final = partial, draft
            if rng.random() < 0.6:
                tail = pick("пожалуйста|если можно|если получится|как можно скорее",
                            "please|if possible|if you can|as soon as possible")
                if not set(words(tail)).intersection(words(intro)):
                    c += " " + tail
        return Case((a, b, c), (initial, draft, final), kind)

    splits = {key: [] for key in ("train", "dev", "test", "transfer")}
    seen = set()
    for transfer, plan in ((False, (("train", 24), ("dev", 1), ("test", 2))),
                           (True, (("transfer", 1),))):
        for kind, counts in QUOTAS.items():
            for family, count in enumerate(counts, 1):
                size = count * sum(blocks for _, blocks in plan)
                pool = []
                for _ in range(100 * size):
                    case = candidate(family, kind, transfer)
                    if case is None:
                        continue
                    key = tuple(words(case.text))
                    if key in seen or len(key) > LENGTH:
                        continue
                    seen.add(key)
                    pool.append(case)
                    if len(pool) == size:
                        break
                else:
                    raise RuntimeError((lang, kind, family, len(pool), size))
                rng.shuffle(pool)
                for split, blocks in plan:
                    splits[split].extend(pool.pop() for _ in range(count * blocks))
    for cases in splits.values():
        rng.shuffle(cases)
    return splits
