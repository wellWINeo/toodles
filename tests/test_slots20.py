"""Schema-independent repairs. Use new names and non-training field values."""
from copy import deepcopy
import unittest

import numpy as np

from benchmarks.slots20 import ROOT, _load, evaluate, matrix, resolve
from toodles.data import words


def predict(lang, text, label, kind="string", name="custom", key="slot"):
    schema = {key: dict(type=kind, description=label)}
    tool = dict(name=name, description="Action", parameters=dict(properties=schema))
    raw = dict(tool=name, status="incomplete", arguments={})
    copy = deepcopy(raw)
    answer = resolve(words(text), lang, tool, raw)
    assert raw == copy
    return answer["arguments"].get(key)


class SlotTests(unittest.TestCase):
    def test_description_only(self):
        for lang, text, title, value in [
            ("en", "read the text into hungarian", "Target language", "hungarian"),
            ("ru", "переведи введенную фразу на венгерский", "Язык", "венгерский"),
            ("en", "read the weather in lisbon", "City", "lisbon"),
            ("ru", "конференции в липецке", "Город поиска", "липецке"),
            ("en", "get the weight of 3 kilograms of quartz", "Material name", "quartz"),
            ("ru", "рецепт на 20 граммов перца", "Название ингредиента", "перца"),
        ]:
            for name, key in [("tool_a", "alpha"), ("other", "beta")]:
                self.assertEqual(value, predict(lang, text, title, name=name, key=key))

    def test_boolean_and_scalar(self):
        self.assertIs(predict("en", "remind me to refill", "Whether to send alerts", "boolean"), True)
        self.assertIs(predict("ru", "перестань сообщать", "Уведомления", "boolean"), False)
        self.assertEqual(predict("en", "raise 18 to the second power", "Operand", "integer"), 18)
        self.assertIsNone(predict("en", "raise 18 seconds", "Operand", "integer"))

    def test_pointer_outputs(self):
        for lang, text, field in [("en", "check status of tulip", "Plant name"),
                                  ("ru", "проверь состояние тюльпана", "Название растения")]:
            vals, x = matrix(words(text), lang, field, "Action " + field)
            scores = evaluate(_load(lang), x)
            self.assertEqual(len(vals), len(scores))
            self.assertTrue(np.isfinite(scores).all())
            self.assertGreater(float(np.ptp(scores)), 0.)
            self.assertLess((ROOT / f"{lang}.npz").stat().st_size, 30000)
