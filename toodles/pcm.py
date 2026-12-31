"""Asynchronous access to one resident STT process, without torch, ONNX or MLX."""
import asyncio
from collections.abc import AsyncIterator
import json

import numpy as np

from speech.pcm import FINISH, MAX_CHUNK, RATE, REPLY, REQUEST, RESET, ROOT, validate_backend


class SpeechWorker:
    """Run one producer and one packets() consumer per utterance.

    Start once. After finish(), drain packets() through the final flush before
    sending the next utterance. Use reset() to discard an unfinished utterance
    even if the consumer has stopped. Always await close() when done.
    """

    def __init__(self, lang: str, backend: str = "ctc"):
        validate_backend(lang, backend)
        self.lang = lang
        self.backend = backend
        self._proc = None
        self._read_lock = asyncio.Lock()
        self._turn = 0
        self._reader = None
        self._header = None
        self._ending = False
        self._discard = False
        self._sent = 0

    async def start(self) -> tuple[list[str], int | None]:
        """Return the CTC alphabet and blank, or ([], None) for text revisions."""
        if self._proc is None:
            folder = self.lang if self.backend == "ctc" else "en-alt"
            if self.backend == "gigaam":
                folder = "ru"
            python = ROOT / ".local" / folder / "venv/bin/python"
            self._proc = await asyncio.create_subprocess_exec(
                python, "-B", ROOT / "speech/pcm.py", self.lang,
                "--backend", self.backend, cwd=ROOT,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE)
            try:
                line = await self._proc.stdout.readline()
                if not line:
                    raise RuntimeError(f"{self.lang} STT exited during startup")
                meta = json.loads(line)
                self._tokens, self._blank = meta["tokens"], meta["blank"]
            except BaseException:
                await self.close()
                raise
        self._running()
        return list(self._tokens), self._blank

    def _running(self):
        if self._proc is None:
            raise RuntimeError("Start the speech worker first")
        if self._proc.returncode is not None:
            raise RuntimeError(f"STT exited with status {self._proc.returncode}")
        return self._proc

    async def send(self, pcm_bytes: bytes) -> None:
        """Append PCM16LE. Arbitrary fragment boundaries, including half samples."""
        writer = self._running().stdin
        if self._ending:
            raise RuntimeError("Drain packets() before the next utterance")
        if not isinstance(pcm_bytes, bytes):
            raise TypeError("Expected bytes containing mono PCM16LE at 16 kHz")
        for i in range(0, len(pcm_bytes), MAX_CHUNK):
            block = pcm_bytes[i:i + MAX_CHUNK]
            writer.write(REQUEST.pack(len(block)) + block)
            self._sent += len(block)
            await writer.drain()

    async def finish(self) -> None:
        """Queue the end signal. The consumer receives any remaining frames."""
        writer = self._running().stdin
        if self._sent % 2:
            raise ValueError("Incomplete final PCM16 sample")
        if not self._ending:
            self._ending = True
            writer.write(REQUEST.pack(FINISH))
            await writer.drain()

    async def _read(self, turn):
        # A reset may drain the remaining frames in place of a cancelled consumer.
        async with self._read_lock:
            if self._turn != turn:
                return None
            source = self._running().stdout
            try:
                # Retain the header across cancellation during a partial payload.
                if self._header is None:
                    self._header = REPLY.unpack(await source.readexactly(REPLY.size))
                samples, frames = self._header
                if not frames:
                    if not self._ending or (not self._discard and samples * 2 != self._sent):
                        raise RuntimeError("Unexpected STT turn boundary")
                    self._turn += 1
                    self._sent = 0
                    self._ending = False
                    self._discard = False
                    self._header = None
                    return None
                size = frames if self._blank is None else frames * len(self._tokens) * 4
                payload = await source.readexactly(size)
                self._header = None
            except asyncio.IncompleteReadError as exc:
                if self._turn != turn:
                    return None  # close() interrupted the read
                raise RuntimeError("STT worker exited before the end of the utterance") from exc
            if self._blank is None:
                text = json.loads(payload)
                if not isinstance(text, str):
                    raise ValueError("Invalid STT transcript")
                return samples / RATE, text
            return samples / RATE, np.frombuffer(payload, dtype="<f4").reshape(frames, -1)

    async def packets(self) -> AsyncIterator[tuple[float, np.ndarray | str]]:
        """Yield elapsed input seconds and CTC probabilities or a full text revision."""
        self._running()
        turn = self._turn
        if self._reader == turn:
            raise RuntimeError("Only one consumer can read an utterance")
        self._reader = turn
        try:
            while (packet := await self._read(turn)) is not None:
                if self._discard or turn != self._turn:
                    break
                yield packet
        finally:
            if self._reader == turn:
                self._reader = None

    async def reset(self) -> None:
        """Discard the tail of the current utterance and wait for a clean stream."""
        writer = self._running().stdin
        turn = self._turn
        self._discard = True
        if not self._ending:
            self._ending = True
            writer.write(REQUEST.pack(RESET))
            # Start draining any unread output immediately. A blocked stdout
            # can otherwise prevent the child from consuming the reset signal.
        while await self._read(turn) is not None:
            pass

    async def close(self) -> None:
        """Stop the recognizer even if there is unread output."""
        proc, self._proc = self._proc, None
        if proc is None:
            return
        self._turn += 1
        self._header = None
        self._ending = False
        self._discard = False
        self._sent = 0
        if proc.returncode is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
        # Drain the read pipe as well. A full buffer can otherwise block wait().
        async with self._read_lock:
            await proc.communicate()
