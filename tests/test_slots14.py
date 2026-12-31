"""Description-only extraction, with synthetic examples independent of the menus."""
import unittest

from benchmarks.slots14 import resolve
from toodles.data import words


def schema(description, **fields):
    props = {key: dict(type=kind, description=label) for key, (kind, label) in fields.items()}
    return dict(name="opaque", description=description, parameters=dict(properties=props))


def predict(text, tool, lang="en", **args):
    raw = dict(status="incomplete", tool=tool["name"], arguments=args)
    return resolve(words(text), lang, tool, raw)


class SlotTests(unittest.TestCase):
    def test_name_and_quantity_in_both_languages(self):
        for lang, action, field, duration, request, name in [
            ("en", "Shift a named reservation", "Booking title", "Duration in minutes",
             "move sunrise by twenty minutes", "sunrise"),
            ("ru", "Сдвинуть бронирование", "Название брони", "Интервал в минутах",
             "перенеси рассвет на двадцать минут", "рассвет"),
        ]:
            with self.subTest(lang=lang):
                tool = schema(action, x=("string", field), y=("integer", duration))
                got = predict(request, tool, lang)
                self.assertEqual(got, dict(status="call", tool="opaque", arguments={"x": name, "y": 20}))

    def test_renaming_does_not_change_extraction(self):
        for fn, key in [("alpha", "slot"), ("beta", "other")]:
            tool = schema("Save the current layout", **{key: ("string", "Layout name")})
            tool["name"] = fn
            got = predict("save the current layout as coral", tool)
            self.assertEqual(got, dict(status="call", tool=fn, arguments={key: "coral"}))

    def test_missing_and_ambiguous_values(self):
        tool = schema("Save the current layout", x=("string", "Layout name"))
        for request in ("save the current layout please", "save as rose or as mint", "save as"):
            with self.subTest(request=request):
                self.assertEqual(predict(request, tool)["arguments"], {})

    def test_explicit_visibility(self):
        for lang, label, request, expected in [
            ("en", "Whether to display guides", "keep guides hidden", False),
            ("ru", "Разрешить ли подсказки", "заблокируй подсказки", False),
            ("en", "Whether to display guides", "make guides visible", True),
        ]:
            with self.subTest(request=request):
                tool = schema("Control", x=("boolean", label))
                got = predict(request, tool, lang, x=not expected)
                self.assertIs(got["arguments"]["x"], expected)

    def test_unrelated_booleans_and_conflicts(self):
        for request, label in [("show labels", "Whether to sort alphabetically"),
                               ("show and hide labels", "Whether to display labels"),
                               ("adjust labels on screen", "Whether to display labels"),
                               ("adjust labels", "Whether to display labels")]:
            tool = schema("Configure labels", x=("boolean", label))
            self.assertEqual(predict(request, tool)["arguments"], {})

    def test_units_and_explicit_numbers(self):
        for label, request, expected in [
            ("Length in millimeters", "set length to seven centimeters", None),
            ("Duration in minutes", "set duration to two hours", 120),
            ("Duration in hours", "set duration to 31 minutes", None),
            ("Duration in seconds", "set duration to seven", None),
            ("Revolutions per minute", "set speed to 300", None),
            ("Scale percentage", "set scale to 130 percent", 130),
            ("Scale percentage", "set scale to 130 degrees", None),
            ("Battery percentage", "set battery to 130 percent", None),
            ("Count", "increase count", None),
        ]:
            with self.subTest(request=request):
                tool = schema("Adjust", x=("integer", label))
                got = predict(request, tool)
                self.assertEqual(got["arguments"], {} if expected is None else {"x": expected})

    def test_rejection_and_nonmutation(self):
        tool = schema("Store image", x=("string", "Image title"))
        raw = dict(status="no_call")
        self.assertEqual(resolve(["store"], "en", tool, raw), raw)
        raw = dict(status="incomplete", tool="opaque", arguments={})
        resolve(words("store as violet"), "en", tool, raw)
        self.assertEqual(raw["arguments"], {})
