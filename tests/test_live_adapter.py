"""Revisions, matching schemas and speech-only substitutions in the live demo."""
from copy import deepcopy
from hashlib import sha256
import unittest

from benchmarks.live_adapter import Engine
from benchmarks.run38 import MENU, ROOT, read


class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        cls.en = cls.engine.open("en", MENU["en"])

    def test_speech_and_text_are_separate(self):
        for text in ("turn off light and living room", "turn off lied and living room"):
            trace = {}
            self.assertEqual(self.en.predict(text, trace=trace, voice_rooms={"living room"}),
                             dict(status="call", tool="set_light", arguments=dict(room="living room", on=False)))
            self.assertEqual(trace["transcript"], text)
            self.assertEqual(trace["normalized"], "turn off light in living room")
            self.assertEqual(trace["resolved"]["arguments"]["room"], "living room")
            self.assertNotEqual(self.en.predict(text)["status"], "call")
        for tail in ("fan", "living room tomorrow", "living room and office", "living room never mind"):
            self.assertNotEqual(self.en.predict("turn off light and " + tail,
                                                voice_rooms={"living room"})["status"], "call")
        for text in ("put -5 seconds on a timer", "put 2.5 seconds on a timer", "set timer for +5 secs"):
            self.assertNotEqual(self.en.predict(text)["status"], "call")
        for text in ("light up the lights in the kitchen", "light up with lights in the kitchen"):
            self.assertEqual(self.en.predict(text, voice_rooms={"kitchen"}),
                             dict(status="call", tool="set_light", arguments=dict(room="kitchen", on=True)))

    def test_other_units_are_not_rewritten(self):
        tools = deepcopy(MENU["en"])
        tools[0]["parameters"]["properties"]["seconds"]["description"] = "duration in minutes"
        for menu in (tools, MENU["en"][1:]):
            trace = {}
            self.engine.open("en", menu).predict("said timer for ten seconds", trace=trace, voice_rooms=set())
            self.assertNotIn("normalized", trace)

    def test_creation_must_not_pause_an_existing_timer(self):
        for lang, query, edits in (
            ("en", "set timer for ten secs", ("pause a timer", "delay a timer", "extend a countdown")),
            ("ru", "поставь таймер на десять секунд", ("приостановить таймер", "продлить таймер")),
        ):
            for desc in edits:
                tools = deepcopy(MENU[lang])
                timer = next(t for t in tools if t["name"] == "set_timer")
                timer.update(name="another_action", description=desc)
                self.assertEqual(self.engine.open(lang, tools).predict(query), {"status": "no_call"}, desc)
        tools = deepcopy(MENU["en"])
        tools[0].update(name="other", description="add a timer")
        self.assertEqual(self.engine.open("en", tools).predict("set timer for ten secs"),
                         dict(status="call", tool="other", arguments={"seconds": 10}))

    def test_log_matches_adapter(self):
        report = read(ROOT / "results/live/checks.json")
        self.assertEqual(report["adapter"], sha256((ROOT / "benchmarks/live_adapter.py").read_bytes()).hexdigest())
        for lang in ("en", "ru"):
            self.assertFalse(report["regression"][lang]["changes_from_v39"])
            self.assertEqual(report["validation"][lang]["summary"]["exact"], 15)
