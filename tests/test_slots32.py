"""Transfer tests use unrelated tool and field identifiers in both languages."""
from copy import deepcopy
import unittest

from benchmarks.slots22 import resolve as baseline
from benchmarks.slots32 import resolve
from toodles.data import words


class SlotReranking(unittest.TestCase):
    def check_value(self, lang, text, description, label, initial, expected):
        for name, key in (("srv_8", "flag"), ("x17", "quantity")):
            with self.subTest(lang=lang, text=text, name=name):
                kind = "boolean" if isinstance(initial, bool) else "string"
                props = {key: dict(type=kind, description=label)}
                tool = dict(name=name, description=description,
                            parameters=dict(type="object", required=[key], properties=props))
                raw = dict(status="call", tool=name, arguments={key: initial})
                inputs = (words(text), lang, tool, raw)
                before = deepcopy(inputs)
                self.assertEqual(resolve(*inputs), dict(status="call", tool=name, arguments={key: expected}))
                self.assertEqual(inputs, before)

    def test_role_of_a_person(self):
        self.check_value("en", "assign demi to inspect this file", "Choose a document inspector",
                         "Employee name", "inspect", "demi")
        self.check_value("ru", "показывай дарье записи когда я занят", "Делиться журналом",
                         "Имя собеседника", "записи", "дарье")

    def test_destination_skips_modifiers(self):
        self.check_value("en", "give the latest bus to calais", "Get next departure",
                         "Destination city", "latest", "calais")

    def test_blocker_and_permission_have_opposite_polarity(self):
        self.check_value("en", "turn off the blocker for external links", "Configure external links",
                         "Whether to allow external links", False, True)
        self.check_value("ru", "включи блокировку ввода", "Настроить разрешение",
                         "Разрешить ли ввод", True, False)

    def test_trigger_does_not_reverse_requested_action(self):
        self.check_value("en", "set filters to pause automatically when i stop", "Configure filter defaults",
                         "Whether to pause automatically when motion stops", False, True)

    def test_no_call_incomplete_and_self_corrections_are_preserved(self):
        props = {"k": dict(type="string", description="Contact name"),
                 "n": dict(type="integer", description="Number of days")}
        tool = dict(name="test", description="Notify a contact",
                    parameters=dict(type="object", required=list(props), properties=props))
        for text, raw in (
            ("assign jo to the file", dict(status="no_call")),
            ("assign jo to the file", dict(status="incomplete", tool="test", arguments={"k": "file"})),
            ("assign jo for 2 days actually sol for 4 days",
             dict(status="call", tool="test", arguments={"k": "sol", "n": 4})),
        ):
            args = words(text), "en", tool, raw
            self.assertEqual(resolve(*args), baseline(*args))
