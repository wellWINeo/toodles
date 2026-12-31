"""Read-only input audit. Output is a review index, not supervised examples."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile
import unicodedata
import wave

from .data import VALUES, WORDS

SHA256 = {
    "massive-1.1.tar.gz": "4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577",
    "slurp/train.jsonl": "4a05a3de6c7f028aff298c4a90196e6a3fecd1938d96fb1c125d6fd10d5e301e",
    "slurp/devel.jsonl": "00d346b183ecc2d160853cd3dc20e8ccd207d9e1809cf6e2c05182076bd0ecc9",
    "slurp/test.jsonl": "fe3449af69b42fda7163345482556066c35a80f7e552a6d67e212a0e2f0783cc",
    "golos0.parquet": "d1bcd8dbcaf74eb62300d9e007e5fd4de50290c8b8089bdda9147def46428a6d",
    "golos1.parquet": "8f1d6e4d5ba06ab92787b509fb267fad221a4eba9e52bdc6d4b8d11f224d2ced",
}
ROOMS = {"ru": {"кухне", "спальне", "кабинете", "коридоре"},
         "en": {"kitchen", "bedroom", "bed room", "office", "hall"}}
PERCENT = {
    "en": {"to " + w + " percent" for w, v in zip(WORDS["en"], VALUES) if v and v <= 100},
    "ru": {"до " + w + " процентов" for w in
           "двух трех пяти десяти пятнадцати двадцати тридцати пятидесяти шестидесяти ста".split()},
}


def checked(root, name):
    path = root / name
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != SHA256[name]:
            raise ValueError(f"Unexpected data revision: {name}")
    return path


def norm(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    return " ".join(re.findall(r"\d+(?:[.,]\d+)?|[^\W\d_]+|[%+−-]", text))


def screen(lang, intent, text, slots):
    """High precision shortlist. A match always needs semantic review."""
    if intent in {"iot_hue_lightoff", "iot_hue_lighton"}:
        places = slots.get("house_place", [])
        explicit = r"\bсвет\b" if lang == "ru" else r"\blights?\b"
        if (len(places) == 1 and places[0] in ROOMS[lang] and
                not slots.get("time") and not slots.get("device_type") and re.search(explicit, text)):
            return "set_light"
    if intent.startswith("audio_volume_") and any(
            x in PERCENT[lang] for x in slots.get("change_amount", [])):
        return "set_volume"
    timer = r"\bтаймер\w*\b" if lang == "ru" else r"\btimers?\b"
    units = r"\b(минут\w*|секунд\w*)\b" if lang == "ru" else r"\b(minutes?|seconds?)\b"
    if re.search(timer, text) and any(re.search(units, t) for t in slots.get("time", [])):
        return "set_timer"
    return None


@dataclass(frozen=True)
class Item:
    source: str
    lang: str
    uid: str
    split: str
    text: str
    intent: str = ""
    shortlist: str | None = None
    recording_ids: tuple = ()
    pcm: str = ""


def aligned_sources(root):
    items = []
    with tarfile.open(checked(root, "massive-1.1.tar.gz"), "r:gz") as archive:
        for locale in ("en-US", "ru-RU"):
            for r in map(json.loads, archive.extractfile(f"1.1/data/{locale}.jsonl")):
                slots = defaultdict(list)
                for k, v in re.findall(r"\[([^ :]+) : ([^\]]+)\]", r["annot_utt"]):
                    slots[k].append(norm(v))
                lang, text = locale[:2], norm(r["utt"])
                items.append(Item("massive", lang, str(r["id"]), r["partition"], text, r["intent"],
                                  screen(lang, r["intent"], text, slots)))
    for split, name in (("train", "train"), ("dev", "devel"), ("test", "test")):
        with checked(root, "slurp/"+name+".jsonl").open() as f:
            for r in map(json.loads, f):
                slots = defaultdict(list)
                for entity in r["entities"]:
                    s = " ".join(r["tokens"][i]["surface"] for i in entity["span"])
                    slots[entity["type"]].append(norm(s))
                intent = r["scenario"]+"_"+r["action"]
                text = norm(r["sentence"])
                items.append(Item("slurp", "en", str(r["slurp_id"]), split, text, intent,
                                  screen("en", intent, text, slots),
                                  tuple(q["file"] for q in r["recordings"])))
    # IDs are shared only in this particular verified family of releases.
    anchor = {x.uid: (x.split, x.intent) for x in items if x.source == "slurp"}
    if (len(anchor) != 16521 or Counter(i.uid for i in items) != Counter({k: 3 for k in anchor})
            or any(anchor[x.uid] != (x.split, x.intent) for x in items)):
        raise ValueError("SLURP/MASSIVE lineage or splits differ, crosswalk must be reviewed")
    return items


def golos(root):
    import pyarrow.parquet as pq
    pilots = json.loads((root / "golos/manifest.json").read_text())
    protected = {(x["shard"], x["index"]) for x in pilots}
    items = []
    for shard in range(2):
        data = pq.ParquetFile(checked(root, f"golos{shard}.parquet"))
        index = 0
        for batch in data.iter_batches(batch_size=64, columns=["audio","transcription"]):
            for r in batch.to_pylist():
                with wave.open(io.BytesIO(r["audio"]["bytes"]), "rb") as wav:
                    if wav.getparams()[:3] != (1, 2, 16000):
                        raise ValueError("Unexpected Golos audio format")
                    pcm = hashlib.sha256(wav.readframes(wav.getnframes())).hexdigest()
                uid = f"{shard}-{index}"
                partition = "pilot" if (shard, index) in protected else "train"
                items.append(Item("golos", "ru", uid, partition, norm(r["transcription"]),
                                  recording_ids=(uid,), pcm=pcm))
                index += 1
    if sum(x.split == "pilot" for x in items) != 9:
        raise ValueError("Expected nine protected pilot examples")
    return items


def group(items):
    """Transitive leakage groups. Grouping never discards a recording or a label."""
    parent = list(range(len(items)))
    seen = {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, x in enumerate(items):
        if not x.text:
            raise ValueError("Empty transcript")
        family = "slurp" if x.source in {"massive", "slurp"} else x.source
        keys = [("origin", family, x.uid), ("text", x.lang, x.text)]
        keys += [("file", x.source, name) for name in x.recording_ids]
        if x.pcm:
            keys.append(("pcm", x.pcm))
        for key in keys:
            a, b = find(i), find(seen.setdefault(key, i))
            parent[max(a,b)] = min(a,b)
    grouped = defaultdict(list)
    for i, x in enumerate(items):
        grouped[find(i)].append(x)
    yield from grouped.values()


def reasons(members):
    flags = []
    if any(x.split != "train" for x in members):
        flags.append("held_out")
    if len({x.intent for x in members if x.intent}) > 1:
        flags.append("intent_conflict")
    if len({x.shortlist for x in members if x.shortlist}) > 1:
        flags.append("tool_conflict")
    transcripts = defaultdict(set)
    for x in members:
        if x.pcm:
            transcripts[x.pcm].add(x.text)
    if any(len(values) > 1 for values in transcripts.values()):
        flags.append("transcript_conflict")
    return flags


def audit(items, index):
    blocks, groups = {}, list(group(items))
    with index.open("w") as out:
        for gid, grp in enumerate(groups):
            flags = reasons(grp)
            for x in grp:
                blocks[x] = flags
                record = dict(group=gid, source=x.source, lang=x.lang, id=x.uid, split=x.split,
                              shortlist=x.shortlist, blocked=flags, recordings=x.recording_ids,
                              pcm_sha256=x.pcm or None)
                print(json.dumps(record, separators=(",",":")), file=out)
    stats = {"input_rows":len(items), "groups":len(groups)}
    train = [x for x in items if x.split == "train"]
    stats["heldout_train_rows"] = sum("held_out" in blocks[x] for x in train)
    stats["conflict_train_rows"] = sum(any(f.endswith("conflict") for f in blocks[x]) for x in train)
    stats["unblocked_train_rows"] = sum(not blocks[x] for x in train)
    en = {x.uid:x.text for x in train if x.source=="massive" and x.lang=="en"}
    orig = [x for x in train if x.source=="slurp"]
    stats["slurp_and_en_massive"] = dict(shared_train_ids=sum(x.uid in en for x in orig),
                                        identical_normalized=sum(x.text==en.get(x.uid) for x in orig))
    single_track = {}
    for lang in ("ru", "en"):
        for grp in group([x for x in items if x.lang == lang]):
            flags = reasons(grp)
            for x in grp:
                single_track[x] = flags
    for src, lang in (("massive","ru"), ("massive","en"), ("slurp","en")):
        rows = [x for x in train if (x.source,x.lang)==(src,lang)]
        candidates = [x for x in rows if x.shortlist]
        unblocked = [x for x in candidates if not blocks[x]]
        stats[src+"_"+lang] = dict(train=len(rows), unique_texts=len({r.text for r in rows}),
            recording_refs=len({f for x in rows for f in x.recording_ids}),
            shortlisted=Counter(x.shortlist for x in candidates),
            shortlisted_refs=len({f for x in candidates for f in x.recording_ids}),
            unique_texts_single_track=len({x.text for x in candidates if not single_track[x]}),
            unblocked=Counter(x.shortlist for x in unblocked),
            unblocked_refs=len({f for x in unblocked for f in x.recording_ids}),
            unique_unblocked_texts=len({x.text for x in unblocked}),
            blocked_ids=sorted(int(x.uid) for x in candidates if blocks[x]))
    ru = [x for x in items if x.source=="golos"]
    if ru:
        def count(pattern):
            return sum(bool(re.search(pattern,x.text)) for x in ru)
        stats["golos_ru"] = dict(rows=len(ru), distinct_pcm=len({x.pcm for x in ru}),
            distinct_texts=len({x.text for x in ru}), protected=sum(x.split=="pilot" for x in ru),
            timer_mentions=count(r"\bтаймер"), light_mentions=count(r"\bсвет\b|\bосвещени"),
            volume_mentions=count(r"\bгромк"),
            shared_train_texts=len({x.text for x in ru} & {x.text for x in train if x.source=="massive" and x.lang=="ru"}))
    return stats


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(".local/audit"))
    p.add_argument("--golos", type=Path)
    p.add_argument("--report", type=Path, default=Path(".local/audit/summary.json"))
    args = p.parse_args()
    rows = aligned_sources(args.root)
    if args.golos:
        rows.extend(golos(args.golos))
    summary = audit(rows, args.root/"groups.jsonl")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n")
    print(args.report.read_text())
