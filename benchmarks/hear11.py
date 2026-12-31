"""Replay macOS speech on the compact demo and compare final-text decisions."""
import argparse
import asyncio
import base64
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from benchmarks import live11, novel11, spoken11
from benchmarks.asr8 import errors, read
from benchmarks.compare8 import assess, digest, metrics, runner, save
from benchmarks.report9 import both_correct
from benchmarks.tact10 import fingerprint
from toodles.data import words
from toodles.values3 import _number

OUT = Path("results/exp11")
LIVE = OUT / "hear.json"
TACT = OUT / "hear-tact.json"
MODEL = "compact11"
SUFFIX = "-mid"


def pairs(lang):
    rows = {r["id"]: r for r in novel11.cases(lang)}
    for selected in spoken11.sources():
        if selected["lang"] != lang:
            continue
        yes = rows[selected["id"]]
        no = rows[yes["id"].removesuffix("-call") + "-missing"]
        if yes["text"] != no["text"] or no["text"] != selected["source"]:
            raise ValueError("Unpaired source")
        yield yes, no


def canonical(text, lang):
    """Compare digit and cardinal spellings only for the ASR diagnostic."""
    src, tokens = words(text), []
    i = 0
    while i < len(src):
        value, end = _number(src, i, lang)
        tokens.append(src[i] if value is None else str(value))
        i = end
    return tokens


def audio():
    clips = spoken11.load()
    raw = [spoken11.pcm(c["wav"]) for c in clips]
    request = {str(i): base64.b64encode(x).decode() for i, x in enumerate(raw)}
    rendered = json.loads(subprocess.check_output(
        ["node", "benchmarks/asr8.mjs"], input=json.dumps(request).encode()))
    items = {}
    for i, clip in enumerate(clips):
        pcm = base64.b64decode(rendered[str(i)])
        if not pcm or len(pcm) % live11.FRAME:
            raise ValueError("Invalid recorder blocks")
        items[clip["lang"], clip["id"]] = dict(
            uid=clip["id"], reference=clip["source"], source_ms=clip["frames"]/16,
            voice=clip["voice"], wav_sha256=clip["sha256"], source_pcm_sha256=clip["pcm_sha256"],
            speech_ms=live11.speech_end(raw[i]), loud_ms=live11.speech_end(raw[i], -20), pcm=pcm)
    if len(items) != 32:
        raise ValueError("Expected 32 synthesized commands")
    return items


async def replay(client, origin, lang, row, text, pcm=None):
    """Untimed controls use either one text revision or the same captured bytes."""
    async with asyncio.timeout(60), client.ws_connect(origin+"/api/stream", origin=origin) as ws:
        await ws.send_json(dict(type="start", lang=lang, mode="text" if pcm is None else "audio",
                                trace=True, tools=row["tools"], stt=live11.BACKENDS[lang]))
        if (await ws.receive_json())["type"] != "ready":
            raise RuntimeError("Compact session not ready")
        if pcm is not None:
            for i in range(0, len(pcm), live11.FRAME):
                await ws.send_bytes(pcm[i:i+live11.FRAME])
        elif text:
            await ws.send_json(dict(type="text", text=text))
        await ws.send_json({"type": "end"})
        replies = [m.json() async for m in ws]
    if any(r["type"] == "error" for r in replies) or sum(bool(r.get("final")) for r in replies) != 1:
        raise RuntimeError("Expected exactly one successful final")
    final = replies[-1]
    if not final["final"] or final["transcript"] != text:
        raise ValueError("Unmatched transcript")
    return final["prediction"]


def measure(lang, item, times, events):
    row = live11.record(item, times, events)
    for clean, original in zip(row["events"], events, strict=True):
        clean["transcript"] = original["transcript"]
    row["source"] = item["reference"]
    row["transcript"] = events[-1]["transcript"]
    ref = canonical(row["source"], lang)
    row["canonical_words"] = len(ref)
    row["canonical_edits"] = errors(ref, canonical(row["transcript"], lang))
    row["phase"] = {name: live11.phase(row, min(row[name+"_ms"], row["vad_ms"]))
                    for name in ("loud", "speech", "source")}
    row["phase"]["end"] = live11.phase(row, row["end_ms"])
    return row


def paired_stats(lang, records, key):
    scored = []
    for pair, row in zip(pairs(lang), records, strict=True):
        if row["uid"] != pair[0]["id"]:
            raise ValueError("Unexpected pair ID")
        for case in pair:
            pred = row[key][case["group"]]
            scored.append(dict(id=case["id"], group=case["group"], **assess(case, pred)))
    return dict(**metrics(scored), both=both_correct(scored))


def original(lang, name):
    """Look up the exact same query/menu pairs in a full clean text run."""
    data = read(OUT / (name + ".json"))
    if data["input_hash"] != fingerprint(novel11.cases(lang)):
        raise ValueError("Mismatched full text experiment")
    pred = {r["id"]: r["prediction"] for r in data["results"]}
    return [dict(uid=yes["id"], clean=dict(call=pred[yes["id"]], missing=pred[no["id"]]))
            for yes, no in pairs(lang)]


def stats(lang, rows):
    summary = live11.summarize(rows)
    summary.update(canonical_edits=sum(r["canonical_edits"] for r in rows),
                   canonical_words=sum(r["canonical_words"] for r in rows),
                   canonical_verbatim=sum(r["canonical_edits"] == 0 for r in rows),
                   hits_before_file_end=sum(r["phase"]["source"]["first_hit_ms"] is not None for r in rows),
                   parser_before_file_end=sum(bool(r["phase"]["source"]["drafts"]) for r in rows),
                   same_audio_and_text=sum(r["stream"] == r["text"] for r in rows))
    for key in ("stream", "text", "clean"):
        summary[key] = paired_stats(lang, rows, key)
    return summary


async def capture(port):
    import aiohttp

    clips = audio()
    origin = f"http://127.0.0.1:{port}"
    package = read(OUT / "manifest.json")["packages"]
    for lang, files in package.items():
        for name, metadata in files.items():
            if digest(Path("results/models/compact11") / lang / name) != metadata["sha256"]:
                raise ValueError("Unexpected compact model files")
    if MODEL=="compact12.1":
        for lang,h in read(OUT/"manifest.json")["verifier"].items():
            if digest(Path("results/models/verify12")/f"{lang}.json")!=h:
                raise ValueError("Unexpected verifier weights")
    report = dict(port=port, model=MODEL, backends=live11.BACKENDS, frame_ms=50,
                  manifest=digest(spoken11.MANIFEST), package_hash=fingerprint(package),
                  inputs={}, records={}, stats={})
    async with aiohttp.ClientSession() as client:
        for lang in live11.BACKENDS:
            async with client.get(origin+f"/api/catalog?lang={lang}") as response:
                response.raise_for_status()
                if response.headers.get("X-Toodles-Model") != report["model"]:
                    raise ValueError("Expected server with "+MODEL)
            report["inputs"][lang] = fingerprint(list(pairs(lang)))
            rows = report["records"][lang] = []
            for i, (yes, no) in enumerate(pairs(lang), 1):
                item = dict(clips[lang, yes["id"]], expected=yes["expected"])
                timing, events = await live11.stream(client, origin, lang, yes["tools"], item["pcm"])
                row = measure(lang, item, timing, events)
                row["stream"] = dict(call=row["prediction"])
                rows.append(row)
                print(lang, i, "of 16 live", flush=True)
        for lang, rows in report["records"].items():
            for i, ((yes, no), row) in enumerate(zip(pairs(lang), rows, strict=True), 1):
                pcm = clips[lang, row["uid"]]["pcm"]
                if sha256(pcm).hexdigest() != row["pcm_sha256"]:
                    raise ValueError("Mismatched control PCM")
                row["stream"]["missing"] = await replay(client, origin, lang, no, row["transcript"], pcm)
                for key, text in (("text", row["transcript"]), ("clean", row["source"])):
                    row[key] = {case["group"]: await replay(client, origin, lang, case, text)
                                for case in (yes, no)}
                print(lang, i, "of 16 controls", flush=True)
            report["stats"][lang] = stats(lang, rows)
    save(LIVE, report)


def tact():
    live = read(LIVE)
    if live["inputs"]["en"] != fingerprint(list(pairs("en"))):
        raise ValueError("Mismatched menus")
    bind, meta = runner("tact")
    records = []
    for i, ((yes, no), row) in enumerate(zip(pairs("en"), live["records"]["en"], strict=True), 1):
        text = row["transcript"]
        predictions = {case["group"]: bind("en", case["tools"])(text) for case in (yes, no)}
        records.append(dict(uid=row["uid"], transcript=text, text=predictions))
        print("TACT", i, "of 16 pairs", flush=True)
    clean = original("en", "tact-en")
    save(TACT, dict(live_sha256=digest(LIVE), meta=meta, records=records,
                    clean=paired_stats("en", clean, "clean"), stats=paired_stats("en", records, "text")))


def check():
    """Recompute timing cuts, word errors, paired metrics and input identities."""
    live, baseline = read(LIVE), read(TACT)
    if baseline["live_sha256"] != digest(LIVE) or live["package_hash"] != fingerprint(
            read(OUT / "manifest.json")["packages"]):
        raise ValueError("Mismatched reports")
    for lang in live11.BACKENDS:
        rows = live["records"][lang]
        if live["inputs"][lang] != fingerprint(list(pairs(lang))) or live["stats"][lang] != stats(lang, rows):
            raise ValueError("Mismatched menus or summary")
        for old, row in zip(original(lang, lang+SUFFIX), rows, strict=True):
            if old["uid"] != row["uid"] or old["clean"] != row["clean"]:
                raise ValueError("Mismatched clean text replay")
        for (case, _), row in zip(pairs(lang), rows, strict=True):
            if case["text"] != row["source"] or case["expected"] != row["expected"]:
                raise ValueError("Mismatched source")
            finals = [e for e in row["events"] if e.get("final")]
            if (finals != [row["events"][-1]] or finals[0]["transcript"] != row["transcript"]
                    or finals[0]["prediction"] != row["stream"]["call"]
                    or finals[0]["at_ms"] != row["final_ms"] or row["final_ms"] < row["end_ms"]):
                raise ValueError("Mismatched final")
            for name, result in row["phase"].items():
                cutoff = row["end_ms"] if name == "end" else min(row[name+"_ms"], row["vad_ms"])
                if result != live11.phase(row, cutoff):
                    raise ValueError("Mismatched timing")
            for prefix, normalize in (("", words), ("canonical_", lambda s: canonical(s, lang))):
                ref, hyp = normalize(row["source"]), normalize(row["transcript"])
                if row[prefix+"edits"] != errors(ref, hyp) or row[prefix+"words"] != len(ref):
                    raise ValueError("Mismatched edit count")
    for row, other in zip(live["records"]["en"], baseline["records"], strict=True):
        if row["uid"] != other["uid"] or row["transcript"] != other["transcript"]:
            raise ValueError("Unpaired TACT input")
    if baseline["stats"] != paired_stats("en", baseline["records"], "text"):
        raise ValueError("Mismatched TACT summary")
    if baseline["clean"] != paired_stats("en", original("en", "tact-en"), "clean"):
        raise ValueError("Mismatched original TACT comparison")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("live", "tact", "check"))
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--devices",action="store_true")
    args = parser.parse_args()
    if args.devices:
        from benchmarks import novel12 as novel11
        spoken11.select_devices()
        OUT = Path("results/exp12")
        LIVE,TACT = OUT/"hear.json",OUT/"hear-tact.json"
        MODEL,SUFFIX = "compact12.1","-fixed"
    if args.op == "live":
        asyncio.run(capture(args.port))
    elif args.op == "tact":
        tact()
    else:
        check()
