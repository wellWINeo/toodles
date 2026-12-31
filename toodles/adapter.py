"""Language-specific CTC alphabets to a common, bounded word posterior input."""
import numpy as np

from .data import LENGTH, words


def text_matrix(text, vocab):
    ids = {w: i for i, w in enumerate(vocab)}
    return np.eye(len(vocab), dtype=np.float32)[[ids.get(w, 1) for w in words(text)]]


def validate(x, vocab_size):
    if (x.ndim != 2 or x.shape[1] != vocab_size or not np.isfinite(x).all()
            or np.any(x < 0) or not np.allclose(x.sum(-1), 1., atol=1e-4)):
        raise ValueError("Expected finite normalized probabilities")
    if len(x) > LENGTH:
        raise ValueError(f"Pilot supports up to {LENGTH} words; split this utterance")


class CTCWords:
    """Greedy word boundaries with a small beam over nonblank alternatives.

    Keep up to three compatible pieces from the first frame of each CTC run.
    Unrecognized strings map to <unk>. This approximates a distribution conditional
    on a segmentation, not a full sequence posterior. No look-ahead or STT weights.
    """

    def __init__(self, tokens, blank, vocab, lang):
        self.lang = lang
        self.tokens = [str(t).lower().replace("ё", "е") for t in tokens]
        if lang not in ("ru", "en") or not 0 <= blank < len(tokens):
            raise ValueError("Bad language or blank index")
        self.vocab = {w: i for i, w in enumerate(vocab)}
        self.blank = self.previous = blank
        self.finished = []
        self.beam = {"": 1.}
        self.greedy = ""

    def _row(self):
        row = np.zeros(len(self.vocab), np.float32)
        for word, mass in self.beam.items():
            row[self.vocab.get(word, 1)] += mass
        return row / row.sum()

    def push(self, probs):
        if (probs.ndim != 2 or probs.shape[1] != len(self.tokens)
                or not np.isfinite(probs).all() or np.any(probs < 0)
                or not np.allclose(probs.sum(1), 1., atol=1e-4)):
            raise ValueError("Unexpected CTC input")
        for frame in probs:
            i = int(frame.argmax())
            repeat = self.previous == i
            self.previous = i
            if repeat or i == self.blank:
                continue
            piece = self.tokens[i]
            new_word = piece.startswith("▁") if self.lang == "en" else piece == " "
            if new_word:
                if self.greedy:
                    self.finished.append((self.greedy, self._row()))
                self.greedy = ""
                self.beam = {"": 1.}
            top = piece.lstrip("▁")
            if not top.strip():
                continue
            self.greedy += top
            # Include argmax even if other classes have the same score.
            alternatives = {top: float(frame[i])}
            for k in np.argsort(-frame)[:6]:
                s = self.tokens[k]
                if (k == self.blank or s.startswith("<") or not s.lstrip("▁").strip()
                        or new_word != s.startswith("▁") or frame[k] < 1e-6):
                    continue
                alternatives[s.lstrip("▁")] = float(frame[k])
                if len(alternatives) >= 3:
                    break
            combined = {}
            for prefix, p in self.beam.items():
                for suffix, q in alternatives.items():
                    word = prefix + suffix
                    combined[word] = combined.get(word, 0) + p*q
            beam = sorted(combined.items(), key=lambda pair: -pair[1])[:8]
            total = sum(v for _, v in beam)
            self.beam = {w: v/total for w, v in beam}
        entries = self.finished + ([(self.greedy, self._row())] if self.greedy else [])
        transcript = " ".join(w for w, _ in entries)
        return transcript, np.array([r for _, r in entries], np.float32).reshape(-1, len(self.vocab))


def recording(path, vocab, lang):
    """Replay cumulative revisions; yields arrival seconds, transcript and soft words."""
    with np.load(path, allow_pickle=False) as data:
        probs = data["probs"]
        seconds = "available_s" in data
        times = data["available_s"] if seconds else data["delivered_ms"]
        ends = data["ends"]
        if (probs.ndim != 2 or ends.ndim != 1 or ends.shape != times.shape
                or ends.dtype.kind not in "iu" or not len(ends) or ends[0] <= 0
                or ends[-1] != len(probs) or np.any(ends[1:] <= ends[:-1])
                or times.dtype.kind not in "iuf" or not np.isfinite(times).all()
                or times[0] < 0 or np.any(times[1:] < times[:-1])):
            raise ValueError("Incorrect packet boundaries")
        if not seconds:
            times = times / 1000
        adapter = CTCWords(data["tokens"], int(data["blank"]), vocab, lang)
        start = 0
        for end, t in zip(ends, times, strict=True):
            text, matrix = adapter.push(probs[start:end])
            yield float(t), text, matrix
            start = end
