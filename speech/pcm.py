"""Resident CPU recognizer. Run in the language's own environment via toodles.pcm."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import struct
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RATE = 16000
REQUEST = struct.Struct("<i")   # byte count, FINISH or RESET
REPLY = struct.Struct("<QI")    # consumed samples, CTC frame count or UTF-8 byte count (0 = end)
FINISH, RESET = 0, -1
MAX_CHUNK = 65536
EN_STT = ("kroko", "ctc", "libri", "gigaam")


def validate_backend(lang, backend):
    if lang not in ("ru", "en"):
        raise ValueError(f"Unknown language {lang}")
    if backend not in (EN_STT if lang == "en" else ("ctc",)):
        raise ValueError(f"Unknown STT for {lang}: {backend}")


class Decoder:
    """Keep weights across utterances. Reblock fragments as in speech/pipe.py."""

    def __init__(self, lang, backend="ctc"):
        validate_backend(lang, backend)
        self.gigaam = lang == "ru" or backend == "gigaam"
        self.text = backend != "ctc"
        if self.gigaam:
            import torch
            from speech.ru.probe import RussianCTC

            torch.set_num_threads(3)
            self.model = RussianCTC(context_ms=640 if lang == "en" else 160)
            self.tokens, self.blank = ([], None) if self.text else (
                self.model.tokens.tolist(), int(self.model.blank))
            self.block = 2560 * 2
        elif self.text:
            from speech.en.transducer import Transducer

            self.model = Transducer(backend)
            self.tokens, self.blank = [], None
            self.block = 320 * 2
        else:
            from speech.en.probe import Zipformer

            self.model = Zipformer(ROOT / ".local/en")
            self.tokens, self.blank = self.model.tokens, 0
            self.block = 320 * 2
        self.lang = lang
        self.reset()

    def reset(self):
        self.samples = 0
        self.pending = b""
        if self.gigaam:
            self.transcript = ""
            self.model.reset()
        else:
            self.stream = self.model.stream()

    def _feed(self, raw, final=False):
        pcm = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
        self.samples += len(pcm)
        if self.gigaam:
            logs, piece = self.model.feed(pcm, final=final)
            if self.text:
                # Raw GigaAM emits deltas, sometimes just a space. Preserve
                # boundaries across packets and send cumulative text for EN.
                self.transcript += piece
                if piece.strip():
                    yield json.dumps(self.transcript.strip(), ensure_ascii=False).encode("utf-8")
            elif logs.size:
                yield np.exp(logs)
        elif self.text:
            for hypothesis in self.stream.push(pcm, final=final):
                # An empty revision can withdraw a previously recognized command.
                yield json.dumps(hypothesis, ensure_ascii=False).encode("utf-8")
        else:
            for packet in self.stream.push(pcm, final=final):
                yield np.exp(packet.log_probs)

    def push(self, payload):
        data = self.pending + payload
        stop = len(data) // self.block * self.block
        self.pending = data[stop:]
        for i in range(0, stop, self.block):
            yield from self._feed(data[i:i + self.block])

    def finish(self):
        if self.pending:
            yield from self._feed(self.pending)
        if self.samples:
            # Flush separately. Several packets can have identical sample offsets.
            yield from self._feed(b"", final=True)


def serve(decoder, source, output):
    header = json.dumps(dict(tokens=decoder.tokens, blank=decoder.blank), ensure_ascii=False)
    output.write(header.encode("utf-8") + b"\n")
    output.flush()
    while raw := source.read(REQUEST.size):
        size, = REQUEST.unpack(raw)
        if size in (FINISH, RESET):
            packets = decoder.finish() if size == FINISH else ()
        elif 0 < size <= MAX_CHUNK:
            payload = source.read(size)
            if len(payload) != size:
                raise EOFError("Truncated PCM message")
            packets = decoder.push(payload)
        else:
            raise ValueError(f"Invalid PCM message length {size}")
        for packet in packets:
            output.write(REPLY.pack(decoder.samples, len(packet)))
            output.write(packet if decoder.text else packet.astype("<f4", copy=False).tobytes())
            output.flush()
        if size in (FINISH, RESET):
            total = decoder.samples
            decoder.reset()
            output.write(REPLY.pack(total, 0))
            output.flush()


if __name__ == "__main__":
    if not __package__:
        sys.path.insert(0, str(ROOT))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lang", choices=("ru", "en"))
    parser.add_argument("--backend", choices=EN_STT, default="ctc")
    args = parser.parse_args()
    # Keep diagnostics from third-party libraries off the protocol stream.
    stdout = sys.stdout.buffer
    with redirect_stdout(sys.stderr):
        try:
            serve(Decoder(args.lang, args.backend), sys.stdin.buffer, stdout)
        except KeyboardInterrupt:
            pass
