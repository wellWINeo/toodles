import unittest

from benchmarks.slots18 import resolve
from toodles.data import words


class SlotTests(unittest.TestCase):
    def test_synthetic_schemas(self):
        for lang, text, fields, values in [
            ("en", "limit conveyor to 12 kilometers an hour", ["Speed in km/h"], [12]),
            ("en", "limit conveyor to 12 miles per hour", ["Speed in km/h"], [None]),
            ("ru", "пульсометр 85", ["Частота в ударах в минуту"], [85]),
            ("ru", "цель 90 секунд", ["Частота в ударах в минуту"], [None]),
            ("en", "use 60 beats per minute", ["Duration in minutes"], [None]),
            ("en", "send three more parcels", ["Count", "Item"], [3, "parcels"]),
            ("ru", "радиус 230 метров от моста", ["Длина в метрах", "Центр"], [230, "моста"]),
            ("en", "let joy paint", ["Whether painting is allowed", "Painter"], [True, "joy"]),
        ]:
            with self.subTest(text=text):
                props = dict(a=dict(description=fields[0], type="boolean" if values[0] is True else "integer"))
                if len(fields) == 2:
                    props.update(b=dict(description=fields[1], type="string"))
                tool = dict(name="x", description="Action", parameters=dict(properties=props))
                raw = dict(tool="x", status="incomplete", arguments={})
                got = resolve(words(text), lang, tool, raw)
                expected = {} if None in values else dict(zip(props, values))
                self.assertEqual(got["arguments"], expected)
                self.assertEqual(got["status"], "call" if expected else "incomplete")
                self.assertEqual(raw["arguments"], {})
