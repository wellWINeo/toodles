"""Replay held-out local commands in real time against a running Toodles WebSocket."""
import argparse
import asyncio
import base64
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np

from benchmarks.asr8 import checksum, errors, raw, read, write
from benchmarks import verify_ru6, verify_en6
from toodles.data import words

OUT = Path("results/exp11")
BACKENDS = {"ru": "ctc", "en": "gigaam"}
FRAME = 1600  # 50 ms mono PCM16 at 16 kHz, as in web/recorder.js.
REPEAT = (0, 1, 2, 8)


def choose(rows):
    """Round-robin by positive tool and four evenly spaced unsupported requests."""
    groups, negative = {}, []
    for row in rows:
        target = row["expected"]
        if target["status"] == "call":
            groups.setdefault(target["tool"], []).append(row)
        else:
            negative.append(row)
    positive = [group[i] for i in range(8) for group in groups.values() if len(group) > i][:8]
    if len(positive) != 8 or len(negative) < 4:
        raise ValueError("Too few recordings")
    return positive + [negative[round(i*(len(negative)-1)/3)] for i in range(4)]


def russian_audio():
    """Read the selected Golos PCM from the locked shards in the RU environment."""
    import soundfile as sf

    refs = {row["uid"]: row for row in read(verify_ru6.OUT)["rows"]}
    selected = choose(verify_ru6.locked())
    encoded = {}
    for shard, source in verify_ru6.shards():
        column = source.read(columns=["audio"])["audio"]
        for r in selected:
            uid = r["uid"]
            n, index = map(int, uid.split("-"))
            if n == shard:
                data = column[index].as_py()["bytes"]
                if sha256(data).hexdigest() != refs[uid]["audio_sha256"]:
                    raise ValueError(f"Changed Golos audio {uid}")
                x, rate = sf.read(io.BytesIO(data), dtype="int16")
                if rate != 16000 or x.ndim != 1:
                    raise ValueError(f"Expected 16 kHz mono Golos audio for {uid}")
                pcm = x.astype("<i2", copy=False).tobytes()
                encoded[uid] = base64.b64encode(pcm).decode()
    return encoded


def speech_end(pcm, db=-30):
    """End of last 20 ms window within 30 dB of peak RMS, on the full recording."""
    x = np.frombuffer(pcm, "<i2").astype(np.float32)/32768
    frames = np.pad(x, (0, -len(x)%320)).reshape(-1, 320)
    rms = np.sqrt(np.mean(frames**2, axis=1))
    active = np.flatnonzero(rms > max(.0005, float(rms.max()) * 10**(db/20)))
    if not len(active):
        raise ValueError("Silent recording")
    return min((int(active[-1])+1)*20, len(pcm)/32)


def inputs(lang, *, full=False):
    if lang == "ru":
        rows = choose(verify_ru6.locked())
        encoded = json.loads(subprocess.check_output(
            [".local/ru/venv/bin/python", "-B", "-m", "benchmarks.live11", "--extract-ru"]))
    else:
        frozen = read(verify_en6.OUT)
        plan = verify_en6.ROOT/"plan.json"
        if checksum(plan) != frozen["selection_sha256"]:
            raise ValueError("Changed SLURP plan")
        refs = {r["uid"]: r for r in frozen["samples"]}
        rows = choose(read(plan))
        encoded = {}
        for r in rows:
            path = verify_en6.ROOT/f"{r['row']}.wav"
            if checksum(path.with_suffix(".flac")) != refs[r["uid"]]["sha256"]:
                raise ValueError("Changed SLURP recording")
            r["reference"] = r["text"]
            encoded[str(r["uid"])] = base64.b64encode(raw(path)).decode()
    rendered = json.loads(subprocess.check_output(
        ["node", "benchmarks/asr8.mjs"], input=json.dumps(encoded).encode()))
    items = []
    for row in rows:
        key = str(row["uid"])
        original = base64.b64decode(encoded[key])
        pcm = base64.b64decode(rendered[key])
        if full:
            # Same recorder conversion at 16 kHz, but force end on the final
            # 50 ms packet. Check the prefix against the actual JS worklet.
            x = np.frombuffer(original, "<i2").astype(np.float64)
            y = np.where(x < 0, x, np.floor(x * (32767/32768) + .5))
            padded = y.astype("<i2").tobytes() + bytes(-len(original) % FRAME)
            overlap = min(len(padded), len(pcm))
            if padded[:overlap] != pcm[:overlap]:
                raise ValueError("Recorder mismatch in manual-end control")
            pcm = padded
        if not pcm or len(pcm)%FRAME:
            raise ValueError("Incomplete audio window")
        items.append(dict(uid=key, expected=row["expected"], reference=row["reference"],
                          speech_ms=speech_end(original), loud_ms=speech_end(original, -20),
                          source_ms=len(original)/32, pcm=pcm))
    return items


def renamed(tools, expected, *, functions=True, arguments=True, reverse=True):
    """Same descriptions and types, opaque function/field names and reverse order."""
    tools, expected = deepcopy(tools), deepcopy(expected)
    for i, t in enumerate(tools):
        p = t["parameters"]
        fields = {k: f"p{i}_{j}" if arguments else k for j,k in enumerate(p["properties"])}
        name = f"op{i}" if functions else t["name"]
        if t["name"] == expected.get("tool"):
            expected["tool"] = name
            expected["arguments"] = {fields[k]: v for k,v in expected["arguments"].items()}
        t["name"] = name
        p["properties"] = {fields[k]: v for k,v in p["properties"].items()}
        p["required"] = [fields[k] for k in p["required"]]
    return tools[::-1] if reverse else tools, expected


async def stream(client, origin, lang, tools, pcm):
    connected = perf_counter()
    async with client.ws_connect(origin+"/api/stream", origin=origin) as ws:
        await ws.send_json(dict(type="start", lang=lang, mode="audio", trace=True,
                                tools=tools, stt=BACKENDS[lang]))
        ready = await ws.receive_json(timeout=55)
        if ready["type"] != "ready":
            raise RuntimeError(ready)
        start = perf_counter()
        def ms():
            return (perf_counter()-start)*1000
        times = dict(ready_ms=(start-connected)*1000, vad_ms=len(pcm)/32)
        events = []

        async def send():
            lag = []
            for i in range(0, len(pcm), FRAME):
                due = (i+FRAME)/32
                await asyncio.sleep(max(0, (due-ms())/1000))
                await ws.send_bytes(pcm[i:i+FRAME])
                lag.append(ms()-due)
            times["end_ms"] = ms()
            await ws.send_json({"type": "end"})
            times["max_late_ms"] = max(lag)

        async def receive():
            async for msg in ws:
                at = ms()
                row = msg.json()
                if row["type"] not in ("transcript", "revision"):
                    raise RuntimeError(row)
                events.append(dict(row, at_ms=at))

        async with asyncio.timeout(60), asyncio.TaskGroup() as group:
            group.create_task(send())
            group.create_task(receive())
    return times, events


def record(item, times, events):
    row = item.copy()
    pcm = row.pop("pcm")
    reference = words(row.pop("reference"))
    finals = [e for e in events if e.get("final")]
    if len(finals) != 1 or finals[0] is not events[-1] or finals[0]["at_ms"] < times["end_ms"]:
        raise ValueError("Expected one final after end")
    final = finals[0]
    transcripts = [e for e in events if e["type"] == "transcript"]
    if not transcripts or transcripts[-1]["transcript"] != final["transcript"]:
        raise ValueError("Unmatched transcript")
    for event in events:
        if event["type"] == "revision" and event["transcript"] != transcripts[event["revision"]]["transcript"]:
            raise ValueError("Mismatched parser revision")
    row.update(times, pcm_sha256=sha256(pcm).hexdigest(), words=len(reference),
               edits=errors(reference, words(final["transcript"])), prediction=final["prediction"],
               final_ms=final["at_ms"], after_end_ms=final["at_ms"]-times["end_ms"],
               after_speech_ms=final["at_ms"]-row["speech_ms"])
    row["events"] = []
    for event in events:
        clean = event.copy()
        t = clean.pop("transcript")
        trace = clean.pop("trace", {})
        row["events"].append(dict(clean, text_sha256=sha256(t.encode()).hexdigest(),
                                  tokens=len(words(t)), reason=trace.get("reason")))
    return row


def phase(row, cutoff):
    """Events received strictly before the boundary. Never count promoted finals as drafts."""
    events = [e for e in row["events"] if e["at_ms"] < cutoff and not e.get("final")]
    text = [e for e in events if e["type"] == "transcript" and e["tokens"]]
    drafts = [e for e in events if e["type"] == "revision" and e["tokens"]]
    gold = row["expected"]
    calls = [e for e in drafts if e["prediction"]["status"] == "call"]
    correct = [e for e in calls if e["prediction"] == gold]
    route = [e for e in drafts if gold["status"] == "call"
             and e["prediction"].get("tool") == gold["tool"]]
    hints = [e for e in drafts if e.get("reason") == "prefix"]
    wrong_route = [e for e in drafts if e["prediction"].get("tool") and
                   e["prediction"]["tool"] != gold.get("tool")]
    def first(group):
        return group[0]["at_ms"] if group else None
    return dict(transcripts=len(text), drafts=len(drafts),
                first_text_ms=first(text), first_parser_ms=first(drafts),
                first_tool_ms=first(route), first_hit_ms=first(correct),
                hints=len(hints), correct_hint=any(e in route for e in hints),
                bad_route=bool(wrong_route),
                wrong_full=sum(e["prediction"] != gold for e in calls),
                exact_visible=bool(correct and correct[-1] is events[-1]))


def quantiles(values):
    valid = [x for x in values if x is not None]
    if not valid:
        return None
    return np.percentile(valid, [50,95]).round(2).tolist()


def summarize(rows):
    pos = [r for r in rows if r["expected"]["status"] == "call"]
    neg = [r for r in rows if r["expected"]["status"] == "no_call"]
    stats = dict(n=len(rows), supported=len(pos), unsupported=len(neg),
                 hits=sum(r["prediction"] == r["expected"] for r in pos),
                 false_calls=sum(r["prediction"]["status"] == "call" for r in neg),
                 wrong_full=sum(r["prediction"]["status"] == "call" and r["prediction"] != r["expected"] for r in pos),
                 rejected=sum(r["prediction"]["status"] == "no_call" for r in neg),
                 words=sum(r["words"] for r in rows), edits=sum(r["edits"] for r in rows),
                 verbatim=sum(r["edits"] == 0 for r in rows),
                 early_stop=sum(r["speech_ms"] > r["vad_ms"] for r in rows),
                 max_late_ms=max(r["max_late_ms"] for r in rows),
                 ready_ms=quantiles(r["ready_ms"] for r in rows),
                 after_end_ms=quantiles(r["after_end_ms"] for r in rows),
                 after_speech_ms=quantiles(r["after_speech_ms"] for r in rows),
                 complete_after_speech_ms=quantiles(r["after_speech_ms"] for r in rows if r["vad_ms"] >= r["speech_ms"]),
                 after_loud_ms=quantiles(r["final_ms"]-r["loud_ms"] for r in rows),
                 vad_pause_ms=quantiles(r["vad_ms"]-r["speech_ms"] for r in rows))
    for name in ("loud", "speech", "end"):
        cuts = [r["phase"][name] for r in rows]
        stats[name] = dict(
            with_text=sum(bool(p["transcripts"]) for p in cuts),
            with_parser=sum(bool(p["drafts"]) for p in cuts),
            drafts=sum(p["drafts"] for p in cuts),
            drafts_per_record=quantiles(p["drafts"] for p in cuts),
            route_seen=sum(p["first_tool_ms"] is not None for p in cuts),
            with_hint=sum(bool(p["hints"]) for p in cuts),
            correct_hint=sum(p["correct_hint"] for p in cuts),
            wrong_route_on_supported=sum(r["phase"][name]["bad_route"] for r in pos),
            route_on_unsupported=sum(r["phase"][name]["bad_route"] for r in neg),
            hit_seen=sum(p["first_hit_ms"] is not None for p in cuts),
            hit_visible=sum(p["exact_visible"] for p in cuts),
            wrong_full_on_supported=sum(bool(r["phase"][name]["wrong_full"]) for r in pos),
            false_calls_on_unsupported=sum(bool(r["phase"][name]["wrong_full"]) for r in neg),
            first_text_ms=quantiles(p["first_text_ms"] for p in cuts),
            first_parser_ms=quantiles(p["first_parser_ms"] for p in cuts),
            first_tool_ms=quantiles(p["first_tool_ms"] for p in cuts),
            first_hit_ms=quantiles(p["first_hit_ms"] for p in cuts))
    return stats


def finish(result, tag):
    stats = {}
    for lang in BACKENDS:
        sets = result["records"]
        base = f"{lang}-default"
        alias = f"{lang}-renamed"
        if len(sets[base]) != 12 or len(sets[alias]) != len(REPEAT):
            raise ValueError(f"Incomplete replay for {lang}")
        for key in (base,alias):
            for r in sets[key]:
                r["phase"] = {
                    "loud": phase(r, min(r["loud_ms"], r["vad_ms"])),
                    "speech": phase(r, min(r["speech_ms"], r["vad_ms"])),
                    "end": phase(r, r["end_ms"]),
                }
            stats[key] = summarize(sets[key])
        same = 0
        for i, b in zip(REPEAT, sets[alias], strict=True):
            a = sets[base][i]
            if a["pcm_sha256"] != b["pcm_sha256"] or a["uid"] != b["uid"]:
                raise ValueError("Unpaired renamed request")
            _, prediction = renamed(result["catalogs"][base], a["prediction"])
            same += prediction == b["prediction"]
        stats[alias]["same_result"] = same
    result["stats"] = stats
    if tag == "compact" and (OUT/"live-base.json").exists():
        base = read(OUT/"live-base.json")
        if result["catalogs"] != base["catalogs"] or result["backends"] != base["backends"]:
            raise ValueError("Mismatched WebSocket configuration")
        result["pairs"] = {name: compare(base["records"][name], rows)
                           for name, rows in result["records"].items()}
    if tag in ("verify","refine"):
        prior=read(OUT/"live-compact.json")
        assert prior["catalogs"]==result["catalogs"] and prior["backends"]==result["backends"]
        result["pairs"] = {name: compare(prior["records"][name], rows)
                           for name, rows in result["records"].items()}
        write(OUT.parent/"exp12"/("live.json" if tag=="verify" else "live-fixed.json"),result)
    else:
        write(OUT/f"live-{tag}.json", result)
    print(json.dumps(stats))


def compare(before, after):
    """Keep replay timing variation distinct from changes to the final prediction."""
    changed = []
    same_text = gained = lost = 0
    for a,b in zip(before, after, strict=True):
        if any(a[k] != b[k] for k in ("uid","pcm_sha256","expected","speech_ms","vad_ms")):
            raise ValueError("Unpaired replay inputs")
        same_text += a["events"][-1]["text_sha256"] == b["events"][-1]["text_sha256"]
        if a["prediction"] != b["prediction"]:
            changed.append(a["uid"])
        if a["expected"]["status"] == "call":
            gained += a["prediction"] != a["expected"] and b["prediction"] == b["expected"]
            lost += a["prediction"] == a["expected"] and b["prediction"] != b["expected"]
    return dict(n=len(before), same_text=same_text, changed=changed, gained=gained, lost=lost)


async def control(port, tag):
    """Recheck recordings where VAD stopped before the last active source window."""
    import aiohttp

    ref = read(log_path(tag))
    if ref["port"] != port:
        raise ValueError("Use the same server for the control")
    origin = f"http://127.0.0.1:{port}"
    rows = []
    async with aiohttp.ClientSession() as client:
        for lang in BACKENDS:
            key = f"{lang}-default"
            earlier = [r for r in ref["records"][key] if r["speech_ms"] > r["vad_ms"]]
            if not earlier:
                continue
            cases = {r["uid"]:r for r in inputs(lang, full=True)}
            for old in earlier:
                item = cases[old["uid"]]
                if sha256(item["pcm"][:int(old["vad_ms"]*32)]).hexdigest() != old["pcm_sha256"]:
                    raise ValueError("Changed original prefix")
                times, events = await stream(client, origin, lang, ref["catalogs"][key], item["pcm"])
                row = record(item, times, events)
                row["manual_end_ms"] = row.pop("vad_ms")
                row.update(lang=lang, earlier_vad_ms=old["vad_ms"], earlier_edits=old["edits"])
                rows.append(row)
                print(lang, row["uid"], old["edits"], row["edits"], flush=True)
    write(OUT/f"live-{tag}-control.json", rows)


async def replay_packets(lang, measured, vocab):
    """Run the same STT locally without pacing and verify the actual WebSocket final."""
    from toodles.adapter import CTCWords
    from toodles.pcm import SpeechWorker

    worker = SpeechWorker(lang, BACKENDS[lang])
    outputs = []
    try:
        for item, old in zip(inputs(lang), measured, strict=True):
            if old["uid"] != item["uid"] or old["pcm_sha256"] != sha256(item["pcm"]).hexdigest():
                raise ValueError("Changed audio")
            tokens, blank = await worker.start()
            adapter = None if blank is None else CTCWords(tokens, blank, vocab, lang)

            async def send():
                for i in range(0,len(item["pcm"]),FRAME):
                    await worker.send(item["pcm"][i:i+FRAME])
                await worker.finish()

            async def receive():
                text, matrix = "", None
                async for _, packet in worker.packets():
                    text, matrix = (packet,None) if adapter is None else adapter.push(packet)
                return text,matrix

            _, (text, matrix) = await asyncio.gather(send(), receive())
            if sha256(text.encode()).hexdigest() != old["events"][-1]["text_sha256"]:
                raise ValueError(f"Different final transcript: {old['uid']}")
            outputs.append((text,matrix))
    finally:
        await worker.close()
    return outputs


VARIANTS = {
    "default": dict(functions=False, arguments=False, reverse=False),
    "reverse": dict(functions=False, arguments=False),
    "fields": dict(functions=False, reverse=False),
    "functions": dict(arguments=False, reverse=False),
    "renamed": {},
}


def diagnose_group(session, name, options, tools, packets, measured):
    results = []
    for (text, soft), row in zip(packets, measured, strict=True):
        _, target = renamed(tools, row["expected"], **options)
        if name == "no_wake" and text.split()[0] in ("сбер","салют","джой","афина"):
            text = " ".join(text.split()[1:])
            soft = soft[1:]
        trace = {}
        pred = session.predict(text, soft, trace=trace)
        ranked = trace["candidates"]
        results.append(dict(uid=row["uid"], prediction=pred, expected=target,
                            reason=trace["reason"], best=ranked[0] if ranked else None))
    pos = [r for r in results if r["expected"]["status"]=="call"]
    neg = [r for r in results if r["expected"]["status"]=="no_call"]
    return dict(cut=session.selector.threshold, rows=results,
                ranked_first=sum((r["best"] or {}).get("name")==r["expected"]["tool"] for r in pos),
                correct_route=sum(r["prediction"].get("tool")==r["expected"]["tool"] for r in pos),
                hits=sum(r["prediction"]==r["expected"] for r in pos),
                wrong_full=sum(r["prediction"]["status"]=="call" and r["prediction"]!=r["expected"] for r in pos),
                rejected=sum(r["prediction"]["status"]=="no_call" for r in neg),
                false_calls=sum(r["prediction"]["status"]=="call" for r in neg))


async def diagnose():
    """Post-hoc analyses on checked final transcripts, no model updates or live server."""
    from toodles.compact11 import DEFAULT, Engine as Compact

    frozen = read(OUT/"live-compact.json")
    report = {}
    for lang in BACKENDS:
        tools = frozen["catalogs"][lang+"-default"]
        rows = frozen["records"][lang+"-default"]
        engine = Compact()
        packets = await replay_packets(lang, rows, engine.open(lang,tools).vocab)
        print(lang, "verified", len(packets), "final texts", flush=True)
        variants = dict(VARIANTS)
        if lang == "ru":
            variants["no_wake"] = variants["default"]
        files = sorted((DEFAULT/lang).glob("*"))
        report[lang] = dict(weights={str(p):checksum(p) for p in files if p.is_file()}, conditions={})
        for policy in ("mid","high","open"):
            report[lang]["conditions"][policy] = result = {}
            for name,options in variants.items():
                menu,_ = renamed(tools, {"status":"no_call"}, **options)
                session = engine.open(lang,menu)
                session.selector.threshold = session.selector.router.config["cuts"][policy]
                data = diagnose_group(session, name, options, tools, packets, rows)
                if policy=="mid" and name in ("default","renamed"):
                    actual = frozen["records"][lang+"-"+name]
                    by_id = {r["uid"]: r["prediction"] for r in data["rows"]}
                    if any(by_id[r["uid"]] != r["prediction"] for r in actual):
                        raise ValueError(f"Parser mismatch on {lang} {name}")
                result[name] = data
            print(lang,policy,[(k,r["hits"],r["false_calls"]) for k,r in result.items()],flush=True)
    write(OUT/"live-diagnosis.json",report)


async def run(port, tag):
    import aiohttp

    result = dict(port=port, backends=BACKENDS, catalogs={}, records={})
    for lang in BACKENDS:
        cases = inputs(lang)
        origin = f"http://127.0.0.1:{port}"
        async with aiohttp.ClientSession() as client:
            async with client.get(origin+f"/api/catalog?lang={lang}") as response:
                response.raise_for_status()
                expected_model = {"compact":"compact11","verify":"compact12","refine":"compact12.1","base":"v02"}[tag]
                if response.headers.get("X-Toodles-Model", "v02") != expected_model:
                    raise ValueError(f"Wrong model for --tag {tag}")
                base = await response.json()
            for variant, indices in (("default", range(len(cases))), ("renamed", REPEAT)):
                key = f"{lang}-{variant}"
                result["records"][key] = rows = []
                for i in indices:
                    case = cases[i].copy()
                    tools = base
                    if variant == "renamed":
                        tools, case["expected"] = renamed(base, case["expected"])
                    result["catalogs"][key] = tools
                    times, events = await stream(client, origin, lang, tools, case["pcm"])
                    row = record(case, times, events)
                    rows.append(row)
                    print(key, row["uid"], "voice/end/final", *[round(row[t]) for t in
                          ("speech_ms","end_ms","final_ms")], "events", len(events), flush=True)
    finish(result, tag)


def log_path(tag):
    if tag in ("verify","refine"):
        return OUT.parent/"exp12"/("live.json" if tag=="verify" else "live-fixed.json")
    return OUT/f"live-{tag}.json"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract-ru", action="store_true")
    parser.add_argument("--summarize", action="store_true")
    parser.add_argument("--control", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--tag", choices=("base", "compact", "verify", "refine"), default="base")
    args = parser.parse_args()
    if args.extract_ru:
        print(json.dumps(russian_audio()))
    elif args.summarize:
        finish(read(log_path(args.tag)), args.tag)
    elif args.control:
        asyncio.run(control(args.port, args.tag))
    elif args.diagnose:
        asyncio.run(diagnose())
    else:
        asyncio.run(run(args.port, args.tag))
