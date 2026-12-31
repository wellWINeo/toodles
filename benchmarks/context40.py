"""Exploratory replay of final ASR hypotheses after inspecting the voice log."""
from hashlib import sha256
import json
import re

from benchmarks.pair38 import Engine, FOLLOWUP, _device
from benchmarks.run38 import OUT, MENU, REJECT
from tools.check_release import fingerprint, score

ROOMS = ("living room", "dining room", "kitchen", "studio")
MODES = ("unchanged", "unrestricted", "listed", "listed_and_timer")


def revise(text, tools, rooms, *, timer=False):
    """Test a constrained rewrite of Vosk output. Never rewrite a partial suffix."""
    if timer and re.fullmatch(r"said (?:a )?timer for [a-z0-9 ]+ (?:minutes?|seconds?)", text):
        return "set " + text.removeprefix("said ")
    m = re.fullmatch(r"((?:turn|switch) (?:on|off) (?:the )?)([a-z]+) and (?:the )?([a-z ]+)", text)
    if not m or (rooms is not None and m[3] not in rooms):
        return text
    devices = [d[0] for t in tools if (d := _device(t, "en"))]
    if devices.count(m[2]) != 1:
        return text
    return f"{m[1]}{m[2]} in {m[3]}"


def replay():
    voice = [json.loads(s) for s in (OUT / "voice.jsonl").read_text().splitlines()]
    if [r["lang"] for r in voice] != ["en"] * 4 + ["ru"] * 4:
        raise ValueError("Unexpected voice panel order")
    for i, example in enumerate(voice):
        lang = example["lang"]
        room = "living room" if lang == "en" else "гостиной"
        expected = [dict(status="call", tool="set_light", arguments=dict(room=room, on=state))
                    for state in (True, False)]
        expected.extend([dict(status="call", tool="set_timer", arguments=dict(seconds=10)), REJECT])
        yield dict(lang=lang, text=example["transcript"], group="voice", expected=expected[i % 4],
                   worker=example["final"])
    for state in (True, False):
        prefix = f"turn {'on' if state else 'off'} light and "
        for room in ("dining room", "kitchen", "studio", "sun room", "west wing", "workshop"):
            yield dict(lang="en", text=prefix+room, group="simulated_asr",
                       expected=dict(status="call", tool="set_light", arguments=dict(room=room, on=state)))
        for tail in ("fan", "music", "heating", "tv", "air conditioner", "projector", "camera",
                     "a heater", "kitchen light", "living room tomorrow", "living room never mind",
                     "turn the radio off"):
            yield dict(lang="en", text=prefix+tail, group="compound_or_cancelled", expected=REJECT)


def main():
    report = {"voice_sha256": sha256((OUT / "voice.jsonl").read_bytes()).hexdigest(),
              "rooms": ROOMS, "rows": []}
    engine = Engine(FOLLOWUP)
    sessions = {lang: engine.open(lang, tools) for lang, tools in MENU.items()}
    for row in replay():
        lang, text = row["lang"], row["text"]
        outputs = {}
        for mode in MODES:
            use = text
            if lang == "en" and mode != "unchanged":
                use = revise(text, MENU[lang], None if mode == "unrestricted" else ROOMS,
                             timer=mode == "listed_and_timer")
            outputs[mode] = sessions[lang].predict(use)
        if "worker" in row and fingerprint(row["worker"]) != fingerprint(outputs["unchanged"]):
            raise ValueError("Browser and MLX results differ on the stored ASR final")
        report["rows"].append(dict(row, outputs=outputs))
    for group in ("voice", "simulated_asr", "compound_or_cancelled"):
        for mode in MODES:
            scores = [score(dict(r, tools=MENU[r["lang"]]), r["outputs"][mode])
                      for r in report["rows"] if r["group"] == group]
            print(group, mode, "exact", sum(s["hit"] for s in scores),
                  "false", sum(s["false"] for s in scores), "of", len(scores))
    (OUT / "context.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main()
