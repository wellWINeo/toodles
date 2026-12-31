"""Integrity checks for the experiment 3 protocol, codecs and model paths."""
import unittest
from dataclasses import replace

import mlx.core as mx
import numpy as np

from toodles.codec3 import Batch, target, text_rows, token
from toodles.corpus3 import catalog, dataset
from toodles.data import words
from toodles.evaluate3 import measure, predict, renamed_prediction
from toodles.model3 import ARCHES, Dynamic
from toodles.probes3 import change, timer_probes, vary_size
from toodles.values3 import candidates


class DynamicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.splits = {lang: dataset(lang) for lang in ("ru", "en")}

    def test_roundtrip_every_prefix(self):
        for lang, parts in self.splits.items():
            for cases in parts.values():
                for c in cases:
                    for (tokens, tools, _), y in zip(text_rows([c], True), c.labels, strict=True):
                        target(tools, candidates(tokens, lang), y)

    def test_name_and_annotation_independence(self):
        cases = self.splits["en"]["unseen"][:25]
        renamed = change(cases, "rename", "en")
        for group in (renamed, [replace(c, labels=()) for c in cases]):
            a, b = [Batch(list(text_rows(g, True)), "en") for g in (cases, group)]
            for left, right in zip(a.inputs + a.banks, b.inputs + b.banks):
                np.testing.assert_array_equal(left, right)
        a = Batch(list(text_rows(cases)), "en")
        b = Batch(list(text_rows(renamed)), "en")
        labels = [c.labels[-1] for c in cases]
        expected = [renamed_prediction(c.tools, y) for c, y in zip(cases, labels)]
        self.assertEqual(b.decode(a.targets(labels)), expected)

    def test_soft_input_and_candidate_positions(self):
        tools = tuple(catalog("en").values())[:3]
        tokens = words("set a timer for five minutes")
        bank = np.stack([token(w) for w in tokens])
        mixed = bank.copy()
        mixed[4] = .7 * token("five") + .3 * token("nine")
        data = Batch([(tokens, tools, x) for x in (None, bank, mixed)], "en")
        features = data.banks[0][data.inputs[0]]
        np.testing.assert_array_equal(features[0], features[1])
        self.assertFalse(np.array_equal(features[0], features[2]))
        self.assertEqual(data.choices[0], data.choices[2])
        with self.assertRaises(ValueError):
            Batch([(tokens, tools, mixed[:-1])], "en")

    def test_catalog_interventions_and_fixed_pairs(self):
        for lang in self.splits:
            cases = self.splits[lang]["unseen"]
            for size in (1, 4, 8, 16, 32):
                for original, c in zip(cases, vary_size(lang, cases, size), strict=True):
                    self.assertEqual(len(c.tools), size)
                    self.assertEqual(original.text, c.text)
                    self.assertEqual(c.labels, original.labels)
                    names = {t["name"] for t in c.tools}
                    self.assertTrue(all(y["tool"] in names for y in c.labels if "tool" in y))
            calls = [c for c in cases if c.labels[-1]["status"] == "call"]
            for c in change(calls, "withdraw", lang):
                self.assertNotIn(c.labels[-1]["tool"], {t["name"] for t in c.tools})
            probes = timer_probes(lang)
            self.assertEqual(len({p.text for p in probes[:4]}), 1)
            for a, b in zip(probes[4::2], probes[5::2]):
                self.assertEqual(a.text, b.text)
                self.assertEqual(a.tools[0]["description"], b.tools[0]["description"])
                self.assertEqual(a.labels[-1]["arguments"]["v"], 60*b.labels[-1]["arguments"]["v"])

    def test_inference_never_uses_target_or_catalog_order(self):
        group = self.splits["ru"]["test"][:12]
        for arch in ARCHES:
            mx.random.seed(18)
            model = Dynamic(arch, 64)
            model.reject.bias = mx.full(model.reject.bias.shape, -1000.)
            batch = Batch(list(text_rows(group)), "ru")
            rev = Batch(list(text_rows(change(group, "order", "ru"))), "ru")
            preds = predict(model, batch)[0]
            self.assertEqual(preds, predict(model, rev)[0])
            self.assertTrue(all("tool" in p for p in preds))
            self.assertEqual(preds[:1], predict(model, Batch(list(text_rows(group[:1])), "ru"))[0])
            labels = batch.targets(c.labels[-1] for c in group)
            loss = model(model.prepare(*map(mx.array, batch.banks)),
                         *map(mx.array, batch.inputs), labels=mx.array(labels))
            self.assertTrue(np.isfinite(loss.item()))

    def test_denominators_including_abstentions(self):
        call = dict(status="call", tool="f", arguments={"n": 0})
        empty = dict(status="no_call")
        draft = dict(status="incomplete", tool="f", arguments={})
        m = measure([call, call, call, empty, empty], [call, draft, empty, call, draft])
        self.assertEqual((m["exact"], m["tool"], m["call_exact"], m["args"], m["fpr"]),
                         (.2, .4, 1/3, .5, .5))
        self.assertEqual((m["false_calls"], m["incomplete_neg"]), (1, 1))
        self.assertIsNone(measure([call], [empty])["args"])
