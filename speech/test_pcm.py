"""Transport tests plus optional end-to-end checks against local probe archives."""
import asyncio
import json
import unittest
from unittest.mock import AsyncMock, Mock, patch
import wave

import numpy as np

from speech.pcm import Decoder, FINISH, RATE, REPLY, REQUEST, RESET, ROOT
from toodles.adapter import CTCWords
from toodles.pcm import SpeechWorker


class DecoderTests(unittest.TestCase):
    def test_gigaam_raw_deltas_form_english_revisions(self):
        probe = Mock()
        with patch.dict("sys.modules", {"torch": Mock(), "speech.ru.probe": probe}):
            decoder = Decoder("en", "gigaam")
        probe.RussianCTC.assert_called_once_with(context_ms=640)
        self.assertEqual((decoder.tokens, decoder.blank), ([], None))
        feed = probe.RussianCTC.return_value.feed
        feed.side_effect = [(None, part) for part in (" li", "ght", " ", "u", "p ", "new")]
        block = bytes(2 * RATE * 160 // 1000)
        self.assertEqual(list(decoder.push(block[:-1])), [])
        drafts = list(decoder.push(block[-1:] + block * 2 + bytes(8)))
        self.assertEqual(list(map(json.loads, drafts)), ["li", "light"])
        self.assertEqual(list(map(json.loads, decoder.finish())), ["light u", "light up"])
        self.assertEqual([(len(call.args[0]), call.kwargs["final"]) for call in feed.call_args_list],
                         [(2560, False)] * 3 + [(4, False), (0, True)])
        decoder.reset()
        self.assertEqual(list(map(json.loads, decoder.push(block))), ["new"])


class WorkerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.output = asyncio.StreamReader()
        self.output.feed_data(b'{"tokens":["x","_"],"blank":1}\n')
        self.proc = Mock(returncode=None, stdout=self.output, communicate=AsyncMock())
        self.proc.stdin.drain = AsyncMock()
        self.worker = SpeechWorker("ru")
        self.addAsyncCleanup(self.worker.close)
        with patch("asyncio.create_subprocess_exec", return_value=self.proc) as spawn:
            self.assertEqual(await self.worker.start(), (["x", "_"], 1))
            await self.worker.start()
            spawn.assert_awaited_once()

    async def test_finish_is_idempotent_and_next_turn_requires_drain(self):
        await self.worker.send(b"")
        self.proc.stdin.write.assert_not_called()
        await self.worker.send(b"\x80")
        with self.assertRaises(ValueError):
            await self.worker.finish()
        await self.worker.send(b"\x01")
        await self.worker.finish()
        await self.worker.finish()
        writes = [c.args[0] for c in self.proc.stdin.write.call_args_list]
        self.assertEqual(writes, [REQUEST.pack(1) + b"\x80", REQUEST.pack(1) + b"\x01",
                                  REQUEST.pack(FINISH)])
        with self.assertRaises(RuntimeError):
            await self.worker.send(b"\x00\x00")
        self.output.feed_data(REPLY.pack(1, 0))
        self.assertEqual([p async for p in self.worker.packets()], [])
        await self.worker.send(b"\x00\x00")

    async def test_cancel_mid_frame_then_reset_does_not_leak_into_next_turn(self):
        header = REPLY.pack(320, 1)
        payload = np.array([0.25, 0.75], "<f4").tobytes()
        await self.worker.send(bytes(640))
        self.output.feed_data(header + payload[:3])
        first = asyncio.create_task(anext(self.worker.packets()))
        await asyncio.sleep(0)
        with self.assertRaises(RuntimeError):
            await anext(self.worker.packets())
        first.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await first
        self.output.feed_data(payload[3:] + REPLY.pack(320, 0))
        await asyncio.wait_for(self.worker.reset(), 1)
        self.proc.stdin.write.assert_called_with(REQUEST.pack(RESET))
        await self.worker.send(bytes(1280))
        await self.worker.finish()
        self.output.feed_data(REPLY.pack(640, 1) + payload + REPLY.pack(640, 0))
        ((t, probs),) = [packet async for packet in self.worker.packets()]
        self.assertEqual(t, 640 / RATE)
        np.testing.assert_array_equal(probs, [[0.25, 0.75]])

    async def test_reset_interrupts_waiting_consumer(self):
        async def consume():
            return [packet async for packet in self.worker.packets()]

        await self.worker.send(bytes(640))
        task = asyncio.create_task(consume())
        await asyncio.sleep(0)
        def acknowledge(message):
            self.assertEqual(message, REQUEST.pack(RESET))
            self.output.feed_data(REPLY.pack(320, 1) + bytes(8) + REPLY.pack(320, 0))

        self.proc.stdin.write.side_effect = acknowledge
        await asyncio.wait_for(asyncio.gather(self.worker.reset(), task), 1)
        self.assertEqual(task.result(), [])

    async def test_failed_process_is_not_an_end_signal(self):
        self.output.feed_data(REPLY.pack(320, 1) + bytes(4))
        self.output.feed_eof()
        with self.assertRaisesRegex(RuntimeError, "exited"):
            await anext(self.worker.packets())
        await self.worker.close()
        await self.worker.close()
        self.proc.kill.assert_called_once()
        self.proc.communicate.assert_awaited_once()
        with self.assertRaises(RuntimeError):
            await self.worker.send(bytes(2))


class LocalSpeechTests(unittest.IsolatedAsyncioTestCase):
    async def compare(self, lang, wav, reference):
        folder = ROOT / ".local" / lang
        for path in (folder / "venv/bin/python", folder / wav, folder / reference):
            if not path.exists():
                self.skipTest(f"Local speech asset missing: {path}")
        with wave.open(str(folder / wav), "rb") as f:
            self.assertEqual((f.getframerate(), f.getsampwidth(), f.getnchannels()), (RATE, 2, 1))
            raw = f.readframes(f.getnframes())
        worker = SpeechWorker(lang)
        self.addAsyncCleanup(worker.close)
        tokens, blank = await asyncio.wait_for(worker.start(), 90)
        with np.load(folder / reference, allow_pickle=False) as archive:
            np.testing.assert_array_equal(tokens, archive["tokens"])
            self.assertEqual(blank, int(archive["blank"]))
            times = archive["available_s"] if lang == "en" else archive["delivered_ms"] / 1000
            expected = archive["probs"]
            ends = archive["ends"]

        # Discard both buffered PCM and unread predictions before a valid utterance.
        await worker.send(raw[:RATE * 2 + 1])
        await asyncio.wait_for(worker.reset(), 20)
        pid = worker._proc.pid
        for chunk in (640, 613):
            # The second pass cuts through samples. Both must match the WAV path.
            adapter = CTCWords(tokens, blank, ["<pad>", "<unk>"], lang)
            arrivals, packets = [], []
            partial = asyncio.Event()

            async def consume():
                async for t, probs in worker.packets():
                    arrivals.append(t)
                    packets.append(probs)
                    text, _ = adapter.push(probs)
                    if text:
                        partial.set()

            async with asyncio.timeout(30), asyncio.TaskGroup() as group:
                group.create_task(consume())
                # Withhold the final audio until a nonempty transcript arrives.
                cutoff = 2 * RATE * 2
                self.assertLess(cutoff, len(raw))
                for part in (raw[:cutoff], raw[cutoff:]):
                    for i in range(0, len(part), chunk):
                        await worker.send(part[i:i + chunk])
                    await partial.wait()
                await worker.finish()
            self.assertEqual(pid, worker._proc.pid)
            np.testing.assert_allclose(arrivals, times, atol=1e-8)
            np.testing.assert_array_equal(np.cumsum(list(map(len, packets))), ends)
            actual = np.concatenate(packets)
            np.testing.assert_allclose(actual, expected, atol=1e-5)
            np.testing.assert_array_equal(actual.argmax(1), expected.argmax(1))

        await worker.finish()
        self.assertEqual([p async for p in worker.packets()], [])

    async def test_gigaam(self):
        await self.compare("ru", "golos-0-736.wav", "golos/0-736.npz")

    async def test_gigaam_english_demo_replay(self):
        folder = ROOT / ".local/ru"
        wav = ROOT / ".local/en/slurp-227.wav"
        for path in (folder / "venv/bin/python", folder / "config.json",
                     folder / "model.safetensors", wav):
            if not path.exists():
                self.skipTest(f"Local speech asset missing: {path}")
        with wave.open(str(wav), "rb") as f:
            raw = f.readframes(f.getnframes())
        worker = SpeechWorker("en", "gigaam")
        self.addAsyncCleanup(worker.close)
        self.assertEqual(await asyncio.wait_for(worker.start(), 90), ([], None))
        cutoff = 2 * RATE * 2
        await worker.send(raw[:cutoff + 1])
        await asyncio.wait_for(worker.reset(), 20)
        turns = []
        for size in (1600, 613):
            async with asyncio.timeout(30):
                packets = worker.packets()
                for start in range(0, cutoff, size):
                    await worker.send(raw[start:min(start + size, cutoff)])
                first = await anext(packets)
                self.assertLessEqual(first[0], cutoff / (2 * RATE))
                self.assertTrue(first[1].startswith("light"))
                await worker.send(raw[cutoff:])
                await worker.finish()
                turns.append([first] + [event async for event in packets])
        self.assertEqual(turns[0], turns[1])
        self.assertGreater(len(turns[0]), 1)
        seconds, text = turns[0][-1]
        self.assertEqual(seconds, len(raw) / (RATE * 2))
        self.assertTrue(text.startswith("light up the lights") and text.endswith("kitchen"), text)

    async def test_zipformer(self):
        await self.compare("en", "slurp-227.wav", "slurp-227.npz")


if __name__ == "__main__":
    unittest.main()
