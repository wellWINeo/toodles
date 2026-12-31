"""Integrity checks only. No model or learned parameters are used here."""
from collections import Counter, defaultdict
import unittest

from toodles.codec3 import Batch, signature, text_rows
from toodles.corpus3 import KNOWN, catalog, dataset
from toodles.data import LANGUAGES, LENGTH, words
from toodles.holdout4 import samples


class HoldoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracks = {lang: samples(lang) for lang in LANGUAGES}

    def test_isolation_and_coverage(self):
        familiar = {row[0] for row in KNOWN}
        for lang, splits in self.tracks.items():
            self.assertEqual(set(splits), {"calibration", "challenge", "blind"})
            self.assertEqual(samples(lang), splits)
            old = catalog(lang)
            seen_names = set(old)
            seen_texts = {tuple(words(c.text)) for part in dataset(lang).values() for c in part}
            for cases in splits.values():
                positives = [c for c in cases if c.labels[-1]["status"] == "call"]
                self.assertEqual(Counter(c.kind for c in cases),
                                 {"plain": 96, "correct": 24, "absent": 120, "cancel": 20, "negated": 20})
                self.assertEqual(Counter(len(c.tools) for c in cases), {4: 70, 8: 70, 16: 70, 32: 70})
                targets = Counter(c.labels[-1]["tool"] for c in positives)
                self.assertEqual(len(targets), 10)
                self.assertEqual(set(targets.values()), {12})
                self.assertTrue(seen_names.isdisjoint(targets))
                seen_names.update(targets)
                self.assertEqual({len(c.labels[-1]["arguments"]) for c in positives}, {0, 1, 2, 3})
                self.assertEqual({type(v) for c in positives for v in c.labels[-1]["arguments"].values()},
                                 {bool, int, str})
                self.assertEqual({v for c in positives for v in c.labels[-1]["arguments"].values()
                                  if type(v) is bool}, {True, False})
                descriptions = defaultdict(set)
                for case in cases:
                    names = {t["name"] for t in case.tools}
                    self.assertEqual(len(names), len(case.tools))
                    self.assertTrue(names <= familiar | targets.keys())
                    self.assertTrue(names & familiar)
                    self.assertGreaterEqual(len(names & targets.keys()), 2)
                    self.assertEqual(len({signature(t) for t in case.tools}), len(case.tools))
                    for tool in case.tools:
                        if tool["name"] in familiar:
                            self.assertEqual(tool, old[tool["name"]])
                        else:
                            descriptions[tool["name"]].add(tool["description"])
                    if case.kind != "absent":
                        text = tuple(words(case.text))
                        self.assertNotIn(text, seen_texts)
                        self.assertLessEqual(len(text), LENGTH)
                        seen_texts.add(text)
                self.assertEqual({len(v) for v in descriptions.values()}, {2})

    def test_paired_withdrawal_changes_only_the_target(self):
        for splits in self.tracks.values():
            for cases in splits.values():
                present = [c for c in cases if c.labels[-1]["status"] == "call"]
                absent = [c for c in cases if c.kind == "absent"]
                novel = {c.labels[-1]["tool"] for c in present}
                slots = defaultdict(set)
                for pos, neg in zip(present, absent, strict=True):
                    self.assertEqual(pos.chunks, neg.chunks)
                    self.assertEqual(neg.labels, ({"status": "no_call"},) * 3)
                    name = pos.labels[-1]["tool"]
                    idx = next(i for i, t in enumerate(pos.tools) if t["name"] == name)
                    slots[name].add(idx)
                    self.assertNotIn(name, {t["name"] for t in neg.tools})
                    self.assertIn(neg.tools[idx]["name"], novel)
                    differences = [i for i, (a, b) in enumerate(zip(pos.tools, neg.tools, strict=True)) if a != b]
                    self.assertEqual(differences, [idx])
                    self.assertTrue({t["name"] for j, t in enumerate(pos.tools) if j != idx} & novel)
                self.assertTrue(all(len(indices) > 1 for indices in slots.values()))

    def test_causal_prefixes_types_and_transitions(self):
        for lang, splits in self.tracks.items():
            for cases in splits.values():
                rows = list(text_rows(cases, drafts=True))
                labels = [label for case in cases for label in case.labels]
                batch = Batch(rows, lang)
                self.assertEqual(batch.decode(batch.targets(labels)), labels)
                prefixes = {}
                for i, case in enumerate(cases):
                    self.assertEqual(len(case.chunks), 3)
                    tools = {t["name"]: t["parameters"]["properties"] for t in case.tools}
                    prefix = []
                    for j, (chunk, label) in enumerate(zip(case.chunks, case.labels, strict=True)):
                        self.assertTrue(words(chunk))
                        prefix.extend(words(chunk))
                        self.assertEqual(rows[3 * i + j][0], prefix)
                        if label["status"] == "no_call":
                            self.assertEqual(label, {"status": "no_call"})
                            continue
                        self.assertEqual(prefixes.setdefault(tuple(prefix), label), label)
                        schema = tools[label["tool"]]
                        args = label["arguments"]
                        self.assertTrue(args.keys() <= schema.keys())
                        self.assertEqual(label["status"], "call" if schema.keys() == args.keys() else "incomplete")
                        for key, value in args.items():
                            kind = schema[key]["type"]
                            self.assertIs(type(value), {"string": str, "integer": int, "boolean": bool}[kind])
                            if kind == "string" and key != "room":
                                self.assertIn(value, prefix)
                    first, draft, final = case.labels
                    if case.kind in ("absent", "negated"):
                        self.assertEqual(case.labels, ({"status": "no_call"},) * 3)
                    elif case.kind == "cancel":
                        self.assertEqual(draft["status"], "call")
                        self.assertEqual(final, {"status": "no_call"})
                    elif case.kind == "correct":
                        self.assertEqual(draft["status"], "call")
                        self.assertEqual(final["status"], "call")
                        self.assertEqual(draft["tool"], final["tool"])
                        self.assertEqual(sum(v != final["arguments"][k] for k, v in draft["arguments"].items()), 1)
                    else:
                        self.assertEqual(final["status"], "call")
                        for earlier in (first, draft):
                            self.assertTrue(earlier.get("arguments", {}).items() <= final["arguments"].items())

    def test_translations_preserve_tools_and_scalar_values(self):
        for part, russian in self.tracks["ru"].items():
            for a, b in zip(russian, self.tracks["en"][part], strict=True):
                self.assertEqual(a.kind, b.kind)
                self.assertEqual([t["name"] for t in a.tools], [t["name"] for t in b.tools])
                for x, y in zip(a.labels, b.labels, strict=True):
                    self.assertEqual(x["status"], y["status"])
                    self.assertEqual(x.get("tool"), y.get("tool"))
                    self.assertEqual(x.get("arguments", {}).keys(), y.get("arguments", {}).keys())
                    for key, value in x.get("arguments", {}).items():
                        if not isinstance(value, str) or key == "room":
                            self.assertEqual(value, y["arguments"][key])


if __name__ == "__main__":
    unittest.main()
