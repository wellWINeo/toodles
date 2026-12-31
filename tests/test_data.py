"""Protocol checks for both closed-schema language tracks."""

import unittest
from dataclasses import replace

import numpy as np

from toodles.data import NONE, VALUES, arrays, collapse, dataset, result, vocabulary, words


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracks = {lang: dataset(lang) for lang in ("ru", "en")}

    def test_splits_are_disjoint_and_prefix_labels_are_consistent(self):
        sizes = {"train": 4096, "dev": 256, "test": 512, "pairs": 3}
        for lang, splits in self.tracks.items():
            self.assertEqual({k: len(v) for k, v in splits.items()}, sizes)
            seen, labels = set(), {}
            for cases in splits.values():
                for case in cases:
                    full = tuple(words(case.text))
                    self.assertNotIn(full, seen, (lang, case.text))
                    seen.add(full)
                    self.assertEqual(len(case.labels), 3)
                    prefix = ()
                    for chunk, label in zip(case.chunks, case.labels, strict=True):
                        tokens = tuple(words(chunk))
                        self.assertTrue(tokens)
                        prefix += tokens
                        self.assertEqual(labels.setdefault(prefix, label), label, prefix)

    def test_held_out_timer_corrections(self):
        def transition(case):
            _, before, after = case.labels
            return VALUES[before[1]], before[2], VALUES[after[1]]

        protected = {(5, 1, 10), (300, 2, 10), (5, 1, 2)}
        for splits in self.tracks.values():
            pairs = splits["pairs"]
            self.assertEqual({transition(c) for c in pairs}, protected)
            self.assertEqual(pairs[0].chunks[-1], pairs[1].chunks[-1])
            for case, seconds in zip(pairs, (600, 10, 120), strict=True):
                initial, draft, corrected = map(result, case.labels)
                self.assertEqual(initial["status"], "incomplete")
                self.assertEqual(draft["arguments"], {"seconds": 300})
                self.assertEqual(corrected, {"tool": "set_timer", "status": "call",
                                             "arguments": {"seconds": seconds}})
            for part in ("train", "dev", "test"):
                for case in splits[part]:
                    if case.labels[1][0] == 1:
                        self.assertNotIn(transition(case), protected, case.text)

    def test_cancellations_noncommands_and_light_corrections(self):
        for lang, splits in self.tracks.items():
            cases = splits["test"]
            self.assertEqual({c.kind for c in cases}, {"plain", "correct", "cancel", "other"})
            switches = set()
            for case in cases:
                first, draft, last = map(result, case.labels)
                if case.kind == "other":
                    self.assertEqual(case.labels, (NONE, NONE, NONE))
                    continue
                self.assertEqual(first["status"], "incomplete")
                if case.kind == "cancel":
                    self.assertEqual(draft["status"], "call")
                    self.assertEqual(last, {"status": "no_call"})
                    continue
                self.assertEqual(last["status"], "call")
                if case.kind == "correct":
                    self.assertEqual(draft["tool"], last["tool"])
                    self.assertNotEqual(draft["arguments"], last["arguments"])
                    if last["tool"] == "set_light":
                        positive = {"включи", "зажги"} if lang == "ru" else {"on"}
                        power = bool(positive.intersection(words(case.chunks[0])))
                        switches.add(power)
                        self.assertIs(draft["arguments"]["on"], power)
                        self.assertIs(last["arguments"]["on"], power)
            self.assertEqual(switches, {True, False})

    def test_normalization_and_missing_or_invalid_fields(self):
        self.assertEqual(result(NONE), {"status": "no_call"})
        self.assertEqual(result((1, 3, 0, 0, 0))["status"], "incomplete")
        self.assertEqual(result((2, 10, 0, 0, 0))["arguments"], {"percent": 100})
        self.assertEqual(result((2, 11, 0, 0, 0)), {"status": "invalid"})
        self.assertEqual(result((3, 0, 0, 1, 2)), {
            "status": "call", "tool": "set_light", "arguments": {"room": "kitchen", "on": False}
        })

    def test_word_ctc_preserves_boundaries_and_hard_control(self):
        for lang, splits in self.tracks.items():
            vocab = vocabulary(lang, splits["train"])
            cases = splits["test"][:32] + splits["pairs"]
            batch = arrays(cases, vocab)
            ends = np.cumsum([[len(words(s)) for s in c.chunks] for c in cases], axis=1)
            np.testing.assert_array_equal(batch["ends"], ends)
            np.testing.assert_array_equal(batch["y"], [c.labels for c in cases])
            for row, case in enumerate(cases):
                count = ends[row, -1]
                tokens = batch["text"][row, :count].argmax(-1)
                self.assertEqual([vocab[i] for i in tokens], words(case.text))
                soft = batch["ctc"][row, :count]
                np.testing.assert_allclose(soft.sum(-1), 1, atol=1e-6)
                np.testing.assert_array_equal(batch["hard"][row, :count],
                                              np.eye(len(vocab))[soft.argmax(-1)])
            self.assertTrue(np.any((batch["ctc"] > 0) & (batch["ctc"] < 1)))

    def test_ctc_input_is_independent_of_labels_and_future_words(self):
        for lang, splits in self.tracks.items():
            vocab = vocabulary(lang, splits["train"])
            case, _, alternate = splits["pairs"]
            base = arrays([case], vocab)
            relabeled = arrays([replace(case, labels=(NONE,) * 3, kind="other")], vocab)
            self.assertFalse(np.array_equal(base["y"], relabeled["y"]))
            for key in ("text", "hard", "ctc", "ends"):
                np.testing.assert_array_equal(base[key], relabeled[key])
            changed = arrays([alternate], vocab)
            boundary = base["ends"][0, 1]
            np.testing.assert_array_equal(base["ctc"][0, :boundary], changed["ctc"][0, :boundary])
            self.assertFalse(np.array_equal(base["ctc"], changed["ctc"]))

    def test_collapse_keeps_first_posterior_and_blank_separated_repeat(self):
        frames = np.array([[0.1, 0.6, 0.3], [0, 1, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
        expected = [[0, 2/3, 1/3], [0, 1, 0], [0, 0, 1]]
        np.testing.assert_allclose(collapse(frames), expected)
        np.testing.assert_allclose(collapse(frames[:1]), expected[:1])
