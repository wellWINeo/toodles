"""Contract checks for the second synthetic experiment."""

from collections import Counter
import unittest

import numpy as np

from toodles.corpus2 import HEADS, dataset
from toodles.data import Case, LANGUAGES, LENGTH, NONE, VALUES, arrays, result, vocabulary, words


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracks = {lang: dataset(lang) for lang in LANGUAGES}

    def test_sizes_reproducibility_and_normalized_prefixes(self):
        for lang, splits in self.tracks.items():
            self.assertEqual(dataset(lang), splits)
            self.assertEqual({k: len(v) for k, v in splits.items()},
                             {"train": 6144, "dev": 256, "test": 512, "transfer": 256})
            seen, labels = set(), {}
            for cases in splits.values():
                counts = Counter(case.kind for case in cases)
                blocks = len(cases) // 256
                self.assertEqual(counts, {"plain": 113 * blocks, "correct": 79 * blocks,
                                          "cancel": 36 * blocks, "other": 28 * blocks})
                for case in cases:
                    self.assertIsInstance(case, Case)
                    self.assertEqual(len(case.chunks), 3)
                    prefix = ()
                    for chunk, label in zip(case.chunks, case.labels, strict=True):
                        tokens = tuple(words(chunk))
                        self.assertTrue(tokens)
                        prefix += tokens
                        self.assertEqual(labels.setdefault(prefix, label), label, case.text)
                    self.assertLessEqual(len(prefix), LENGTH)
                    self.assertNotIn(prefix, seen)
                    seen.add(prefix)

    def test_transitions_and_excluded_meanings(self):
        protected = {(5, 1, 10), (300, 2, 10), (5, 1, 2)}
        for splits in self.tracks.values():
            for cases in splits.values():
                for case in cases:
                    initial, draft, final = case.labels
                    if case.kind == "other":
                        self.assertEqual(case.labels, (NONE,) * 3)
                        continue
                    self.assertEqual(result(initial)["status"], "incomplete")
                    self.assertEqual(initial[0], draft[0])
                    if case.kind != "plain":
                        self.assertEqual(result(draft)["status"], "call")
                    if case.kind == "cancel":
                        self.assertEqual(final, NONE)
                        continue
                    self.assertEqual(result(final)["status"], "call")
                    self.assertEqual(initial[0], final[0])
                    if case.kind == "plain":
                        self.assertEqual(draft, initial if final[0] == 3 else (final[0], final[1], 0, 0, 0))
                        continue
                    self.assertNotEqual(result(draft), result(final))
                    self.assertEqual(draft[4], final[4])
                    self.assertEqual(draft[2], final[2])
                    if draft[0] == 1:
                        self.assertNotIn((VALUES[draft[1]], draft[2], VALUES[final[1]]), protected)

    def test_holdout_is_on_phrases_and_not_unknown_tokens(self):
        for lang, splits in self.tracks.items():
            vocab = vocabulary(lang, splits["train"])
            held = {head for _, alternatives in HEADS[lang] for head in alternatives.split("|")}
            prior = {case.chunks[0] for split in ("train", "dev", "test") for case in splits[split]}
            self.assertFalse(any(stem.endswith(head) for head in held for stem in prior))
            for case in splits["transfer"]:
                self.assertNotIn(case.chunks[0], prior)
                self.assertFalse(set(words(case.text)).difference(vocab))
                if case.kind != "other":
                    self.assertTrue(case.chunks[0].endswith(tuple(held)))
            batch = arrays(splits["transfer"], vocab)
            np.testing.assert_array_equal(batch["y"], [case.labels for case in splits["transfer"]])
            np.testing.assert_array_equal(batch["ends"][:, -1],
                                          [len(words(case.text)) for case in splits["transfer"]])
            self.assertTrue(np.all(np.diff(batch["ends"], axis=1) > 0))


if __name__ == "__main__":
    unittest.main()
