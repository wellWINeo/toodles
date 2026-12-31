import unittest

from toodles.augment4 import extra
from toodles.codec3 import Batch, text_rows
from toodles.data import words
from toodles.values3 import candidates


class SingleSchemaAugmentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = {lang: extra(lang) for lang in ("ru", "en")}

    def test_seed_size_and_input_validation(self):
        for lang, cases in self.samples.items():
            self.assertEqual(len(cases), 4096)
            self.assertEqual(len({tuple(words(c.text)) for c in cases}), len(cases))
            self.assertEqual(extra(lang, 20, 146), cases[:20])
            self.assertNotEqual(extra(lang, 20, 147), cases[:20])
            self.assertEqual(extra(lang, 0), [])
        for lang, n in (("de", 10), ("en", -1), ("ru", 1.5)):
            with self.assertRaises(ValueError):
                extra(lang, n)

    def test_every_revision_round_trips_with_observed_tokens(self):
        for lang, cases in self.samples.items():
            batch = Batch(list(text_rows(cases, drafts=True)), lang)
            labels = [label for case in cases for label in case.labels]
            targets = batch.targets(labels)
            self.assertEqual(targets.shape, (3 * len(cases), 4))
            self.assertEqual(batch.decode(targets), labels)
            self.assertIn("incomplete", {y["status"] for y in labels})

    def test_schema_variation_and_corrections(self):
        for lang, cases in self.samples.items():
            orders, descriptions, changed = {}, {}, set()
            cancels = 0
            for case in cases:
                tool, = case.tools
                self.assertEqual(len(case.chunks), 3)
                self.assertTrue(all(words(chunk) for chunk in case.chunks))
                props = tool["parameters"]["properties"]
                orders.setdefault(tool["name"], set()).add(tuple(props))
                for key, prop in props.items():
                    descriptions.setdefault(key, set()).add(prop["description"])
                early, before, final = case.labels
                for label in (early, before):
                    if label["status"] != "no_call":
                        self.assertEqual(label["tool"], tool["name"])
                if case.kind == "cancel":
                    cancels += 1
                    self.assertEqual(before["status"], "call")
                    self.assertEqual(final, {"status": "no_call"})
                    continue
                self.assertEqual(final["status"], "call")
                args = final["arguments"]
                self.assertEqual(args.keys(), props.keys())
                if case.kind == "correct":
                    self.assertEqual(before["status"], "call")
                    key, = [k for k in props if before["arguments"][k] != args[k]]
                    changed.add(key)
                    revised = candidates(words(case.chunks[-1]), lang)
                    self.assertIn((type(args[key]), args[key]), {(type(v), v) for _, _, v in revised})
            self.assertLess(0, cancels)
            self.assertLess(cancels, len(cases) // 10)
            self.assertEqual({len(k) for group in orders.values() for k in group}, {0, 1, 2, 3})
            self.assertTrue(all(len(v) > 1 for v in descriptions.values()))
            self.assertTrue(all(len(v) > 1 for v in orders.values() if len(next(iter(v))) > 1))
            self.assertTrue({"old", "new", "source", "destination", "seconds", "channel",
                             "room", "on", "opened", "percent"} <= changed)

    def test_roles_and_units_match_the_spoken_values(self):
        for lang, cases in self.samples.items():
            ru = lang == "ru"
            enable = {"включи", "зажги", "открой"} if ru else {"on", "open"}
            disable = {"выключи", "отключи", "погаси", "закрой"} if ru else {"off", "close", "shut"}
            time_forms, switches, directions = set(), set(), set()
            for case in cases:
                for end, label in enumerate(case.labels, 1):
                    args = label.get("arguments", {})
                    text = " ".join(case.chunks[:end])
                    # In this correction phrase neither "on" nor "second"
                    # describes a device state or duration.
                    tokens = words(text.replace("on second thought", ""))
                    for key in ("on", "opened"):
                        if key in args:
                            last = next(w for w in reversed(tokens) if w in enable | disable)
                            self.assertIs(args[key], last in enable, tokens)
                            switches.add((key, args[key]))
                    if "seconds" in args:
                        choices = candidates(tokens, lang)
                        idx = max(i for i, token in enumerate(tokens)
                                  if token.startswith(("минут", "секунд") if ru else ("minute", "second")))
                        pos, value = max((i, n) for i, op, n in choices if i < idx and op == "number")
                        minutes = tokens[idx].startswith("минут" if ru else "minute")
                        time_forms.add((minutes, tokens[pos].isdigit()))
                        self.assertEqual(args["seconds"], value * (60 if minutes else 1), tokens)
                    if "source" in args and "destination" in args:
                        source = tokens.index(args["source"])
                        destination = tokens.index(args["destination"])
                        self.assertIn(tokens[source - 2], {"из", "from"})
                        self.assertIn(tokens[destination - 2], {"в", "into", "to"})
                        directions.add(source < destination)
            self.assertEqual(len(time_forms), 4)
            self.assertEqual(len(switches), 4)
            self.assertEqual(len(directions), 2)


if __name__ == "__main__":
    unittest.main()
