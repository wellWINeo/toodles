"""Small closed-schema experiment. All labels describe only words already seen."""
from dataclasses import dataclass
import hashlib
import random
import re

import numpy as np

LANGUAGES = ("ru", "en")
VALUES = (None, 2, 3, 5, 10, 15, 20, 30, 50, 60, 100, 300)
WORDS = {
    "ru": ("", "две", "три", "пять", "десять", "пятнадцать", "двадцать", "тридцать", "пятьдесят", "шестьдесят", "сто", "триста"),
    "en": ("", "two", "three", "five", "ten", "fifteen", "twenty", "thirty", "fifty", "sixty", "one hundred", "three hundred"),
}
ROOMS = ("", "kitchen", "bedroom", "office", "hall")
ROOM_WORDS = {
    "ru": ("", "на кухне", "в спальне", "в кабинете", "в коридоре"),
    "en": ("", "in the kitchen", "in the bedroom", "in the office", "in the hall"),
}
TOOLS = ("none", "set_timer", "set_volume", "set_light")
# Tool, number, unit, room, switch. Zero in an argument means "missing".
SIZES = (len(TOOLS), len(VALUES), 3, len(ROOMS), 3)
NONE = (0,) * len(SIZES)
SCHEMA = {
    "ru": ("действие", "таймер время", "таймер единица", "громкость проценты", "свет комната", "свет состояние"),
    "en": ("action", "timer duration", "timer unit", "volume percent", "light room", "light power"),
}
LENGTH = 24


def words(s):
    return re.findall(r"[a-zа-я0-9]+", s.lower().replace("ё", "е"))


def result(label):
    tool, value, unit, room, power = map(int, label)
    if tool == 0:
        return {"status": "no_call"}
    if tool == 1:
        args = {"seconds": VALUES[value] * (60 if unit == 1 else 1) if unit and value else None}
    elif tool == 2:
        if value and VALUES[value] > 100:
            return {"status": "invalid"}
        args = {"percent": VALUES[value]}
    else:
        args = {"room": ROOMS[room] or None, "on": power == 1 if power else None}
    return {"status": "incomplete" if None in args.values() else "call",
            "tool": TOOLS[tool], "arguments": args}


@dataclass(frozen=True)
class Case:
    chunks: tuple
    labels: tuple
    kind: str

    @property
    def text(self):
        return " ".join(self.chunks)


def dataset(lang):
    """Split by complete utterance; keep explicit continuation pairs for test only."""
    if lang not in LANGUAGES:
        raise ValueError(lang)
    ru = lang == "ru"
    rng = random.Random(731 if ru else 641)
    nums, rooms = WORDS[lang], ROOM_WORDS[lang]
    def pick(a, b):
        return rng.choice((a if ru else b).split("|"))

    records = {k: [] for k in ("train", "dev", "test", "pairs")}
    seen = set()
    for i, unit, n in [(3, 1, 10), (11, 2, 10), (3, 1, 2)]:
        start = "поставь таймер" if ru else "set a timer"
        first = ("на пять минут" if unit == 1 else "на триста секунд") if ru else (
            "for five minutes" if unit == 1 else "for three hundred seconds")
        end = ("нет на " if ru else "actually make it ") + nums[VALUES.index(n)]
        records["pairs"].append(Case((start, first, end), (
            (1, 0, 0, 0, 0), (1, i, unit, 0, 0), (1, VALUES.index(n), unit, 0, 0)), "pair"))

    # Exclude every paraphrase of these initial-value, unit, correction triples.
    protected = {(3, 1, 4), (11, 2, 4), (3, 1, 1)}
    for _ in range(17000):
        intro = pick("|пожалуйста|давай|сейчас|пожалуйста сейчас|", "|please|could you|can you|please now|")
        fix = pick("нет|лучше|ой нет|хотя нет|точнее", "no|actually|sorry|wait|no actually")
        family = rng.choices((1, 2, 3, 0), (4, 3, 3, 1))[0]
        if family == 1:
            a = pick("поставь таймер|запусти таймер|таймер|установи таймер",
                     "set a timer|start a timer|set the timer|timer")
            unit = rng.choice((1, 2))
            i, j = rng.sample(range(1, len(nums)), 2)
            if (i, unit, j) in protected:
                continue
            if ru:
                suffix = ("минуты" if i <= 2 else "минут") if unit == 1 else ("секунды" if i <= 2 else "секунд")
            else:
                suffix = "minutes" if unit == 1 else "seconds"
            b = ("на " if ru else "for ") + nums[i] + " " + suffix
            c = fix + (" на " if ru else " make it ") + nums[j]
            y0, y1, y2 = (1, 0, 0, 0, 0), (1, i, unit, 0, 0), (1, j, unit, 0, 0)
        elif family == 2:
            a = pick("поставь громкость|громкость|измени громкость|установи громкость",
                     "set volume|change the volume|set the volume|volume")
            i, j = rng.sample(range(3, len(nums) - 1), 2)
            b = ("на " if ru else "to ") + nums[i] + (" процентов" if ru else " percent")
            c = fix + (" на " if ru else " make it ") + nums[j]
            y0, y1, y2 = (2, 0, 0, 0, 0), (2, i, 0, 0, 0), (2, j, 0, 0, 0)
        elif family == 3:
            switch = rng.choice((1, 2))
            i, j = rng.sample(range(1, len(rooms)), 2)
            a = (pick("включи свет|зажги свет", "turn on the light|switch on the lights") if switch == 1
                 else pick("выключи свет|погаси свет", "turn off the light|switch off the lights"))
            b, c = rooms[i], fix + " " + rooms[j]
            y0, y1, y2 = (3, 0, 0, 0, switch), (3, 0, 0, i, switch), (3, 0, 0, j, switch)
        else:
            a = pick("расскажи|покажи|какая|где|объясни|я вижу",
                     "tell me|show me|where is|how is|explain|i see")
            b = pick("погода|книга|музыка|свет|таймер|фотография", "the weather|a book|music|a light|a timer|a photo")
            c = pick("сегодня|теперь|завтра|дома", "today|right now|tomorrow|at home")
            y0 = y1 = y2 = NONE
        a = (intro + " " + a).strip()
        kind = rng.choices(("correct", "cancel", "plain"), (5, 2, 3))[0]
        if family == 0:
            kind = "other"
        elif kind == "cancel":
            c = fix + " " + pick("отмени|отмена|не надо|ничего не делай",
                                 "cancel that|cancel|never mind|forget it")
            y2 = NONE
        elif kind == "plain":
            # The last word completes the phrase. Percent is already inferable.
            p = b.split()
            b, c = " ".join(p[:-1]), p[-1]
            y2 = y1
            if family in (1, 2):
                y1 = (family, i, 0, 0, 0)
            else:
                y1 = y0
        case = Case((a, b, c), (y0, y1, y2), kind)
        if case.text in seen:
            continue
        seen.add(case.text)
        bucket = int(hashlib.sha256(case.text.encode()).hexdigest()[:8], 16) % 10
        split = "test" if bucket == 0 else "dev" if bucket == 1 else "train"
        records[split].append(case)
    # No target symbols or split names are passed to the input encoders.
    for key, limit in (("train", 4096), ("dev", 256), ("test", 512)):
        rng.shuffle(records[key])
        records[key] = records[key][:limit]
        assert len(records[key]) == limit
    return records


def vocabulary(lang, train):
    names = {w for case in train for w in words(case.text)}
    names.update(w for desc in SCHEMA[lang] for w in words(desc))
    return ["<pad>", "<unk>"] + sorted(names)


def schema_ids(lang, vocab):
    ids = {w: i for i, w in enumerate(vocab)}
    return [[ids[w] for w in words(s)] + [0] * (2 - len(words(s))) for s in SCHEMA[lang]]


def synthetic_frames(seq, size, rng):
    """Controlled word CTC fixture. Noise never uses labels, and is shared across prefixes."""
    blank = np.zeros(size, np.float32)
    blank[0] = 1
    frames = [blank]
    for token in seq:
        wrong = int(rng.integers(1, size))
        posterior = blank * 0.06
        p = rng.uniform(.32, .46) if rng.random() < .08 else rng.uniform(.64, .93)
        posterior[token] += p
        posterior[wrong] += .94 - p
        frames.extend([posterior, posterior, blank])
    return np.array(frames)


def collapse(probs, blank=0):
    """One posterior per nonblank CTC run; keep the first frame to remain causal."""
    best = probs.argmax(-1)
    starts = (best != blank) & (best != np.r_[-1, best[:-1]])
    reduced = probs[starts].copy()
    reduced[:, blank] = 0
    return reduced / reduced.sum(-1, keepdims=True)


def arrays(cases, vocab, seed=121):
    """x[utterance,word,vocab], end offsets and structured targets at three revisions."""
    index = {w: i for i, w in enumerate(vocab)}
    ids = np.zeros((len(cases), LENGTH), np.int32)
    soft = np.zeros((*ids.shape, len(vocab)), np.float32)
    stop = np.zeros((len(cases), 3), np.int32)
    for k, case in enumerate(cases):
        parts = [words(p) for p in case.chunks]
        seq = [index.get(w, 1) for p in parts for w in p]
        stop[k] = np.cumsum([len(p) for p in parts])
        ids[k, :len(seq)] = seq
        rng = np.random.default_rng([k, seed])
        soft[k, :len(seq)] = collapse(synthetic_frames(seq, len(vocab), rng))
    full = np.eye(len(vocab), dtype=np.float32)[ids]
    hard = np.eye(len(vocab), dtype=np.float32)[soft.argmax(-1)]
    return dict(text=full, hard=hard, ctc=soft, ends=stop,
                y=np.array([c.labels for c in cases], np.int32))
