"""Check cached streaming packets using only NumPy. Run after the RU probes."""
import json
from pathlib import Path

import numpy as np


root = Path(__file__).resolve().parents[2] / ".local/ru"
for subset, count in (("shots", 10), ("golos", 9)):
    directory = root / subset
    rows = json.loads((directory / "manifest.json").read_text())
    assert len({row["file"] for row in rows}) == len(rows) == count
    for row in rows:
        with np.load(directory / row["file"], allow_pickle=False) as data:
            probs, ends, times = data["probs"], data["ends"], data["delivered_ms"]
            assert probs.shape == (row["frames"], 61)
            assert int(data["blank"]) == 60 and float(data["frame_ms"]) == 40
            assert np.isfinite(probs).all() and (probs >= 0).all()
            np.testing.assert_allclose(probs.sum(1), 1.0, atol=1e-5)
            assert (np.diff(np.r_[0, ends]) > 0).all() and ends[-1] == len(probs)
            assert len(ends) == len(times) == row["chunks"]
            assert (np.diff(times) >= 0).all() and times[-1] <= row["audio_s"] * 1000 + 1e-4
            # Repeated labels at packet boundaries count once unless separated by blank.
            previous, text = None, ""
            for packet in np.split(probs, ends[:-1]):
                for token in packet.argmax(1):
                    if token != previous and token != 60:
                        text += data["tokens"][token]
                    previous = token
            assert text.strip() == row["transcript"]
    seconds = sum(row["audio_s"] for row in rows)
    compute = sum(row["compute_ms"] for row in rows) / 1000
    print(f"{subset}: {count} recordings, {seconds:.3f}s audio, {compute:.3f}s CPU inference")
