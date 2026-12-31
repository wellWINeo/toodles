"""Streaming CTC and text inputs use the same word vocabulary."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from toodles.adapter import CTCWords, recording, text_matrix, validate
from toodles.data import LENGTH


EN = ["<blk>", "▁TU", "RN", "▁O", "F", "▁KIT", "CH", "EN"]
VOCAB = ["<pad>", "<unk>", "turn", "off", "kitchen"]
FRAMES = np.eye(len(EN), dtype=np.float32)[[0, 1, 1, 2, 3, 4, 0, 4, 5, 6, 7]]


class AdapterTests(unittest.TestCase):
    def test_text_normalization_and_unknowns(self):
        vocab = ["<pad>", "<unk>", "еще", "10", "seconds"]
        rows = text_matrix("Ещё 10 SECONDS, please!", vocab)
        self.assertEqual(rows.dtype, np.float32)
        np.testing.assert_array_equal(rows, np.eye(len(vocab))[[2, 3, 4, 1]])
        self.assertEqual(text_matrix("...", vocab).shape, (0, len(vocab)))

    def test_bpe_partial_word_is_replaced_and_repeats_span_packets(self):
        adapter = CTCWords(EN, 0, VOCAB, "en")
        start = 0
        for end, expected in [(1, ""), (2, "tu"), (3, "tu"), (5, "turn o"),
                              (7, "turn of"), (8, "turn off"), (9, "turn off kit"),
                              (11, "turn off kitchen")]:
            text, rows = adapter.push(FRAMES[start:end])
            self.assertEqual(text, expected)
            np.testing.assert_array_equal(rows, text_matrix(expected, VOCAB))
            start = end

    def test_every_packet_split_matches_whole_utterance(self):
        expected, matrix = CTCWords(EN, 0, VOCAB, "en").push(FRAMES)
        for split in range(len(FRAMES) + 1):
            with self.subTest(split=split):
                adapter = CTCWords(EN, 0, VOCAB, "en")
                adapter.push(FRAMES[:split])
                actual, rows = adapter.push(FRAMES[split:])
                self.assertEqual(actual, expected)
                np.testing.assert_array_equal(rows, matrix)

    def test_cyrillic_characters_spaces_and_nonzero_blank(self):
        tokens = list(" ЁЩСВЕТ") + ["<blank>"]
        vocab = ["<pad>", "<unk>", "еще", "свет"]
        adapter = CTCWords(tokens, len(tokens) - 1, vocab, "ru")
        eye = np.eye(len(tokens))
        prefix, partial = adapter.push(eye[[0, 1, 2]])
        self.assertEqual(prefix, "ещ")
        text, rows = adapter.push(eye[[2, 5, 0, 7, 0, 3, 4, 5, 6, 0]])
        self.assertEqual(text, "еще свет")
        np.testing.assert_array_equal(rows, text_matrix("Ещё свет", vocab))
        np.testing.assert_array_equal(partial, np.eye(len(vocab))[[1]])

    def test_soft_bpe_excludes_blank_and_incompatible_continuations(self):
        tokens = ["<blk>", "▁ON", "▁OFF", "OFF", "▁UNKNOWN"]
        adapter = CTCWords(tokens, 0, ["<pad>", "<unk>", "on", "off"], "en")
        adapter.push(np.array([[.1, .4, .2, .2, .1]]))
        text, rows = adapter.push(np.array([[0, 1, 0, 0, 0]]))
        self.assertEqual(text, "on")
        np.testing.assert_allclose(rows, [[0, 1/7, 4/7, 2/7]])

    def test_soft_cyrillic_combines_letter_alternatives_and_unknowns(self):
        tokens = ["<blank>", "д", "т", "а", "о"]
        adapter = CTCWords(tokens, 0, ["<pad>", "<unk>", "да", "та"], "ru")
        text, rows = adapter.push(np.array([[0, .6, .4, 0, 0], [0, 0, 0, .75, .25]]))
        self.assertEqual(text, "да")
        np.testing.assert_allclose(rows, [[0, .25, .45, .30]])

    def test_language_and_blank_index(self):
        for lang, blank in [("de", 0), ("en", -1), ("ru", len(EN))]:
            with self.subTest(lang=lang, blank=blank), self.assertRaises(ValueError):
                CTCWords(EN, blank, VOCAB, lang)

    def test_invalid_packet_cannot_change_state(self):
        adapter = CTCWords(EN, 0, VOCAB, "en")
        for bad in (FRAMES[0], FRAMES[:1, :-1], FRAMES[None], FRAMES[:1] * .5):
            with self.assertRaises(ValueError):
                adapter.push(bad)
        for invalid in [np.nan, np.inf, -.1]:
            bad = FRAMES[1:3].copy()
            bad[1, :2] = invalid, 1.1
            with self.assertRaises(ValueError):
                adapter.push(bad)
        self.assertEqual(adapter.push(FRAMES[:1])[0], "")

    def test_word_probability_validation_and_length_bound(self):
        validate(np.empty((0, 2)), 2)
        validate(np.tile([.1, .9], (LENGTH, 1)), 2)
        for bad in ([1, 0], [[1]], [[.2, .3]], [[-.1, 1.1]], [[np.inf, 0]],
                    [[0, np.nan]], [[0, 1]] * (LENGTH + 1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate(np.asarray(bad), 2)

    def test_recording_packet_ends_and_clock_units(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.npz"
            for clock in ({"available_s": [.2, .5, .5]}, {"delivered_ms": [200, 500, 500]}):
                np.savez(path, tokens=EN, blank=0, probs=FRAMES, ends=[2, 8, 11], **clock)
                packets = list(recording(path, VOCAB, "en"))
                self.assertEqual([(t, text) for t, text, _ in packets],
                                 [(.2, "tu"), (.5, "turn off"), (.5, "turn off kitchen")])
                for _, text, rows in packets:
                    np.testing.assert_array_equal(rows, text_matrix(text, VOCAB))

    def test_recording_rejects_bad_boundaries(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.npz"
            for ends, times in [
                ([], []), ([2, 10], [0, 1]), ([4, 4, 11], [0, 1, 2]),
                ([0, 11], [0, 1]), ([-1, 11], [0, 1]), ([2., 11.], [0, 1]),
                (np.array([9, 3, 11], dtype=np.uint32), [0, 1, 2]),
                (11, [1]), ([[2], [11]], [0, 1]), ([2, 11], [[0], [1]]),
                ([2, 11], [1, 0]), ([2, 11], [1]), ([2, 11], [-1, 1]),
                ([2, 11], [0, np.inf]), ([11], [np.nan]), ([11], ["1"]),
            ]:
                np.savez(path, tokens=EN, blank=0, probs=FRAMES, ends=ends, available_s=times)
                with self.subTest(ends=ends, times=times), self.assertRaises(ValueError):
                    next(recording(path, VOCAB, "en"))
