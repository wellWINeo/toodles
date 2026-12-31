"""Feed a WAV to a live CPU speech recognizer and a concurrent MLX tool model."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import json
from pathlib import Path
import time

import numpy as np

from .adapter import CTCWords
from .infer import Recognizer
from .stream import AsyncSession

ROOT = Path(__file__).resolve().parents[1]


async def listen(path, wav, realtime, final_only=False):
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=1) as pool:
        model = await loop.run_in_executor(pool, Recognizer, path)
        turn = model.start()
        python = ROOT / ".local" / model.lang / "venv/bin/python"
        proc = await asyncio.create_subprocess_exec(
            python, "-B", ROOT / "speech/pipe.py", model.lang, wav,
            *(["--realtime"] if realtime else []), stdout=asyncio.subprocess.PIPE,
            limit=2**20)

        async def message():
            line = await proc.stdout.readline()
            if not line:
                raise RuntimeError("STT worker exited without completing the stream")
            return json.loads(line)

        async def predict(_turn, _revision, matrix):
            return await loop.run_in_executor(pool, turn.advance, matrix)

        packets = []
        def display(event):
            t, text = packets[event.revision]
            elapsed = time.perf_counter() - header["start"]
            row = {**asdict(event), "transcript": text, "audio_s": t, "wall_s": round(elapsed, 4)}
            if event.final and realtime:
                row["after_file_end_ms"] = round((elapsed - header["audio_s"]) * 1000, 2)
            print(json.dumps(row, ensure_ascii=False), flush=True)

        session = AsyncSession(predict, display)
        try:
            header = await message()
            adapter = CTCWords(header["tokens"], header["blank"], model.vocab, model.lang)
            ended = False
            while True:
                packet = await message()
                if packet.get("end"):
                    break
                if packet["t"] >= header["audio_s"] and not ended:
                    # An explicit end of the WAV, even if the STT flush is pending.
                    await session.finish_turn("wav")
                    ended = True
                text, matrix = adapter.push(np.asarray(packet["probs"], np.float32))
                packets.append((packet["t"], text))
                if not final_only:
                    await session.submit("wav", len(packets)-1, matrix)
            if not packets:
                raise ValueError("No CTC frames from recognizer")
            if not ended:
                await session.finish_turn("wav")
            await session.submit("wav", len(packets)-1, matrix, final=True)
            await session.drain()
            if await proc.wait():
                raise RuntimeError("STT worker failed")
            return session.events
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.communicate()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("wav", type=Path, help="16 kHz PCM16 mono")
    p.add_argument("--realtime", action="store_true", help="Pace incoming audio by the WAV clock")
    p.add_argument("--final-only", action="store_true", help="Only run the tool model after STT flush")
    args = p.parse_args()
    asyncio.run(listen(args.model, args.wav, args.realtime, args.final_only))
