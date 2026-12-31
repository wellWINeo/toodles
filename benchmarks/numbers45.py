"""Independent quantity contrasts. Run python -m benchmarks.numbers45 from the project root."""
from hashlib import sha256
import json
from pathlib import Path

from tools.check_release import fingerprint

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/exp45/numbers.json"
LOCK = {
    "en": "90f0079eba79799229ecad264770ecaa1428a9257c3ff9def87ddd18ce38b1d1",
    "ru": "a3f1ec64a471a082274984a7f55ea5a292b9cbe72a8a4bbf2a2476c3081341b8",
}
REJECT = {"status": "no_call"}

# Each adjacent pair shares a domain. The numeric value describes a different role.
ITEMS = [
    ("set_cartons", ("Set the number of cartons", "Задать количество коробок"),
     ("Number of cartons", "Количество коробок"), [
         (6, "Set the carton count to 6", "Установи количество коробок равным 6"),
         (8, "I need eight cartons", "Мне нужно восемь коробок"),
         (12, "Make it 12 cartons in total", "Пусть всего будет 12 коробок")]),
    ("set_bottles_per_carton", ("Set the number of bottles per carton", "Задать число бутылок в каждой коробке"),
     ("Bottles per carton", "Бутылок на коробку"), [
         (6, "Set 6 bottles per carton", "Установи по 6 бутылок на коробку"),
         (8, "Pack eight bottles in each carton", "Уложи по восемь бутылок в каждую коробку"),
         (12, "Each carton should hold 12 bottles", "В каждой коробке должно быть 12 бутылок")]),
    ("set_rows", ("Set the number of seating rows", "Задать число рядов в зале"),
     ("Number of rows", "Количество рядов"), [
         (5, "Set the number of rows to 5", "Сделай 5 рядов в зале"),
         (9, "Arrange the seats in nine rows", "Расставь кресла в девять рядов"),
         (14, "There should be 14 rows in total", "Всего должно быть 14 рядов")]),
    ("set_seats_per_row", ("Set the number of seats per row", "Задать число мест в каждом ряду"),
     ("Seats per row", "Мест в ряду"), [
         (5, "Set 5 seats per row", "Установи по 5 мест в ряду"),
         (9, "Put nine seats in each row", "Поставь по девять кресел в каждый ряд"),
         (14, "Each row should have 14 seats", "В каждом ряду должно быть 14 мест")]),
    ("set_temperature", ("Set the temperature in degrees Celsius", "Задать температуру в градусах Цельсия"),
     ("Target temperature", "Итоговая температура"), [
         (18, "Set the temperature to 18 degrees", "Установи температуру 18 градусов"),
         (20, "Make it twenty degrees", "Сделай двадцать градусов"),
         (23, "Raise the temperature to 23 degrees", "Повысь температуру до 23 градусов")]),
    ("raise_temperature", ("Increase the temperature by a number of degrees", "Повысить температуру на несколько градусов"),
     ("Increase in degrees", "Прибавка в градусах"), [
         (3, "Raise the temperature by 3 degrees", "Повысь температуру на 3 градуса"),
         (2, "Make it two degrees warmer", "Сделай на два градуса теплее"),
         (5, "Add 5 degrees to the current temperature", "Прибавь 5 градусов к текущей температуре")]),
    ("set_font_size", ("Set the font size in points", "Задать размер шрифта в пунктах"),
     ("Target size in points", "Размер в пунктах"), [
         (10, "Set the font size to 10 points", "Задай размер шрифта 10 пунктов"),
         (12, "Use a twelve point font", "Сделай шрифт двенадцать пунктов"),
         (16, "Increase the font size to 16 points", "Увеличь размер шрифта до 16 пунктов")]),
    ("increase_font_size", ("Increase the font size by a number of points", "Увеличить размер шрифта на несколько пунктов"),
     ("Increase in points", "Прибавка в пунктах"), [
         (2, "Increase the font size by 2 points", "Увеличь размер шрифта на 2 пункта"),
         (3, "Make the font three points larger", "Сделай шрифт на три пункта больше"),
         (4, "Add 4 points to the font size", "Добавь 4 пункта к размеру шрифта")]),
]
NEGATIVES = [
    ("unsupported", "Set the carton weight to 6 kilograms", "Задай вес коробки 6 килограммов"),
    ("unsupported", "Leave 12 centimeters between rows", "Оставь 12 сантиметров между рядами"),
    ("unsupported", "Lower the temperature by 3 degrees", "Понизь температуру на 3 градуса"),
    ("unsupported", "Shrink the font by 2 points", "Уменьши шрифт на 2 пункта"),
    ("incomplete", "Set the number of cartons", "Установи число коробок"),
    ("incomplete", "Increase the temperature", "Повысь температуру"),
    ("question", "Is the font size 12 points?", "Сейчас размер шрифта 12 пунктов?"),
    ("question", "Are there 9 seats in each row?", "В каждом ряду по 9 мест?"),
    ("cancel", "Set 10 cartons, actually forget it", "Поставь 10 коробок, хотя нет, отбой"),
    ("cancel", "Raise the temperature by 2 degrees, never mind", "Прибавь 2 градуса, нет, отмена"),
    ("prohibit", "Do not set the font size to 16 points", "Не устанавливай размер шрифта 16 пунктов"),
    ("prohibit", "Do not put 6 seats in each row", "Не ставь по 6 мест в каждый ряд"),
]


def cases(lang):
    k = ("en", "ru").index(lang)
    menu = []
    for name, description, field, _ in ITEMS:
        props = {"value": dict(type="integer", description=field[k])}
        menu.append(dict(name=name, description=description[k],
                         parameters=dict(type="object", required=["value"], properties=props)))
    for i, (name, _, _, examples) in enumerate(ITEMS):
        for j, example in enumerate(examples):
            shift = 3 * j
            tools = menu[shift:] + menu[:shift]
            expected = dict(status="call", tool=name, arguments={"value": example[0]})
            for kind, choices, y in (("call", tools, expected),
                                     ("missing", [t for t in tools if t["name"] != name], REJECT)):
                yield dict(id=f"{i}/{j}/{kind}", group=kind, text=example[1+k], tools=choices, expected=y)
    for i, example in enumerate(NEGATIVES):
        yield dict(id=f"negative/{i}", group=example[0], text=example[1+k], tools=menu, expected=REJECT)


def main():
    from benchmarks.abstain45 import abstain, calibrate
    from benchmarks.live_adapter import Engine
    from benchmarks.peers42 import manifest, summarize
    from tools.check_release import ARCHIVE_SHA256, verify_files

    verify_files()
    files = ("numbers45", "live_adapter", "abstain45", "pair38", "phrasing39")
    report = dict(archive_sha256=ARCHIVE_SHA256, posthoc=True,
                  sha256={s: sha256((ROOT / f"benchmarks/{s}.py").read_bytes()).hexdigest() for s in files})
    engine = Engine()
    for lang, locked in LOCK.items():
        rows = list(cases(lang))
        info = manifest(rows)
        if info["input_hash"] != locked:
            raise ValueError(f"Fixture changed: {lang}")
        calibration = calibrate(lang)
        predictions = {"live": [], "posthoc": []}
        sessions = {}
        for r in rows:
            tools = r["tools"]
            key = fingerprint(tools)
            if key not in sessions:
                sessions[key] = engine.open(lang, tools)
            pred = sessions[key].predict(r["text"])
            filtered = abstain(r["text"], tools, pred, calibration["excluded"], posthoc=True)
            predictions["live"].append(dict(id=r["id"], prediction=pred))
            predictions["posthoc"].append(dict(id=r["id"], prediction=filtered))
        summary = {k: summarize(rows, records) for k, records in predictions.items()}
        report[lang] = dict(**info, calibration=calibration, summary=summary, results=predictions)
        for key, s in summary.items():
            print(lang, key, f"{s['hits']}/{s['calls']} exact, {s['neg_false']}/{s['negatives']} false, "
                  f"{s['by_group']['missing']['neg_false']} missing, {s['both']} correct pairs", flush=True)
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
