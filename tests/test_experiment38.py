"""Contract checks and evidence for the optional demo adapters."""
from copy import deepcopy
from hashlib import sha256
import unittest

from benchmarks.context40 import revise, ROOMS
from benchmarks.pair38 import Engine, FOLLOWUP, _duration, _switch
from benchmarks.run38 import LANGS, MENU, OUT, PANELS, ROOT, cases, read
from tools.check_release import fingerprint, score
from toodles.data import words


class Evidence(unittest.TestCase):
    def test_sources_and_inputs(self):
        for panel in PANELS:
            report = read(OUT / f"{panel}.json")
            for path, digest in report["sha256"].items():
                self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)
            if panel != "natural":
                for lang in LANGS:
                    self.assertEqual(fingerprint(list(cases(panel, lang))), report[lang]["inputs"])
        context = read(OUT / "context.json")
        self.assertEqual(sha256((OUT / "voice.jsonl").read_bytes()).hexdigest(), context["voice_sha256"])

    def test_fresh_panel_and_metrics(self):
        report = read(OUT / "validation.json")
        for lang in LANGS:
            rows = list(cases("validation", lang))
            records = report[lang]["records"]
            texts = {" ".join(words(r["text"])) for r in rows}
            self.assertEqual(len(texts), 30)
            self.assertFalse(texts.intersection(" ".join(words(r["text"])) for r in cases("holdout", lang)))
            self.assertEqual([r["id"] for r in rows], [r["id"] for r in records])
            for variant, stats in report[lang]["summary"].items():
                flags = [score(row, rec["outputs"][variant]) for row, rec in zip(rows, records, strict=True)]
                self.assertEqual(sum(f["positive"] for f in flags), 15)
                self.assertEqual(sum(f["hit"] for f in flags), stats["exact"])
                self.assertEqual(sum(f["false"] for f in flags), stats["false_calls"])

    def test_constrained_asr_replay(self):
        menu = MENU["en"]
        self.assertEqual(revise("turn off light and living room", menu, ROOMS), "turn off light in living room")
        for tail in ("fan", "living room and office", "living room never mind", "living room tomorrow"):
            text = "turn on light and " + tail
            self.assertEqual(revise(text, menu, ROOMS), text)
        self.assertEqual(revise("turn off light and kitchen", menu[:1], ROOMS), "turn off light and kitchen")

    def test_complete_duration(self):
        for text, value in (("set timer for ten secs", 10), ("set timer for 12s", 12),
                            ("start a 3 min timer", 180), ("set timer for 2 mins and 5 secs", 125),
                            ("set timer for 0 secs", None), ("set timer for 5", None),
                            ("set timer for 5 secs or 7 secs", None), ("set timer for one min and", None),
                            ("cancel timer for five secs", None), ("set timer for 1m", None)):
            self.assertEqual(_duration(text, "en", True), value, text)
        self.assertEqual(_duration("на две минуты поставь таймер", "ru", True), 120)

    def test_complete_switch(self):
        self.assertEqual(_switch("в детской комнате выключи свет", "ru", "свет", True),
                         (False, "детской комнате"))
        for text in ("turn on light in the", "turn on light in living", "turn off lightsaber in living room",
                     "turn off light in kitchen and hall", "turn on light in kitchen later", "turn on off light in hall"):
            self.assertIsNone(_switch(text, "en", "light", True), text)


class Experiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine(FOLLOWUP)

    def test_revisions_and_threshold(self):
        session = self.engine.open("en", MENU["en"])
        trace = {}
        for prefix in ("turn", "turn on light", "turn on light in", "turn on light in living"):
            self.assertNotEqual(session.predict(prefix)["status"], "call")
        for sign, value in [("on", True), ("off", False)]:
            text = f"turn {sign} light in living room"
            pred = session.predict(text, trace=trace)
            self.assertEqual(pred, dict(status="call", tool="set_light", arguments=dict(room="living room", on=value)))
            self.assertEqual(trace["input"], text)
            self.assertEqual(len(trace["passes"]), 4)
        first = trace["first_view"]
        self.assertEqual(first["threshold"], trace["threshold"])
        self.assertEqual(first["candidates"][0]["name"], trace["candidates"][0]["name"])
        self.assertLess(first["candidates"][0]["score"], first["threshold"])
        self.assertGreaterEqual(trace["candidates"][0]["score"], trace["threshold"])
        self.assertEqual(session.predict(text + " never mind", trace=trace), {"status": "no_call"})
        self.assertNotIn("first_view", trace)

    def test_timer_field_and_catalog(self):
        menu = deepcopy(MENU["en"])
        menu[0]["name"] = "count_17"
        menu[0]["parameters"].update(properties={"n": dict(type="integer", description="Duration in secs")},
                                     required=["n"])
        before = deepcopy(menu)
        session = self.engine.open("en", menu)
        self.assertEqual(session.predict("set timer for ten secs"),
                         dict(status="call", tool="count_17", arguments=dict(n=10)))
        self.assertEqual(menu, before)
        for text in ("set timer for -7 secs", "set timer for 2.5 seconds", "set timer for 8 secs never mind"):
            self.assertNotEqual(session.predict(text)["status"], "call")
        menu[0]["parameters"]["properties"]["n"]["description"] = "Duration in minutes"
        self.assertNotEqual(self.engine.open("en", menu).predict("set timer for 7 secs")["status"], "call")

    def test_no_retry_to_unoffered_tool(self):
        session = self.engine.open("en", [t for t in MENU["en"] if t["name"] != "set_light"])
        trace = {}
        self.assertEqual(session.predict("turn off light in living room", trace=trace), {"status": "no_call"})
        self.assertNotIn("first_view", trace)
