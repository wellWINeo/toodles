"""Run an isolated before/after comparison with frozen v0.2 and final text."""
import json
from pathlib import Path

from toodles.data import result, words
from toodles.duration6 import normalize_duration
from toodles.runtime import Engine, default_tools

OUT = Path("results/exp6")
# Fixed RU/EN meaning pairs. Only complete text is evaluated, never CTC
# matrices aligned to a different token sequence.
CASES = (
    ("hours", 3600, "запусти таймер на один час", "start a timer for one hour"),
    ("hours", 3600, "поставь мне таймер на час пожалуйста", "set me a timer for an hour please"),
    ("hours", 10800, "таймер на три часа", "timer for three hours"),
    ("hours", 21600, "пожалуйста включи таймер на 6 часов", "please start the timer for 6 hours"),
    ("hours", 43200, "заведи таймер на двенадцать часов", "set a timer for twelve hours"),
    ("hours", 7200, "засеки таймер на два часа", "start the timer for two hours"),
    ("compound", 4500, "таймер на час и пятнадцать минут", "timer for an hour and fifteen minutes"),
    ("compound", 5400, "установи таймер на один час тридцать минут", "set the timer for one hour thirty minutes"),
    ("compound", 10805, "поставь таймер на три часа и пять секунд", "set a timer for three hours and five seconds"),
    ("compound", 4330, "поставь таймер на 1 час 12 минут 10 секунд", "set a timer for 1 hour 12 minutes 10 seconds"),
    ("compound", 252, "таймер на четыре минуты двенадцать секунд", "timer for four minutes twelve seconds"),
    ("compound", 133, "включи таймер на две минуты и тринадцать секунд", "start a timer for two minutes and thirteen seconds"),
    ("compound", 725, "запусти таймер на 12 минут 5 секунд", "start the timer for 12 minutes 5 seconds"),
    ("compound", 1720, "засеки таймер на двадцать восемь минут сорок секунд", "set a timer for twenty eight minutes forty seconds"),
    ("correction", 780, "таймер на час нет на тринадцать минут", "timer for an hour actually thirteen minutes"),
    ("correction", 7200, "поставь таймер на час нет на два часа", "set a timer for an hour no make it two hours"),
    ("correction", 31, "заведи таймер на час ой на 31 секунду", "start a timer for an hour sorry 31 seconds"),
    ("correction", 420, "таймер на 4 минуты 5 секунд точнее на 7 минут", "timer for 4 minutes 5 seconds actually 7 minutes"),
    ("correction", 5400, "поставь таймер на 45 минут нет на час и 30 минут", "set a timer for 45 minutes no an hour and 30 minutes"),
    ("correction", 660, "таймер на двадцать минут нет на одиннадцать", "timer for twenty minutes no make it eleven"),
    ("clock", None, "поставь будильник на два часа дня", "set an alarm for two in the afternoon"),
    ("clock", None, "включи таймер в три часа ночи", "start a timer at three in the morning"),
    ("clock", None, "поставь таймер на три часа дня", "set a timer for three pm"),
    ("clock", None, "разбуди меня в 5 часов утра", "wake me at 5 am"),
    ("unsupported", None, "останови таймер на два часа", "stop the timer for two hours"),
    ("unsupported", None, "продли таймер на час и семь минут", "extend the timer by one hour and seven minutes"),
    ("unsupported", None, "поставь таймер отключения телевизора на час", "set the sleep timer on my tv for one hour"),
    ("unsupported", None, "не ставь таймер на пять часов", "do not set a timer for five hours"),
    ("unsupported", None, "включи таймер на час нет отмени", "set a timer for one hour never mind"),
    ("multiple", None, "запусти таймер на час и второй на 8 минут", "start a timer for one hour and another for 8 minutes"),
    ("multiple", None, "поставь два таймера на час и на две минуты", "set two timers for one hour and for two minutes"),
    ("multiple", None, "таймер на час и громкость на 45 процентов", "timer for an hour and volume to 45 percent"),
)


def compare(model, lang, name, category, text, expected):
    original = words(text)
    normalized = normalize_duration(original, lang)
    return dict(name=name, category=category, text=text, normalized=" ".join(normalized),
                changed=original != normalized, expected=expected,
                before=model.predict(original), after=model.predict(normalized))


def aggregate(rows):
    positives = [r for r in rows if r["expected"]["status"] == "call"]
    negatives = [r for r in rows if r["expected"]["status"] == "no_call"]
    metrics = dict(total=len(rows), positive=len(positives), negative=len(negatives),
                   changed=sum(r["changed"] for r in rows),
                   regressions=sum(r["before"] == r["expected"] != r["after"] for r in rows))
    for k in ("before", "after"):
        metrics[k] = dict(exact=sum(r[k] == r["expected"] for r in rows),
                          hits=sum(r[k] == r["expected"] for r in positives),
                          correct_tool=sum(r[k].get("tool") == r["expected"]["tool"] for r in positives),
                          false_calls=sum(r[k]["status"] == "call" for r in negatives))
    return metrics


def run():
    engine = Engine()
    rows = {}
    for lang in ("ru", "en"):
        model = engine.open(lang, default_tools(lang))
        if lang == "ru":
            old = json.loads(Path(".local/ru/golos/manifest.json").read_text())
            new = json.loads((OUT / "golos.json").read_text())["rows"]
            assert len(old) == 9 and len(new) == 50
            for field in ("transcript", "reference"):
                rows["pilot_" + field] = [
                    compare(model, lang, r["file"], "pilot", r[field], result(r["label"])) for r in old]
                rows["new_" + field] = [
                    compare(model, lang, r["uid"], r["group"], r[field], r["expected"]) for r in new]
                original = "greedy" if field == "transcript" else "reference_prediction"
                for record, prior in zip(rows["new_" + field], new, strict=True):
                    assert record["before"] == prior[original], record["name"]
        rows[lang] = []
        for i, (kind, seconds, ru, en) in enumerate(CASES):
            expected = ({"status": "no_call"} if seconds is None else
                        {"status": "call", "tool": "set_timer", "arguments": {"seconds": seconds}})
            row = compare(model, lang, str(i), kind, ru if lang == "ru" else en, expected)
            assert row["changed"] == (kind in ("hours", "compound")), row
            if row["changed"]:
                assert str(seconds) in row["normalized"].split()
            rows[lang].append(row)
    summary = {k: aggregate(v) for k, v in rows.items()}
    for k, v in summary.items():
        print(k, v)
    detail = {}
    for lang in ("ru", "en"):
        detail[lang] = {k: aggregate([r for r in rows[lang] if r["category"] == k])
                        for k in sorted({r["category"] for r in rows[lang]})}
    output = dict(input="final text only", summary=summary, by_category=detail, rows=rows)
    (OUT / "duration.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    run()
