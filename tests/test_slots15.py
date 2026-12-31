"""Refinement tests with synthetic opaque schemas."""
import unittest

from benchmarks.slots14 import resolve as frozen
from benchmarks.slots15 import resolve
from toodles.data import words


def run(text, lang, label, kind="string", old=None, name="x", key="y"):
    props = {key: dict(type=kind, description=label)}
    tool = dict(name=name, description="Request", parameters=dict(properties=props))
    args = {} if old is None else {key: old}
    raw = dict(tool=name, status="incomplete", arguments=args)
    return resolve(words(text), lang, tool, raw)


class RefinementTests(unittest.TestCase):
    def test_syntactic_positions_and_renaming(self):
        for text, lang, label, old, target in [
            ("bring Nova's bag", "en", "Owner name", "bag", "nova"),
            ("which files by Harper are available", "en", "Owner surname", "available", "harper"),
            ("скажи когда Астра начнет", "ru", "Имя участника", "когда", "астра"),
            ("какой путь в саратов на машине", "ru", "Пункт назначения", "машине", "саратов"),
        ]:
            for name, key in [("alpha", "x"), ("beta", "z")]:
                with self.subTest(text=text, name=name):
                    got = run(text, lang, label, old=old, name=name, key=key)
                    self.assertEqual(got, dict(tool=name, status="call", arguments={key: target}))

    def test_delivery_intent_is_typed(self):
        for text, lang, label, expected in [
            ("subscribe to updates", "en", "Whether to send updates", True),
            ("unsubscribe from reports", "en", "Whether to send reports", False),
            ("сообщай о погоде", "ru", "Сообщать ли о погоде", True),
            ("отпиши от новостей", "ru", "Присылать ли новости", False),
        ]:
            with self.subTest(text=text):
                got = run(text, lang, label, "boolean", not expected)
                self.assertIs(got["arguments"]["y"], expected)
        self.assertEqual(run("send a message", "en", "Whether to encrypt it", "boolean")["arguments"], {})

    def test_rejected_quantities_and_units(self):
        for text, lang, label, value in [
            ("use five minutes instead of twelve", "en", "Duration in seconds", 300),
            ("вместо шести выбери девять", "ru", "Количество", 9),
            ("use five degrees instead of twelve", "en", "Duration in seconds", None),
        ]:
            with self.subTest(text=text):
                got = run(text, lang, label, "integer")
                self.assertEqual(got["arguments"], {} if value is None else {"y": value})

    def test_no_call_and_ambiguous_types(self):
        props = {k: dict(type="string", description="Name") for k in ("a", "b")}
        tool = dict(name="z", description="Compare", parameters=dict(properties=props))
        for raw in [dict(status="no_call"), dict(tool="z", status="incomplete", arguments={})]:
            data = (words("compare orders by rose"), "en", tool, raw)
            self.assertEqual(resolve(*data), frozen(*data))
