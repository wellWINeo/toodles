"""Small paired timing check. Reruns the same WAV in both modes with fresh workers."""
import csv
import json
from pathlib import Path
import subprocess
import sys

WAVS = {"ru": ("golos-0-736", {"status": "call", "tool": "set_timer", "arguments": {"seconds": 600}}),
        "en": ("slurp-9820", {"status": "call", "tool": "set_light",
                             "arguments": {"room": "kitchen", "on": False}})}


def run(lang, mode, rep):
    stem, expected = WAVS[lang]
    cmd = [sys.executable, "-B", "-m", "toodles.live", f"results/checkpoints/{lang}-base-42",
           f".local/{lang}/{stem}.wav", "--realtime"]
    if mode == "final_only":
        cmd.append("--final-only")
    events = [json.loads(line) for line in subprocess.check_output(cmd, text=True).splitlines()]
    assert events[-1]["final"] and sum(e["final"] for e in events) == 1
    assert (len(events) == 1) == (mode == "final_only")
    duration = events[-1]["audio_s"]
    ready = next((e["wall_s"] for e in events[:-1] if e["prediction"] == expected), None)
    return dict(lang=lang, mode=mode, trial=rep, audio_s=duration,
                exact=int(events[-1]["prediction"] == expected), draft_s=ready,
                draft_before_eof=int(ready is not None and ready < duration),
                final_ms=events[-1]["after_file_end_ms"])


if __name__ == "__main__":
    with Path("results/live.csv").open("w") as f:
        for i in range(5):
            for lang in WAVS:
                for mode in ("stream", "final_only")[::(-1)**i]:
                    row = run(lang, mode, i+1)
                    if f.tell() == 0:
                        writer = csv.DictWriter(f, fieldnames=row)
                        writer.writeheader()
                    writer.writerow(row)
                    f.flush()
                    print(lang, mode, i+1, row["final_ms"], flush=True)
