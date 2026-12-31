"""Stream a 16 kHz PCM16 mono WAV to JSONL from one language's STT environment."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
import time
import wave

import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

RATE = 16000


def load(lang):
    if lang == "en":
        from speech.en.probe import Zipformer

        model = Zipformer(Path(__file__).resolve().parents[1] / ".local/en")
        stream = model.stream()

        def feed(pcm, final):
            for packet in stream.push(pcm, final=final):
                yield packet.log_probs

        return model.tokens, 0, 320, feed

    import torch
    from speech.ru.probe import RussianCTC

    torch.set_num_threads(3)
    model = RussianCTC()

    def feed(pcm, final):
        logs, _ = model.feed(pcm, final=final)
        if logs.size:
            yield logs

    return model.tokens.tolist(), int(model.blank), 2560, feed


def produce(args, output):
    def emit(**message):
        print(json.dumps(message, allow_nan=False, separators=(",", ":"), ensure_ascii=False),
              file=output, flush=True)

    with wave.open(str(args.wav), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (RATE, 1, 2):
            raise ValueError("Expected 16 kHz mono PCM16 WAV")
        total = wav.getnframes()
        if not total:
            raise ValueError("Empty WAV")
        tokens, blank, block, feed = load(args.lang)
        start = time.perf_counter()
        emit(tokens=tokens, blank=blank, audio_s=total / RATE, start=start)
        while True:
            raw = wav.readframes(block)
            final = not raw
            if final and wav.tell() != total:
                raise ValueError("Truncated WAV")
            t = wav.tell() / RATE
            if args.realtime:
                delay = start + t - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
            pcm = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
            for logs in feed(pcm, final):
                emit(probs=np.exp(logs).tolist(), t=t)
            if final:
                break
        emit(end=True, wall_s=time.perf_counter() - start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lang", choices=("ru", "en"))
    parser.add_argument("wav", type=Path)
    parser.add_argument("--realtime", action="store_true")
    args = parser.parse_args()
    # Reserve stdout for the protocol even if a model dependency prints diagnostics.
    output = sys.stdout
    with redirect_stdout(sys.stderr):
        produce(args, output)
