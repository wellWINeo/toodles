"""Both decoding orders use the same schema-independent pointer candidates."""

import unittest

from toodles.data import ROOMS, ROOM_WORDS, VALUES, WORDS, words
from toodles.values3 import candidates


CONSTANTS = [(-1, "null", None), (-1, "false", False), (-1, "true", True)]


class CandidateTests(unittest.TestCase):
    def test_constants_copies_and_conversions_in_source_order(self):
        self.assertEqual(candidates([], "ru"), CONSTANTS)
        self.assertEqual(candidates(["Kitchen", "now", "060", "0", "7"], "en"), CONSTANTS + [
            (0, "copy", "kitchen"), (0, "room", "kitchen"), (1, "copy", "now"),
            (2, "number", 60), (2, "mul60", 3600), (2, "div60", 1),
            (3, "number", 0), (3, "mul60", 0), (3, "div60", 0),
            (4, "number", 7), (4, "mul60", 420),
        ])

    def test_all_pilot_numerals_and_room_names(self):
        for lang in ("ru", "en"):
            for label, value in zip(WORDS[lang][1:], VALUES[1:], strict=True):
                expected = [(0, "number", value), (0, "mul60", value * 60)]
                if value % 60 == 0:
                    expected.append((0, "div60", value // 60))
                self.assertEqual(candidates(words(label), lang), CONSTANTS + expected)
            for phrase, room in zip(ROOM_WORDS[lang][1:], ROOMS[1:], strict=True):
                tokens = words(phrase)
                expected = [(i, "copy", word) for i, word in enumerate(tokens)]
                expected.append((len(tokens)-1, "room", room))
                self.assertEqual(candidates(tokens, lang), CONSTANTS + expected)

    def test_one_through_ten_and_integer_types(self):
        for lang, seq in [
            ("ru", "один два три четыре пять шесть семь восемь девять десять"),
            ("en", "one two three four five six seven eight nine ten"),
        ]:
            numbers = [(i, v) for i, op, v in candidates(seq.split(), lang) if op == "number"]
            self.assertEqual(numbers, list(enumerate(range(1, 11))))
            self.assertTrue(all(type(v) is int for _, v in numbers))

    def test_compound_revisions_and_repeated_values(self):
        tokens = "Three hundred and sixty no 60 60 actually one hundred seconds".split()
        self.assertEqual(candidates(tokens[:1], "en")[3:], [(0, "number", 3), (0, "mul60", 180)])
        self.assertEqual(candidates(tokens, "en")[3:], [
            (0, "number", 360), (0, "mul60", 21600), (0, "div60", 6),
            (4, "copy", "no"),
            (5, "number", 60), (5, "mul60", 3600), (5, "div60", 1),
            (6, "number", 60), (6, "mul60", 3600), (6, "div60", 1),
            (7, "copy", "actually"), (8, "number", 100), (8, "mul60", 6000),
            (10, "copy", "seconds"),
        ])
        self.assertEqual(tokens[0], "Three")

    def test_russian_inflections_and_corrections(self):
        tokens = "Двести двадцать одну нет две минуты в Кухню из спальни к кабинету за коридором".split()
        rows = candidates(tokens, "ru")
        self.assertEqual([(i, v) for i, op, v in rows if op == "number"], [(0, 221), (4, 2)])
        self.assertIn((7, "copy", "кухню"), rows)
        self.assertEqual([(i, v) for i, op, v in rows if op == "room"], [
            (7, "kitchen"), (9, "bedroom"), (11, "office"), (13, "hall"),
        ])

    def test_no_decision_from_context_and_no_cross_language_replacement(self):
        self.assertEqual(candidates(["cancel", "office", "off", "две"], "en"), CONSTANTS + [
            (0, "copy", "cancel"), (1, "copy", "office"), (1, "room", "office"),
            (2, "copy", "off"), (3, "copy", "две"),
        ])
        with self.assertRaises(ValueError):
            candidates([], "unknown")
