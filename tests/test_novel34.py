"""Integrity and isolation of the sealed experiment 34 benchmark."""
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import unittest

from benchmarks import novel34
from benchmarks.tact10 import fingerprint
from toodles import corpus2, corpus3, corpus5, data, holdout4, real4
from toodles.codec3 import Batch
from toodles.infer3 import validate_tools


FROZEN = {
    "ru": "a7d002b814f77f2c29c356920d8daa231a70725f2cfb96a6b02295770e4fa2e5",
    "en": "d2cc671a5d4e69f53d8f7a9a7c310ba1099b0d504934c1054d421ebca8e6ce3c"
}


def menu(row):
    return tuple(tool["name"] for tool in row["tools"])


def string_values(rows):
    return {value for row in rows for value in row["expected"].get("arguments", {}).values()
            if isinstance(value, str)}


class SealedDataTests(unittest.TestCase):
    def test_fingerprints_and_gold_arguments(self):
        for lang in data.LANGUAGES:
            rows = novel34.cases(lang)
            self.assertEqual(fingerprint(rows), FROZEN[lang])
            self.assertEqual(len(rows), 352)
            self.assertEqual(len({r["id"] for r in rows}), len(rows))
            self.assertEqual(len({corpus5.key(r["text"]) for r in rows}), 224)
            bank = novel34.catalog(lang)
            validate_tools(bank)
            self.assertEqual(Counter(len(t["parameters"]["required"]) for t in bank),
                             {0: 4, 1: 8, 2: 4})
            schemas = Counter(tuple(v["type"] for v in t["parameters"]["properties"].values())
                              for t in bank)
            self.assertEqual(schemas, {(): 4, ("string",): 4, ("integer",): 4,
                                       ("string", "integer"): 2, ("string", "boolean"): 2})
            for tool in bank:
                target = [r for r in rows if r["target"] == tool["name"]]
                self.assertEqual(Counter(r["group"] for r in target),
                                 dict(call=8, missing=8, near=4, cancel=1, negated=1))
                calls = [r for r in target if r["group"] == "call"]
                for key, schema in tool["parameters"]["properties"].items():
                    values = [r["expected"]["arguments"][key] for r in calls]
                    if schema["type"] == "boolean":
                        self.assertEqual(Counter(values), {True: 4, False: 4})
                        continue
                    self.assertEqual(len(set(values)), 8)
                    for value, row in zip(values, calls, strict=True):
                        tokens = data.words(row["text"])
                        if schema["type"] == "integer":
                            self.assertEqual([int(w) for w in tokens if w.isdecimal()], [value])
                        else:
                            self.assertEqual(tokens.count(value), 1)
            for r in rows:
                validate_tools(r["tools"])
                self.assertTrue(0 < len(data.words(r["text"])) <= 20)
                if r["group"] == "call":
                    self.assertEqual(r["expected"]["tool"], r["target"])
                else:
                    self.assertEqual(r["expected"], {"status": "no_call"})
            batch = Batch([(data.words(r["text"]), r["tools"], None) for r in rows], lang)
            labels = [r["expected"] for r in rows]
            self.assertEqual(batch.decode(batch.targets(labels)), labels)

    def test_only_one_changed_slot_and_no_menu_imbalance(self):
        for lang in data.LANGUAGES:
            rows = novel34.cases(lang)
            bank = [t["name"] for t in novel34.catalog(lang)]
            for r in rows:
                names = menu(r)
                self.assertEqual(len(names), 10)
                self.assertIn(bank[bank.index(r["target"]) ^ 1], names)
                self.assertEqual(r["target"] in names, r["group"] != "missing")
            yes, no = ([r for r in rows if r["group"] == g] for g in ("call", "missing"))
            counts = Counter(map(menu, yes))
            self.assertEqual(len(counts), 64)
            self.assertEqual(set(counts.values()), {2})
            self.assertEqual(counts, Counter(map(menu, no)))
            self.assertEqual(set(counts), {menu(r) for r in rows})
            slots = Counter()
            for a, b in zip(yes, no, strict=True):
                self.assertEqual(a["text"], b["text"])
                self.assertEqual(a["target"], b["target"])
                self.assertEqual(a["id"].rsplit("-", 1)[0], b["id"].rsplit("-", 1)[0])
                diff = [x for x, y in zip(menu(a), menu(b), strict=True) if x != y]
                self.assertEqual(diff, [a["target"]])
                slots[menu(a).index(a["target"])] += 1
            self.assertEqual(set(slots), set(range(10)))
            self.assertEqual(Counter(slots.values()), {12: 8, 16: 2})

    def test_parallel_localizations(self):
        for ru, en in zip(novel34.cases("ru"), novel34.cases("en"), strict=True):
            for key in ("id", "group", "target"):
                self.assertEqual(ru[key], en[key])
            self.assertEqual(menu(ru), menu(en))
            left, right = (r["expected"].get("arguments", {}) for r in (ru, en))
            self.assertEqual(left.keys(), right.keys())
            for key, value in left.items():
                self.assertIs(type(value), type(right[key]))
                if type(value) is not str:
                    self.assertEqual(value, right[key])
                else:
                    self.assertIn(value, data.words(ru["text"]))
                    self.assertIn(right[key], data.words(en["text"]))

    def assert_disjoint(self, lang, old_tools, old_texts):
        names = {t["name"] for t in novel34.catalog(lang)}
        descriptions = {corpus5.key(t["description"]) for t in novel34.catalog(lang)}
        texts = {corpus5.key(r["text"]) for r in novel34.cases(lang)}
        self.assertFalse(names & (set(data.TOOLS) | {t["name"] for t in old_tools}))
        self.assertFalse(descriptions & {corpus5.key(t["description"]) for t in old_tools})
        self.assertFalse(texts & old_texts)

    def test_prior_sets_and_examples(self):
        exp7 = json.loads(Path("results/exp7/catalog.json").read_text())["languages"]
        for lang in data.LANGUAGES:
            tools = [*corpus3.catalog(lang).values(), *real4.catalog(lang).values()]
            for bank in exp7[lang]["catalogs"].values():
                tools.extend(bank)
            texts = {corpus5.key(r["text"]) for r in exp7[lang]["rows"]}
            for old in (data.dataset, corpus2.dataset, corpus3.dataset, holdout4.samples):
                for split in old(lang).values():
                    for c in split:
                        tools.extend(getattr(c, "tools", ()))
                        texts.add(corpus5.key(c.text))
            names = string_values(novel34.cases(lang))
            for version in (8, *range(10, 34)):
                module = import_module(f"benchmarks.novel{version}")
                tools.extend(module.catalog(lang))
                previous = module.cases(lang)
                self.assertFalse(names & string_values(previous))
                texts.update(corpus5.key(r["text"]) for r in previous)
                if version >= 11:
                    continue
                examples = json.loads(Path(f"benchmarks/support{version}.json").read_text())[lang]
                texts.update(corpus5.key(text) for item in examples.values()
                             for group in item.values() for text in group)
            self.assert_disjoint(lang, tools, texts)

    @unittest.skipUnless((real4.ROOT / "groups.jsonl").exists(), "Requires local MASSIVE audit")
    def test_training_including_prefixes_and_protected_splits(self):
        for lang in data.LANGUAGES:
            training, protected = corpus5.training(lang)
            tools, texts = [], set(protected)
            for group in training.values():
                for c in group:
                    tools.extend(c.tools)
                    texts.update(corpus5.key(" ".join(c.chunks[:i+1])) for i in range(len(c.chunks)))
            self.assert_disjoint(lang, tools, texts)

    @unittest.skipUnless(Path(".local/tact8/src/eval_sets").exists(), "Requires local TACT evaluation files")
    def test_public_tact_evaluation_sets(self):
        tools, texts = [], set()
        for path in Path(".local/tact8/src/eval_sets").glob("*.jsonl"):
            for line in path.read_text().splitlines():
                row = json.loads(line)
                tools.extend(row["functions"])
                texts.update(corpus5.key(q["request"]) for q in row["requests"])
        self.assertTrue(tools and texts)
        self.assert_disjoint("en", tools, texts)

    @unittest.skipUnless(Path("results/exp34/tact-en.json").exists(), "Requires local TACT predictions")
    def test_tact_results_match_the_frozen_inputs(self):
        from benchmarks.compare8 import assess, metrics, percentiles
        from benchmarks.report9 import both_correct
        run = json.loads(Path("results/exp34/tact-en.json").read_text())
        self.assertEqual(run["input_hash"], FROZEN["en"])
        inputs = {r["id"]: r for r in novel34.cases("en")}
        predictions = run["results"]
        self.assertCountEqual([row["id"] for row in predictions], list(inputs))
        for row in predictions:
            reference = inputs[row["id"]]
            self.assertEqual(row["target"], reference["target"])
            self.assertEqual(row["group"], reference["group"])
            for key, value in assess(reference, row["prediction"]).items():
                self.assertEqual(row[key], value)
        expected = dict(**metrics(predictions), both=both_correct(predictions),
                        query_ms=percentiles([r["ms"] for r in predictions]))
        self.assertEqual(run["summary"], expected)
