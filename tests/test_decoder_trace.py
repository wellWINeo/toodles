"""Check diagnostic projections against the actual truncated slots decoder."""
import unittest

from benchmarks.shrink20 import load_decoder
from toodles.evaluate5 import decode
from toodles.runtime import default_tools


class DecoderTraceTests(unittest.TestCase):
    def test_passes_match_independent_readouts_and_preserve_final(self):
        for lang, text, choice in (("ru", "поставь таймер на пять минут нет на две", 1),
                                   ("en", "turn on the light in the kitchen", 2)):
            with self.subTest(lang=lang):
                net, _, _ = load_decoder(lang)
                rows = [(text.split(), default_tools(lang), None)]
                ordinary = decode(net, lang, rows, [choice])
                passes = []
                traced = decode(net, lang, rows, [choice], passes=passes)
                self.assertEqual(traced, ordinary)
                self.assertEqual(len(passes), 4)
                self.assertEqual(passes[-1], ordinary[0]["arguments"])
                # Only this test re-runs the model. In the demo all four
                # readouts must come from the same sequence of hidden states.
                norms = net.decoder.norms
                for depth, observed in enumerate(passes, 1):
                    net.decoder.norms = norms[:depth]
                    expected = decode(net, lang, rows, [choice])[0]["arguments"]
                    self.assertEqual(observed, expected)

    def test_rejection_skips_decoder_and_empty_fields_are_omitted(self):
        net, _, _ = load_decoder("en")
        rows = [(["set", "a", "timer"], default_tools("en"), None)]
        passes = []
        self.assertEqual(decode(net, "en", rows, [0], passes=passes), [{"status": "no_call"}])
        self.assertEqual(passes, [])
        raw = decode(net, "en", rows, [1], passes=passes)
        self.assertEqual(raw[0]["status"], "incomplete")
        self.assertEqual(passes[-1], {})
        with self.assertRaises(ValueError):
            decode(net, "en", rows * 2, [1, 1], passes=[])
