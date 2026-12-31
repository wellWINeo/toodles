import unittest

from benchmarks.contrast18 import NAMES, features


class ContrastTests(unittest.TestCase):
    def score(self, query, desc, lang):
        vector = features(query, {"description": desc}, lang)
        self.assertEqual(len(vector), len(NAMES))
        self.assertTrue(all(isinstance(x, float) and x >= 0 for x in vector))
        return vector[0]

    def test_same_context_different_value(self):
        for lang, query, match, other in (
            ("en", "forecast fog on the coast", "Forecast coastal fog", "Forecast coastal snow"),
            ("ru", "южный ветер", "Южный ветер", "Северный ветер"),
            ("en", "check in tomorrow", "Check in tomorrow", "Check in the day after tomorrow"),
            ("ru", "покажи входящие счета", "Открыть входящие счета", "Открыть исходящие счета"),
        ):
            with self.subTest(lang=lang, query=query):
                self.assertGreater(self.score(query, other, lang), self.score(query, match, lang))

    def test_limited_scope(self):
        for lang, query, desc, condition in (
            ("en", "open the lobby", "Open the lobby", " if reception is staffed"),
            ("ru", "освети зал", "Осветить зал", " если зал свободен"),
        ):
            self.assertGreater(self.score(query + condition, desc, lang),
                               self.score(query + condition, desc + condition, lang))

    def test_ignores_identifiers_and_order(self):
        count = dict(type="integer", description="Box count")
        place = dict(type="string", description="Warehouse address")
        first = dict(name="rain", description="Pack boxes", parameters=dict(properties=dict(x=count, y=place)))
        other = dict(name="snow", description="Pack boxes", parameters=dict(properties=dict(wind=place, z=count)))
        self.assertEqual(features("pack 20 boxes", first, "en"), features("pack 20 boxes", other, "en"))
        self.assertEqual(features("pack 20 boxes", first, "en")[0], 0.)
        self.assertGreater(self.score("pack 20 boxes", "Pack boxes", "en"), 0.)

    def test_alternatives_allowed(self):
        self.assertEqual(self.score("deny access", "Allow or deny access", "en"), 0.)


if __name__ == "__main__":
    unittest.main()
