"""Incremental inference on text or posteriors. Never executes a proposed tool."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import json
from pathlib import Path
import time

import mlx.core as mx
import numpy as np

from .adapter import recording, text_matrix, validate
from .data import LENGTH, result, schema_ids
from .model import Config, Network
from .stream import AsyncSession


class Recognizer:
    def __init__(self, path):
        meta = json.loads((path / "metrics.json").read_text())
        self.lang, self.vocab = meta["lang"], meta["vocab"]
        self.net = Network(Config(**meta["config"]))
        self.net.load_weights(str(path / "weights.safetensors"))
        self.net.eval()
        self.ids = schema_ids(self.lang, self.vocab)
        self.schema = self.net.schema(mx.array(self.ids))[None]
        mx.eval(self.schema)

    def start(self):
        return Turn(self)


class Turn:
    def __init__(self, model):
        self.model = model
        self.history = []
        self.depths = []

    def advance(self, matrix):
        """Roll back STT revisions, including completions of partial words."""
        validate(matrix, len(self.model.vocab))
        while self.history:
            prior, memory, prediction = self.history[-1]
            if np.array_equal(matrix[:len(prior)], prior):
                if len(matrix) == len(prior):
                    return prediction
                break
            self.history.pop()
        else:
            prior, memory = (), None
        if not len(matrix):
            return {"status": "no_call"}
        padded = np.pad(matrix, ((0, LENGTH-len(matrix)), (0, 0)))
        scores, memory, depth = self.model.net.advance(
            mx.array(padded[None]), self.model.schema, len(matrix), memory, len(prior))
        if memory is not None:
            mx.eval(memory)
        prediction = result(np.asarray(scores)[0])
        self.depths.append(depth)
        self.history.append((matrix.copy(), memory, prediction))
        return prediction


async def replay(model_path, text=None, ctc=None, realtime=False, delay=.35):
    """Run MLX on a single worker while packets continue arriving on the event loop."""
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=1) as pool:
        model = await loop.run_in_executor(pool, Recognizer, model_path)
        turn = model.start()
        async def predict(_turn, _revision, matrix):
            return await loop.run_in_executor(pool, turn.advance, matrix)
        transcripts = {}
        def publish(event):
            print(json.dumps({**asdict(event), "transcript": transcripts[event.revision]},
                             ensure_ascii=False), flush=True)
        session = AsyncSession(predict, publish)
        if ctc:
            packets = recording(ctc, model.vocab, model.lang)
        else:
            chunks = text.split("|")
            packets = ((i*delay, " ".join(chunks[:i+1]), text_matrix(" ".join(chunks[:i+1]), model.vocab))
                       for i in range(len(chunks)))
        starts = time.perf_counter()
        for revision, (t, transcript, matrix) in enumerate(packets):
            if realtime:
                await asyncio.sleep(max(0., starts + t - time.perf_counter()))
            transcripts[revision] = transcript
            await session.submit("demo", revision, matrix)
            if not realtime:
                await session.drain()
        # A supplied file/text ends explicitly; no silence detector in this harness.
        await session.finish_turn("demo")
        await session.submit("demo", revision, matrix, final=True)
        await session.drain()
        return session.events


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Separate successive chunks by |")
    src.add_argument("--ctc", type=Path)
    p.add_argument("--realtime", action="store_true", help="Replay at recorded packet times")
    a = p.parse_args()
    asyncio.run(replay(a.model, a.text, a.ctc, a.realtime))
