"""Final-only examples from the audited MASSIVE 1.1 release. No tool execution."""
from collections import Counter, defaultdict
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import random
import re
import tarfile

from . import corpus2, corpus3, data
from .corpus_audit import checked
from .probes3 import timer_probes
from .values3 import candidates

ROOT = Path(".local/audit")
SPLITS = ("train", "dev", "test")
# Includes the Golos pilot identifiers, PCM links and conflict flags.
INDEX_HASH = "554cf7ba21bee923d5507c0e057fafe90d501256f8cc5524223e074135210948"
KNOWN = ("set_timer", "set_light", "set_volume", "set_color", "play_track")
# Name, field, Russian/English descriptions of the tool and field.
EXTRA = (
    ("define_word", "word", "объясни значение слова", "define a word", "слово", "word"),
    ("get_weather", "place", "покажи погоду в городе", "check weather in a place", "место", "place"),
    ("get_local_time", "place", "скажи местное время", "tell local time in a place", "место", "place"),
    ("get_news", "topic", "покажи новости по теме", "get news on a topic", "тема", "topic"),
    ("find_recipe", "dish", "найди рецепт блюда", "find a recipe", "блюдо", "dish"),
    ("play_game", "game", "сыграй в игру", "play a game", "игра", "game"),
    ("tell_joke", "", "расскажи шутку", "tell a joke", "", ""),
    ("list_alarms", "", "покажи установленные будильники", "list active alarms", "", ""),
)


def catalog(lang):
    known = corpus3.catalog(lang)
    tools = {name: known[name] for name in KNOWN}
    for name, field, ru, en, arg_ru, arg_en in EXTRA:
        props = {field: dict(type="string", description=arg_ru if lang == "ru" else arg_en)} if field else {}
        tools[name] = dict(name=name, description=ru if lang == "ru" else en,
                           parameters=dict(type="object", properties=props, required=list(props)))
    return tools


# Require both a matching source intent and a surface cue. Keep just one
# unambiguous, copyable slot. Extra constraints are never silently dropped.
_SIMPLE = {
    "qa_definition": ("define_word", "definition_word", "word",
                      r"знач|определени|смысл|в словаре|объясни|\b(defin\w*|meaning|means?)\b"),
    "weather_query": ("get_weather", "place_name", "place", r"погод|\bweather\b"),
    "datetime_query": ("get_local_time", "place_name", "place", r"врем|который час|\btime\b"),
    "news_query": ("get_news", "news_topic", "topic", r"новост|\b(news|headlines)\b"),
    "cooking_recipe": ("find_recipe", "food_type", "dish",
                       r"приготов|как (сделать|варить)|найди рецепт|дай рецепт|\b(how|recipe|ingredients)\b"),
    "play_game": ("play_game", "game_name", "game", r"игра|игру|\b(play|start|open)\b"),
    "play_music": ("play_track", "song_name", "title", r"включи|воспроизвед|послуш|\b(play|listen)\b"),
    "general_joke": ("tell_joke", "", "", r"шутк|анекдот|рассмеши|\b(jokes?|laugh)\b"),
    "alarm_query": ("list_alarms", "", "", r"будильник|\balarms?\b"),
}
_NEAR = {
    "alarm_set": r"будильник|разбуди|\b(alarm|wake)\b",
    "alarm_remove": r"будильник|\balarm(s)?\b",
    "iot_hue_lightdim": r"ярк|приглуш|тускл|\b(dim|dimmer|brightness)\b",
    "iot_hue_lightup": r"ярк|\b(brighten|brighter|brightness)\b",
    "audio_volume_up": r"громк|\bvolume\b",
    "audio_volume_down": r"громк|\bvolume\b",
}
_NEGATIVE = {"transport_taxi", "takeaway_order", "recommendation_movies"}

# Manual exclusions in this revision of the shared source IDs. Exclude both
# translations when one asks for a second action or needs missing context.
_EXCLUDE = {
    "3050", "3051", "6054",  # change color and switch off, or verify power
    "650", "3869", "6100",  # multiple requests or a security alarm
    "775", "3747", "3748", "3750", "5245",  # ongoing news alerts
    "4264", "4912", "13366", "3288",  # meta queries, usage, time difference
}


def _normalize(text):
    # Consistent text-only normalization, also used to check overlap.
    replace = {"двадцати": "20", "тридцати": "30", "сорока": "40", "пятидесяти": "50",
               "шестидесяти": "60", "семидесяти": "70", "восьмидесяти": "80", "девяноста": "90"}
    text = " ".join(replace.get(w, w) for w in data.words(text))
    return re.sub(r"\bbed room\b", "bedroom", text)


def _call(name, **args):
    return "positive", dict(status="call", tool=name, arguments=args)


def _classify(row, text, lang):
    intent = row["intent"]
    slots = [(key, _normalize(value)) for key, value in
             re.findall(r"\[([^ :]+) : ([^\]]+)\]", row["annot_utt"])]
    fields = dict(slots)
    if (row["id"] in _EXCLUDE or len(fields) != len(slots)
            or not text or len(text.split()) > data.LENGTH):
        return None
    if intent in _SIMPLE:
        name, slot, arg, pattern = _SIMPLE[intent]
        if set(fields) != ({slot} if slot else set()) or not re.search(pattern, text):
            return None
        if re.search(r"\b(time zone|timezone|часовой пояс|immediately|superb|потрясающим|not|не)\b", text):
            return None
        if not slot:
            return _call(name)
        value = fields[slot]
        if value in {"word", "слово", "слова", "stories", "новости", "сообщения", "дома",
                     "home", "городе", "этом", "столице", "соблазнительная"}:
            return None
        if name == "play_track" and re.search(r"следующ|повтор|\b(after|next|repeat)\b", text):
            return None
        if value in text.split() and (0, "copy", value) in candidates([value], lang):
            return _call(name, **{arg: value})
    # Explicitly reviewed IDs, with separate arguments for each locale.
    # No timer intent exists in MASSIVE. This request is tagged calendar_set.
    if intent == "calendar_set" and row["id"] == "7208":
        return _call("set_timer", seconds=600)
    if intent.startswith("audio_volume_") and set(fields) == {"change_amount"}:
        # "to" and "до" refer to a target. "by" and ambiguous "на" do not.
        amount = fields["change_amount"]
        if re.fullmatch(r"(to .+ percent|до .+ процентов)", amount):
            nums = [n for _, op, n in candidates(amount.split(), lang) if op == "number"]
            if len(nums) == 1 and 1 <= nums[0] <= 100:
                return _call("set_volume", percent=nums[0])
    if intent.startswith("iot_hue_light") and "house_place" in fields:
        room = [v for _, op, v in candidates([fields["house_place"]], lang) if op == "room"]
        if room and set(fields) == {"house_place"} and intent in ("iot_hue_lightoff", "iot_hue_lighton"):
            if re.search(r"\b(lights?|свет|освещение)\b", text):
                return _call("set_light", room=room[0], on=intent.endswith("on"))
        if (room and intent == "iot_hue_lightchange" and set(fields) == {"house_place", "color_type"}
                and fields["color_type"] in corpus3.LEXICON["color"][int(lang == "en")].split()):
            return _call("set_color", room=room[0], color=fields["color_type"])
    if intent in _NEAR and re.search(_NEAR[intent], text):
        if "change_amount" not in fields and not re.search(r"таймер|\btimer\b", text):
            return "near", {"status": "no_call"}
    if intent in _NEGATIVE:
        return "negative", {"status": "no_call"}
    return None


def _protected():
    """Earlier benchmarks are exclusion lists only, never training inputs."""
    protected = {lang: set() for lang in data.LANGUAGES}
    for lang in protected:
        for generate in (data.dataset, corpus2.dataset, corpus3.dataset):
            for split, cases in generate(lang).items():
                if split == "train":
                    continue
                for case in cases:
                    for n in (1, 2, 3):
                        protected[lang].add(_normalize(" ".join(case.chunks[:n])))
        protected[lang].update(_normalize(c.text) for c in timer_probes(lang))
    names = set()
    with Path("results/exp3/speech.jsonl").open() as f:
        for entry in map(json.loads, f):
            lang = entry["run"].split("-")[0]
            names.add(entry["name"])
            for field in ("reference", "transcript"):
                if entry[field]:
                    protected[lang].add(_normalize(entry[field]))
    commands = json.loads(Path("speech/en/commands.json").read_text())
    ids = {str(r["slurp_id"]) for r in commands.values()}
    if len(names) != 31 or not set(commands) <= names or len(ids) != 12:
        raise ValueError("Incomplete pilot manifest")
    return protected, ids


def _sources():
    path = ROOT / "groups.jsonl"
    if hashlib.sha256(path.read_bytes()).hexdigest() != INDEX_HASH:
        raise ValueError("Rebuild the pinned bilingual audit with both Golos shards")
    protected, pilot_ids = _protected()
    groups, blocked = {}, set()
    partitions = defaultdict(set)
    with path.open() as stream:
        for item in map(json.loads, stream):
            gid = item["group"]
            partitions[gid].add(item["split"])
            if item["source"] == "massive":
                groups[item["id"]] = gid
            if (item["split"] == "pilot" or any(flag != "held_out" for flag in item["blocked"])
                    or item["source"] == "slurp" and item["id"] in pilot_ids):
                blocked.add(gid)
    blocked.update(g for g, splits in partitions.items() if len(splits) != 1)
    # Link additional collisions induced by the actual model tokenizer.
    aliases = defaultdict(set)
    def register(lang, uid, raw):
        text = _normalize(raw)
        gid = groups[uid]
        aliases[lang, text].add(gid)
        if text in protected[lang]:
            blocked.add(gid)
        return text

    for split in ("train", "devel", "test"):
        with checked(ROOT, f"slurp/{split}.jsonl").open() as f:
            for source in map(json.loads, f):
                register("en", str(source["slurp_id"]), source["sentence"])
    records = []
    with tarfile.open(checked(ROOT, "massive-1.1.tar.gz"), "r:gz") as archive:
        for locale in ("en-US", "ru-RU"):
            for row in map(json.loads, archive.extractfile(f"1.1/data/{locale}.jsonl")):
                lang = locale[:2]
                text = register(lang, row["id"], row["utt"])
                records.append((lang, groups[row["id"]], row, text))
    for linked in aliases.values():
        if len(linked) > 1:
            blocked.update(linked)
    return (entry for entry in records if entry[1] not in blocked)


@lru_cache(maxsize=1)
def _selected():
    selected = defaultdict(dict)
    for lang, group, row, text in _sources():
        decision = _classify(row, text, lang)
        if decision is None:
            continue
        kind, label = decision
        split = row["partition"]
        record = (row["id"], group, row["intent"], text, kind, label)
        prior = selected[lang, split].setdefault(text, record)
        if prior[4:] != record[4:]:
            raise ValueError(f"Conflicting targets for {lang} IDs {prior[0]}, {row['id']}")
    return {key: tuple(rows.values()) for key, rows in selected.items()}


def dataset(lang):
    """Use only the final target. No prefix supervision is provided."""
    tools = list(catalog(lang).values())
    output = {}
    for split in SPLITS:
        cases = []
        for uid, _, _, text, kind, label in _selected()[lang, split]:
            order = random.Random(f"real4/{lang}/{uid}").sample(tools, len(tools))
            cases.append(corpus3.Case((text, "", ""), tuple(order), (deepcopy(label),) * 3, kind))
        random.Random(f"real4/{lang}/{split}").shuffle(cases)
        output[split] = cases
    return output


def summary(lang):
    result = {}
    for split in SPLITS:
        entries = _selected()[lang, split]
        result[split] = dict(n=len(entries), source={"MASSIVE-1.1": len(entries)},
                             kind=Counter(e[4] for e in entries), intent=Counter(e[2] for e in entries),
                             tool=Counter(e[5].get("tool", "no_call") for e in entries))
    return result


if __name__ == "__main__":
    print(json.dumps({lang: summary(lang) for lang in data.LANGUAGES}, indent=2, sort_keys=True))
