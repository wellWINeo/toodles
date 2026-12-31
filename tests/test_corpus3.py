"""Contracts for per-turn tool catalogs and streaming argument labels."""
import unittest

from toodles.corpus3 import DOMAINS, KNOWN, UNSEEN, Case, catalog, dataset
from toodles.data import LANGUAGES, LENGTH, ROOMS, ROOM_WORDS, words


class SchemaCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracks = {lang: dataset(lang) for lang in LANGUAGES}

    def test_splits_and_catalogs(self):
        pools = [{row[0] for row in rows} for rows in (KNOWN, UNSEEN, DOMAINS)]
        known, unseen, domains = pools
        self.assertEqual(list(map(len, pools)), [44, 8, 8])
        for lang, splits in self.tracks.items():
            self.assertEqual({k: len(v) for k, v in splits.items()},
                             {"train": 6144, "dev": 128, "test": 384, "unseen": 256, "domains": 256})
            tools = catalog(lang)
            self.assertEqual(len(tools), 60)
            self.assertEqual(set(tools), known | unseen | domains)
            self.assertFalse({"create_timer", "schedule_countdown", "set_alarm"} & tools.keys())
            self.assertEqual({len(t["parameters"]["required"]) for t in tools.values()}, {0, 1, 2, 3})
            for name, tool in tools.items():
                self.assertEqual(name, tool["name"])
                self.assertTrue(tool["description"])
                schema = tool["parameters"]
                self.assertEqual(schema["type"], "object")
                self.assertEqual(schema["required"], list(schema["properties"]))
                for spec in schema["properties"].values():
                    self.assertIn(spec["type"], {"integer", "boolean", "string"})
                    self.assertTrue(spec["description"])
            self.assertEqual({len(c.tools) for c in splits["train"]}, set(range(1, 33)))
            seen = set()
            for split, cases in splits.items():
                targets = {"unseen": unseen, "domains": domains}.get(split, known)
                self.assertEqual(sum(c.kind == "absent" for c in cases), round(0.2 * len(cases)))
                calls = set()
                for case in cases:
                    self.assertIsInstance(case, Case)
                    key = tuple(words(case.text))
                    self.assertNotIn(key, seen)
                    seen.add(key)
                    self.assertLessEqual(len(key), LENGTH)
                    self.assertNotIn("поставь таймер на пять минут", case.text)
                    self.assertNotIn("set a timer for five minutes", case.text)
                    names = {t["name"] for t in case.tools}
                    self.assertEqual(len(names), len(case.tools))
                    self.assertTrue(1 <= len(names) <= 32)
                    self.assertTrue(names <= known | targets)
                    for label in case.labels:
                        if "tool" in label:
                            self.assertIn(label["tool"], names & targets)
                        if label["status"] == "call":
                            calls.add(label["tool"])
                if split in ("train", "unseen", "domains"):
                    self.assertEqual(calls, targets)

    def test_absence_from_spoken_command(self):
        # Recover the action from the utterance independently of its no_call labels.
        for lang, splits in self.tracks.items():
            verbs = ("включи", "выключи") if lang == "ru" else ("turn on", "turn off", "switch on", "switch off")
            heads = {phrase.replace("@", verb): name
                     for name, _, ru, en in KNOWN + UNSEEN + DOMAINS
                     for phrase in (ru if lang == "ru" else en).split("|")
                     for verb in verbs}
            for cases in splits.values():
                for case in cases:
                    if case.kind == "absent":
                        matches = {name for head, name in heads.items()
                                   if any(chunk.endswith(head) for chunk in case.chunks[:2])}
                        self.assertEqual(len(matches), 1, case.text)
                        self.assertFalse(matches & {tool["name"] for tool in case.tools}, case.text)

    def test_prefix_values_and_transitions(self):
        types = {"integer": int, "boolean": bool, "string": str}
        for lang, splits in self.tracks.items():
            tools = catalog(lang)
            for cases in splits.values():
                for case in cases:
                    self.assertEqual(len(case.chunks), 3)
                    prefix = []
                    for chunk, label in zip(case.chunks, case.labels, strict=True):
                        self.assertTrue(words(chunk))
                        prefix.extend(words(chunk))
                        if label["status"] == "no_call":
                            self.assertEqual(label, {"status": "no_call"})
                            continue
                        params = tools[label["tool"]]["parameters"]["properties"]
                        args = label["arguments"]
                        self.assertTrue(args.keys() <= params.keys())
                        self.assertEqual(label["status"], "call" if args.keys() == params.keys() else "incomplete")
                        for key, value in args.items():
                            self.assertIs(type(value), types[params[key]["type"]])
                            if key == "room":
                                self.assertIn(ROOM_WORDS[lang][ROOMS.index(value)], " ".join(prefix))
                            elif isinstance(value, str):
                                self.assertIn(value, prefix)
                    _, draft, final = case.labels
                    if case.kind == "absent":
                        self.assertEqual(case.labels, ({"status": "no_call"},) * 3)
                    elif case.kind == "cancel":
                        self.assertEqual(draft["status"], "call")
                        self.assertEqual(final["status"], "no_call")
                    elif case.kind == "correct":
                        self.assertEqual(draft["status"], "call")
                        self.assertEqual(final["status"], "call")
                        self.assertEqual(draft["tool"], final["tool"])
                        self.assertNotEqual(draft["arguments"], final["arguments"])
                    else:
                        self.assertEqual(case.kind, "plain")
                        self.assertEqual(final["status"], "call")

    def test_duration_scales_and_switches(self):
        for lang, splits in self.tracks.items():
            number_names = ("одну две три четыре пять шесть семь восемь девять десять" if lang == "ru" else
                            "one two three four five six seven eight nine ten").split()
            modes, switches = set(), set()
            for case in splits["train"]:
                prefix = []
                for chunk, label in zip(case.chunks, case.labels, strict=True):
                    prefix.extend(words(chunk))
                    args = label.get("arguments", {})
                    if label.get("tool") == "set_light":
                        switches.add(args["on"])
                    for key in ("seconds", "minutes"):
                        if key not in args:
                            continue
                        idx = max(i for i, t in enumerate(prefix) if t.startswith(("minute", "минут", "second", "секунд")))
                        number = prefix[idx - 1]
                        spoken = int(number) if number.isdigit() else number_names.index(number) + 1
                        minutes = prefix[idx].startswith(("minute", "минут"))
                        scale = 60 if key == "seconds" and minutes else 1
                        self.assertEqual(args[key], spoken * scale)
                        modes.add((key, scale, number.isdigit()))
            self.assertEqual(switches, {True, False})
            self.assertEqual(modes, {(k, s, digit) for k, s in (("seconds", 1), ("seconds", 60), ("minutes", 1))
                                     for digit in (True, False)})


if __name__ == "__main__":
    unittest.main()
