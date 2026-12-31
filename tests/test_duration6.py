import unittest

from toodles.data import words
from toodles.duration6 import normalize_duration


class DurationTests(unittest.TestCase):
    def test_explicit_and_compound(self):
        for lang, source, expected in (
            ("ru", "Сбер поставь таймер на час", "сбер поставь таймер на 3600 секунд"),
            ("ru", "таймер ровно на два часа", "таймер ровно на 7200 секунд"),
            ("ru", "таймер на ровно два часа", "таймер на ровно 7200 секунд"),
            ("ru", "таймер через два часа и три минуты", "таймер через 7380 секунд"),
            ("ru", "таймер на час минуту и секунду", "таймер на 3661 секунду"),
            ("ru", "включи таймер на 12 минут 2 секунды пожалуйста", "включи таймер на 722 секунды пожалуйста"),
            ("ru", "таймер на двадцать две минуты и 12 секунд", "таймер на 1332 секунды"),
            ("en", "Set a timer for an hour", "set a timer for 3600 seconds"),
            ("en", "timer for one hour and five minutes and one second", "timer for 3901 seconds"),
            ("en", "start a countdown for 2 minutes 15 seconds please", "start a countdown for 135 seconds please"),
        ):
            tokens = words(source)
            result = normalize_duration(tokens, lang)
            self.assertEqual(tokens, words(source))
            self.assertEqual(result, words(expected))
            self.assertEqual(result, normalize_duration(result, lang))

    def test_non_matches(self):
        cases = {
            "ru": ["", "таймер", "два часа", "поставь будильник на три часа", "таймер на три часа дня",
                   "включи таймер в два часа", "таймер на 2 часа нет на три", "ой нет таймер на час",
                   "таймер на час и таймер на минуту", "поставь два таймера на час", "таймер на 2 часа и",
                   "таймер на 1 час 2 часа", "таймер на час с половиной", "таймер на 7 минут",
                   "заведи таймер на две минуты и включи свет", "включи таймер на 2 5 часа",
                   "таймер на 4 минуты 2 часа", "таймер на 2 часа 30", "таймер на час или 20 минут"],
            "en": ["", "timer", "a minute", "set a timer at two hours", "set an alarm for two hours",
                   "timer for 2 hours and 3 hours", "set a timer for 25 seconds", "timer for an hour or more",
                   "timer for an hour actually thirty minutes", "no set the timer for one hour",
                   "cancel timer for two hours", "set a timer for two hours and a half",
                   "set a timer for one hour and another for two minutes", "timer for 2 hours at 3 pm"],
        }
        for lang, phrases in cases.items():
            for phrase in phrases:
                self.assertEqual(normalize_duration(words(phrase), lang), words(phrase), phrase)
        with self.assertRaises(ValueError):
            normalize_duration([], "fr")


if __name__ == "__main__":
    unittest.main()
