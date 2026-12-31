"""E41 pointer math, contract, and replay checks. No Metal required."""
from hashlib import sha256
import unittest
from unittest.mock import patch

import numpy as np

from benchmarks import span41 as s


class Span41Tests(unittest.TestCase):
    def test_mask_and_gradient(self):
        rng = np.random.default_rng(42)
        w = rng.normal(size=(5, 3))
        x = rng.integers(5, size=(2, s.WIDTH + 1, 2))
        n = np.array([3, s.WIDTH + 1])
        a = np.array([1, 1])
        b = np.array([1, s.WIDTH])
        p = s.distribution(w, x, n)
        np.testing.assert_allclose(p.sum((1, 2)), 1)
        for k, i, j in np.ndindex(p.shape):
            valid = i <= j < n[k] and j - i < s.WIDTH
            self.assertEqual(p[k, i, j] > 0, valid)

        def loss(weights):
            return -np.log(s.distribution(weights, x, n)[[0, 1], a, b]).mean()

        finite = np.zeros_like(w)
        for index in np.ndindex(w.shape):
            dw = np.zeros_like(w)
            dw[index] = 1e-5
            finite[index] = (loss(w + dw) - loss(w - dw)) / 2e-5
        np.testing.assert_allclose(s.gradient(w, x, n, a, b), finite, atol=1e-8)

    def test_unique_annotation(self):
        self.assertEqual(s.label({"annot_utt": "find [title : bad news]"},
                                 ["find", "bad", "news"]), ("title", 1, 2))
        for annotation, words in [
            ("[title : news] news", ["news", "news"]),
            ("[title : news]", ["news"]),
            ("find [title : news] [date : today]", ["find", "news", "today"]),
        ]:
            self.assertIsNone(s.label({"annot_utt": annotation}, words))

    def test_policy_contract(self):
        p = s.Pointer("en")
        props = {"x": dict(type="string", description="title")}
        tools = [dict(name="op", description="find a book", parameters=dict(properties=props))]
        call = dict(status="call", tool="op", arguments={"x": "little"})
        text = "find little women"
        with patch.object(p, "locate", return_value=(1, 2, 0.9)):
            for status in ("no_call", "incomplete"):
                pred = dict(status=status)
                self.assertIs(p.refine(pred, tools, text), pred)
            self.assertEqual(p.refine(call, tools, text, "schema")["arguments"]["x"], "little women")
            self.assertIs(p.refine(call, tools, "find little books", "schema"), call)
            self.assertIs(p.refine(call, tools, "find another title", "guard"), call)
            self.assertEqual(call["arguments"], {"x": "little"})
            props["b"] = dict(type="boolean")
            call["arguments"]["b"] = False
            self.assertIs(p.refine(call, tools, text, "schema"), call)
            self.assertIs(p.refine(call, tools, text, "guard")["arguments"]["b"], False)
        with patch.object(p, "locate", return_value=(1, 2, 0.4)):
            self.assertIs(p.refine(call, tools, text, "guard"), call)

    def test_artifacts_and_public_replay(self):
        manifest = s.read(s.OUT / "training.json")
        summary = s.read(s.OUT / "summary.json")
        for lang in s.LANGS:
            raw = (s.OUT / f"{lang}.npz").read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), manifest[lang]["sha256"])
            self.assertEqual(len(raw), manifest[lang]["bytes"])
            self.assertEqual(s.Pointer(lang).weights.size, manifest[lang]["weights"])
            for panel in ("validation", "regression"):
                self.assertEqual(s.evaluate(panel, lang), summary[lang][panel])

    @unittest.skipUnless((s.ROOT / ".local/audit/massive-1.1.tar.gz").exists(), "Needs MASSIVE 1.1")
    def test_transfer_splits_and_saved_routing(self):
        manifest = s.read(s.OUT / "training.json")
        summary = s.read(s.OUT / "summary.json")
        data = s.splits()
        for lang in s.LANGS:
            seen = set()
            for split, batch in data.items():
                self.assertEqual(s.fingerprint(batch[lang]), manifest[lang]["split_sha256"][split])
                for _, intent, ts, _, _ in batch[lang]:
                    self.assertNotIn(tuple(ts), seen)
                    seen.add(tuple(ts))
                    self.assertEqual(intent in s.TASKS, split == "test")
            self.assertEqual(s.evaluate("natural", lang), summary[lang]["natural"])
            archive = summary[lang]["transfer"]
            decisions = [dict(base=r["base"], v39=r.get("v39", r["base"])) for r in archive["outputs"]]
            with patch.object(s, "baseline", return_value=decisions):
                self.assertEqual(s.evaluate("transfer", lang), archive)
