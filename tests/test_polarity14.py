import unittest

from benchmarks.polarity14 import NAMES, features


def schema(description, **fields):
    return {"description": description, "parameters": {"properties": fields}}


class PolarityTests(unittest.TestCase):
    def score(self, query, description, lang="en", **fields):
        values = features(query, schema(description, **fields), lang)
        self.assertEqual(len(values), len(NAMES))
        self.assertEqual(len(set(NAMES)), len(NAMES))
        self.assertTrue(all(isinstance(x, float) for x in values))
        return dict(zip(NAMES, values))

    def test_synonyms_and_conflicts(self):
        for lang, query, matching, opposite, other in [
            ("en", "erase the photograph", "Delete a picture", "Add an image", "Delete a video"),
            ("ru", "убери снимок", "Удалить фотографию", "Добавить изображение", "Удалить видео"),
        ]:
            with self.subTest(lang=lang):
                self.assertEqual(self.score(query, matching, lang)["compatible"], 1)
                self.assertEqual(self.score(query, opposite, lang)["opposite"], 1)
                self.assertEqual(self.score(query, other, lang)["object_conflict"], 1)

    def test_multiple_permitted_directions(self):
        for lang, query, description in [
            ("ru", "отключи свет", "Включить или выключить освещение"),
            ("en", "switch the light off", "Turn the light on or off"),
        ]:
            signals = self.score(query, description, lang)
            self.assertEqual(signals["head_hit"], 1)
            self.assertEqual(signals["opposite"], 0)

    def test_extra_scope_and_withdrawal(self):
        s = self.score("не закрывай все двери завтра", "Закрыть дверь", "ru")
        for key in ["extra_bulk", "negative", "extra_time"]:
            self.assertEqual(s[key], 1)
        self.assertEqual(self.score("open the door, never mind", "Open door")["withdrawn"], 1)

    def test_direction_and_parameter_units(self):
        distance = dict(type="integer", description="Distance in meters")
        s = self.score("move 12 seconds right", "Move left", distance=distance)
        self.assertEqual((s["facet_conflict"], s["unit_conflict"]), (1, 1))
        s = self.score("move 15 meters left", "Move left", distance=distance)
        self.assertEqual((s["facet_hit"], s["unit_match"], s["excess_numbers"]), (1, 1, 0))
        self.assertEqual(self.score("move 10 to 20 meters", "Move", distance=distance)["excess_numbers"], 1)

    def test_opaque_ids_and_field_order(self):
        length = dict(type="integer", description="Distance in meters")
        name = dict(type="string", description="Name of the object")
        a = dict(schema("Move left", x=length, y=name), name="close_door")
        b = dict(schema("Move left", door=name, close=length), name="move_left")
        self.assertEqual(features("close door", a, "en"), features("close door", b, "en"))


if __name__ == "__main__":
    unittest.main()
