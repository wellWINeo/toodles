"""MASSIVE 1.1 test subset for the eight browser schemas.

Manually selected by an AI agent before seeing predictions. The same 31 IDs
are used in both locales. Each passed real4._sources() during selection, with
distinct audit groups unused by real4._classify() in either translation.
Replaying the IDs requires only the original pinned MASSIVE archive under
.local/audit/. This is a targeted text diagnostic, with no timer data, no
sampling claim and only one light-on example per language.
"""
import json
import re
import tarfile
from functools import lru_cache
from pathlib import Path

from toodles.corpus_audit import checked
from toodles.data import LENGTH, words
from toodles.values3 import candidates


_INTENTS = {
    "iot_hue_lighton": (3522,),
    "iot_hue_lightoff": (1377, 2441, 2578, 3570, 3785, 5157, 5243),
    "weather_query": (2265, 3852),
    "datetime_query": (486, 686, 974, 1202, 6118),
    # Dimming or changing color cannot be expressed as a Boolean switch.
    "iot_hue_lightdim": (665, 2311, 3222, 3280, 5988),
    "iot_hue_lightchange": (263, 1217, 1427, 1428, 1960, 2283, 2551, 3542, 3543, 4247, 4826),
}


@lru_cache(maxsize=1)
def _sources():
    root = Path(__file__).resolve().parents[1] / ".local" / "audit"
    wanted = {str(uid): intent for intent, ids in _INTENTS.items() for uid in ids}
    sources = {}
    with tarfile.open(checked(root, "massive-1.1.tar.gz"), "r:gz") as archive:
        for locale in ("en-US", "ru-RU"):
            for row in map(json.loads, archive.extractfile(f"1.1/data/{locale}.jsonl")):
                uid = row["id"]
                if uid in wanted:
                    key = (locale[:2], uid)
                    if key in sources or row["partition"] != "test" or row["intent"] != wanted[uid]:
                        raise ValueError(f"Unexpected MASSIVE source {key}")
                    sources[key] = row
    if len(sources) != 62:
        raise ValueError("Incomplete bilingual MASSIVE 38 panel")
    return sources


def _target(row, lang, text):
    intent = row["intent"]
    if intent in {"iot_hue_lightdim", "iot_hue_lightchange"}:
        return "light", {"status": "no_call"}
    room = intent.startswith("iot_hue_")
    slots = re.findall(r"\[([^ :]+) : ([^\]]+)\]", row["annot_utt"])
    if len(slots) != 1 or slots[0][0] != ("house_place" if room else "place_name"):
        raise ValueError(f"Unexpected slot for {row['id']}")
    value = " ".join(words(slots[0][1]))
    if lang == "ru" and row["id"] == "3852":
        value = value.removeprefix("в ")  # The source annotation includes the preposition.
    if not value or f" {value} " not in f" {text} ":
        raise ValueError(f"Missing span for {row['id']}")
    if room:
        canonical = next((v for _, op, v in candidates([value], lang) if op == "room"), value)
        args = dict(room=canonical, on=intent.endswith("on"))
        return "light", dict(status="call", tool="set_light", arguments=args)
    tool = "get_weather" if intent == "weather_query" else "get_local_time"
    return "place", dict(status="call", tool=tool, arguments=dict(place=value))


def cases(lang):
    if lang not in ("en", "ru"):
        raise ValueError(lang)
    rows = []
    for (locale, uid), row in _sources().items():
        if locale == lang:
            text = " ".join(words(row["utt"]))
            group, expected = _target(row, lang, text)
            rows.append(dict(id=uid, lang=lang, group=group, text=text, expected=expected))
    if len({r["text"] for r in rows if 0 < len(r["text"].split()) <= LENGTH}) != 31:
        raise ValueError("Duplicate or invalid MASSIVE input")
    return rows
