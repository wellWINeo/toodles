import asyncio
import unittest

from toodles.stream import AsyncSession, StreamEvent


async def echo(turn, revision, payload):
    return payload


class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_correction_while_first_update_is_slow(self):
        started = asyncio.Event()
        release = asyncio.Event()
        history = []

        async def infer(turn, revision, seconds):
            history.append(("start", revision))
            if revision == 0:
                started.set()
                await release.wait()
            history.append(("end", revision))
            return {"seconds": seconds}

        session = AsyncSession(infer)
        await session.submit("timer", 0, 300)
        await asyncio.wait_for(started.wait(), 1)
        await session.submit("timer", 1, None)
        await session.submit("timer", 2, 120, final=True)
        await session.submit("timer", 0, 300, final=True, end=True)
        await asyncio.sleep(0)
        self.assertEqual(history, [("start", 0)])
        self.assertEqual(session.events, [])
        release.set()
        await session.drain()
        self.assertEqual(history, [(kind, rev) for rev in range(3) for kind in ("start", "end")])
        self.assertEqual(session.events, [StreamEvent("timer", 2, {"seconds": 120}, False)])
        await session.finish_turn("timer")
        self.assertEqual(session.events[-1], StreamEvent("timer", 2, {"seconds": 120}, True))

    async def test_visible_drafts_and_same_revision_finalization(self):
        calls = []

        async def infer(turn, revision, payload):
            calls.append(revision)
            return {"arguments": {"seconds": payload}}

        session = AsyncSession(infer)
        for revision, value in enumerate([None, 300, 120]):
            await session.submit("ru", revision, value)
            await session.drain()
        self.assertEqual([e.prediction["arguments"]["seconds"] for e in session.events],
                         [None, 300, 120])
        self.assertFalse(any(e.final for e in session.events))
        session.events[-1].prediction["arguments"]["seconds"] = 0
        await session.finish_turn("ru")
        self.assertEqual(len(session.events), 3)
        await session.submit("ru", 2, 120, final=True)
        await session.submit("ru", 2, 120, final=True, end=True)
        await session.finish_turn("ru")
        await session.submit("ru", 3, 300, final=True, end=True)
        await session.drain()
        self.assertEqual(calls, [0, 1, 2])
        self.assertEqual(len(session.events), 4)
        self.assertEqual(session.events[-1], StreamEvent("ru", 2, {"arguments": {"seconds": 120}}, True))

    async def test_no_call_is_a_final_decision_even_if_end_precedes_text(self):
        session = AsyncSession(echo)
        await session.finish_turn("cancel")
        await session.submit("cancel", 1, {"seconds": 300})
        await session.submit("cancel", 2, {"status": "no_call"}, final=True)
        await session.drain()
        self.assertEqual(session.events, [StreamEvent("cancel", 2, {"status": "no_call"}, True)])

    async def test_overlapping_turns_do_not_overwrite_newer_draft(self):
        blocked = asyncio.Event()
        release = asyncio.Event()
        ready = asyncio.Event()

        async def infer(turn, revision, payload):
            if turn == "old":
                blocked.set()
                await release.wait()
            else:
                ready.set()
            return payload

        session = AsyncSession(infer)
        await session.submit("old", 4, {"value": 7}, final=True)
        await asyncio.wait_for(blocked.wait(), 1)
        await session.submit("new", 0, {"value": 8})
        await asyncio.wait_for(ready.wait(), 1)
        release.set()
        await session.drain()
        self.assertEqual(session.events, [StreamEvent("new", 0, {"value": 8}, False)])
        await session.finish_turn("old")
        await session.submit("new", 0, {"value": 8}, final=True, end=True)
        self.assertEqual(session.events[1:], [StreamEvent("old", 4, {"value": 7}, True),
                                              StreamEvent("new", 0, {"value": 8}, True)])

    async def test_failure_does_not_finalize_corrupt_state_or_block_other_turns(self):
        calls = []

        async def infer(turn, revision, payload):
            calls.append((turn, revision))
            if turn == "a":
                raise RuntimeError("inference failed")
            return payload

        session = AsyncSession(infer)
        await session.submit("a", 0, {})
        await session.submit("a", 1, {}, final=True, end=True)
        await session.submit("b", 0, {}, final=True, end=True)
        with self.assertRaisesRegex(RuntimeError, "inference failed"):
            await session.drain()
        await session.finish_turn("a")
        await session.drain()
        self.assertNotIn(("a", 1), calls)
        self.assertEqual(session.events, [StreamEvent("b", 0, {}, True)])

    async def test_invalid_inputs_and_callback_contract(self):
        session = AsyncSession(echo)
        for turn, revision in [("", 1), (" ", 0), (1, 5), ("bad", -1), ("bad", True)]:
            with self.assertRaises(ValueError):
                await session.submit(turn, revision, {})
        with self.assertRaises(TypeError):
            await session.submit("a", 1, {}, final="false")
        await session.submit("a", 1, {}, final=True)
        with self.assertRaises(ValueError):
            await session.submit("a", 2, {})
        await session.submit("b", 1, None, final=True, end=True)
        with self.assertRaises(TypeError):
            await session.drain()
        self.assertFalse(any(event.final for event in session.events))

    async def test_cancelled_inference_fails_closed(self):
        async def infer(turn, revision, payload):
            if revision == 0:
                raise asyncio.CancelledError()
            return payload

        session = AsyncSession(infer)
        await session.submit("a", 0, {})
        with self.assertRaises(asyncio.CancelledError):
            await session.drain()
        await session.submit("a", 1, {"seconds": 300}, final=True, end=True)
        await session.drain()
        self.assertEqual(session.events, [])

    async def test_drain_reports_multiple_failed_turns(self):
        session = AsyncSession(echo)
        await session.submit("a", 0, None)
        await session.submit("b", 0, 30)
        with self.assertRaises(ExceptionGroup) as raised:
            await session.drain()
        self.assertEqual([type(e) for e in raised.exception.exceptions], [TypeError, TypeError])
        await session.drain()
