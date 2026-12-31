"""Coordinate partial recognitions, ordered model updates and turn boundaries."""

import asyncio
from collections import deque
from collections.abc import Awaitable, Callable
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class StreamEvent:
    turn: str
    revision: int
    prediction: dict
    final: bool


@dataclass(slots=True)
class _Turn:
    revision: int = -1
    final: bool = False
    ended: bool = False
    prediction: dict | None = None
    pending: deque[tuple[int, Any]] = field(default_factory=deque)
    running: bool = False


class AsyncSession:
    """Run one ordered stream of inference calls per unique utterance ID.

    All API calls belong on the same event loop. The async inference callback
    must yield while doing expensive work and isolate its model state by turn.
    Payloads stay owned by the caller and must remain stable until processed.
    Only the most recently started turn publishes drafts. Each turn can still
    produce its own final result when both STT finality and speech end arrive.
    Call drain() to wait for submitted work and surface inference errors.
    """

    def __init__(self, infer: Callable[[str, int, Any], Awaitable[dict]],
                 on_event: Callable[[StreamEvent], None] | None = None):
        self.events: list[StreamEvent] = []
        self._on_event = on_event
        self._infer = infer
        self._current: str | None = None
        # A retired ID cannot be reopened by a delayed packet.
        self._turns: dict[str, _Turn | None] = {}
        self._tasks: set[asyncio.Task] = set()
        self._errors: list[Exception | asyncio.CancelledError] = []

    def _publish(self, event: StreamEvent) -> None:
        self.events.append(event)
        if self._on_event is not None:
            self._on_event(event)

    def _state(self, turn: str) -> _Turn | None:
        if not isinstance(turn, str) or not turn.strip():
            raise ValueError("Each utterance needs a nonempty string ID")
        if turn not in self._turns:
            self._turns[turn] = _Turn()
        return self._turns[turn]

    async def submit(self, turn: str, revision: int, payload: Any, *,
                     final: bool = False, end: bool = False) -> None:
        """Enqueue a revision without waiting for inference.

        Revisions are nonnegative increasing integers. Old packets are ignored.
        A duplicate can add flags but never replaces the payload. Use a new
        revision for changed text or new CTC frames, up to the STT final.
        """
        if type(revision) is not int or revision < 0:
            raise ValueError("Revision must be a nonnegative integer")
        if not isinstance(final, bool) or not isinstance(end, bool):
            raise TypeError("final and end must be booleans")
        state = self._state(turn)
        if state is None or revision < state.revision:
            return
        if revision > state.revision:
            if state.final:
                raise ValueError("Cannot revise a finalized transcript")
            if state.revision == -1:
                self._current = turn
            state.revision = revision
            state.prediction = None
            state.pending.append((revision, payload))
        state.final |= final
        state.ended |= end
        self._commit(turn, state)
        if state.pending and not state.running:
            state.running = True
            job = asyncio.create_task(self._run(turn, state))
            self._tasks.add(job)
            job.add_done_callback(self._tasks.discard)

    async def finish_turn(self, turn: str) -> None:
        """Signal speech end, even if the final transcript is still in flight."""
        state = self._state(turn)
        if state is not None:
            state.ended = True
            self._commit(turn, state)

    def _commit(self, turn: str, state: _Turn) -> bool:
        if not (state.ended and state.final and state.prediction is not None):
            return False
        self._turns[turn] = None
        self._publish(StreamEvent(turn, state.revision, state.prediction, True))
        return True

    async def _run(self, turn: str, state: _Turn) -> None:
        try:
            while state.pending:
                revision, payload = state.pending.popleft()
                prediction = await self._infer(turn, revision, payload)
                if not isinstance(prediction, dict):
                    raise TypeError("Inference must return a dictionary")
                # Even obsolete revisions must update recurrent memory in order.
                if revision != state.revision:
                    continue
                state.prediction = deepcopy(prediction)
                if not self._commit(turn, state) and self._current == turn:
                    self._publish(StreamEvent(turn, revision, deepcopy(prediction), False))
        except (Exception, asyncio.CancelledError) as exc:
            # Continuing after a missed recurrent step would corrupt this turn.
            self._turns[turn] = None
            self._errors.append(exc)
            if isinstance(exc, asyncio.CancelledError):
                raise
        finally:
            state.running = False

    async def drain(self) -> None:
        """Wait for all accepted work, including arrivals during this wait."""
        while self._tasks:
            await asyncio.wait(self._tasks)
        if self._errors:
            errors, self._errors = self._errors, []
            if len(errors) == 1:
                raise errors[0]
            raise BaseExceptionGroup("Inference failed for multiple turns", errors)
