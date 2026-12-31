"""Repartition identical real STT outputs at the tool model boundary."""
import csv
import json
from pathlib import Path

from .evaluate import cases_for_speech
from .infer import Recognizer


def replay(model, packets, step):
    turn = model.start()
    # Coalescing identical CTC frames changes the update schedule only.
    for i in range(step-1, len(packets)-1, step):
        turn.advance(packets[i][-1])
    return turn.advance(packets[-1][-1])


def run(root, out):
    saved = json.loads((out / "speech.json").read_text())
    rows, recordings = [], {}
    for key, traces in saved.items():
        model = Recognizer(root / key)
        if model.lang not in recordings:
            recordings[model.lang] = {
                name: packets for name, _, _, packets in cases_for_speech(model.lang, model.vocab)}
        for trace in traces:
            name = trace["name"]
            packets = recordings[model.lang][name]
            assert packets[-1][1] == trace["transcript"]
            normal = trace["ctc"]
            scores = {"normal": normal, "double": replay(model, packets, 2),
                      "once": replay(model, packets, len(packets))}
            if model.net.cfg.variant in ("base", "anchor", "free", "slots"):
                assert all(score == normal for score in scores.values())
            rows.append(dict(model=key, recording=name, supported=int(trace["expected"]["status"] == "call"),
                             packets=len(packets), **{k+"_exact": int(v == trace["expected"]) for k,v in scores.items()},
                             **{k+"_changed": int(v != normal) for k,v in scores.items() if k != "normal"},
                             **{k+"_call": int(v["status"] == "call") for k,v in scores.items()}))
    with (out / "rechunk.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(out, len(rows), flush=True)


if __name__ == "__main__":
    for directory, output in [("main", "main"), ("jitter", "jitter"), ("w256", "wide")]:
        run(Path(".local") / directory, Path("results") / output)
