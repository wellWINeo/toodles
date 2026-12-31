"""Run locally with the English probe's dedicated dependencies and assets."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from speech.en.probe import FRAME, ROOT, RATE, Zipformer, extract


class OnlineProbeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Zipformer()
        cls.wav = ROOT / "0.wav"

    def test_ctc_before_eof_and_same_frames_after_rechunking(self):
        with TemporaryDirectory() as work:
            path = Path(work)
            for block in (320, 1237):
                extract(self.model, self.wav, path / f"{block}.npz", block)
            with np.load(path / "320.npz") as a, np.load(path / "1237.npz") as b:
                self.assertEqual(a["tokens"][a["blank"]], "<blk>")
                self.assertEqual(a["probs"].shape[1], 500)
                self.assertEqual(a["ends"][-1], len(a["probs"]))
                self.assertTrue(np.all(np.diff(a["ends"]) > 0))
                self.assertTrue(np.all(np.diff(a["available_s"]) >= 0))
                self.assertEqual(a["available_s"][-1], a["audio_s"])
                self.assertTrue(any(a["partial"][a["available_s"] < a["audio_s"]]))
                self.assertIn("yellow lamps", a["partial"][-1])
                self.assertEqual(a["partial"][-1], b["partial"][-1])
                np.testing.assert_array_equal(a["ends"], b["ends"])
                np.testing.assert_allclose(a["probs"], b["probs"], atol=1e-5)
                np.testing.assert_allclose(a["probs"].sum(axis=1), 1.0, atol=1e-5)
                np.testing.assert_allclose(np.diff(a["frame_s"]), FRAME / RATE)

    def test_partial_frames_only_after_enough_pcm(self):
        stream = self.model.stream()
        with wave.open(str(self.wav), "rb") as f:
            pcm = np.frombuffer(f.readframes(RATE), dtype="<i2").astype(np.float32) / 32768
        self.assertEqual(stream.push(pcm[:320]), [])
        chunks = stream.push(pcm[320:])
        self.assertEqual([p.start_frame for p in chunks], [0, 8])
        self.assertEqual(chunks[0].log_probs.shape, (8, 500))
        self.assertTrue(stream.push([], final=True))
        with self.assertRaises(RuntimeError):
            stream.push([], final=True)

    def test_input_validation(self):
        stream = self.model.stream()
        for sample in ([np.nan], [1.01], [[0.0], [0.0]]):
            with self.assertRaises(ValueError):
                stream.push(sample)
        self.assertEqual(stream.push([], final=True), [])

    @unittest.skipUnless((ROOT / "slurp-9820.wav").exists(), "optional SLURP data missing")
    def test_last_word_and_delayed_ctc_spikes(self):
        with TemporaryDirectory() as work:
            out = Path(work) / "probe.npz"
            result = extract(self.model, ROOT / "slurp-9820.wav", out)
            self.assertEqual(result["transcript"], "turn the kitchen lights off")
            with np.load(out) as data:
                self.assertTrue(data["frame_s"][-1] > data["audio_s"])
                self.assertIn("turn the kitchen lights", data["partial"][:-1])


if __name__ == "__main__":
    unittest.main()
