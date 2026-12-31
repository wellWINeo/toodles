import unittest

from benchmarks.slots16 import resolve
from toodles.data import words


class SlotTests(unittest.TestCase):
    def test_phrase_roles(self):
        toggle = "Enable or disable updates"
        for lang, text, desc, label, old, target in [
            ("en", "when does Harbor reopen", "Check a company", "Company name", "does", "harbor"),
            ("ru", "ветер дай мне варианты", "Выбрать варианты", "Исходное слово", "варианты", "ветер"),
            ("en", "disable sync on battery", toggle, "Whether to sync", True, False),
            ("en", "run updates manually", toggle, "Whether to run automatically", True, False),
            ("en", "stop syncing", "Stop a task", "Whether to keep history", True, True),
        ]:
            for fn, key in [("alpha", "x"), ("beta", "y")]:
                with self.subTest(text=text, fn=fn):
                    kind = "boolean" if isinstance(old, bool) else "string"
                    props = {key: dict(type=kind, description=label)}
                    tool = dict(name=fn, description=desc, parameters=dict(properties=props))
                    raw = dict(tool=fn, status="call", arguments={key: old})
                    got = resolve(words(text), lang, tool, raw)
                    self.assertEqual(got, dict(tool=fn, status="call", arguments={key: target}))
                    self.assertEqual(raw["arguments"], {key: old})
                    self.assertEqual(resolve(words(text), lang, tool, dict(status="no_call")), dict(status="no_call"))
