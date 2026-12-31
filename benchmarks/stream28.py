"""Replay the two local speech samples and custom WebSocket tools with Compact 20 and 28.

Run from the repository root with .venv/bin/python -B -m benchmarks.stream28.
"""
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import time
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from benchmarks import preview20 as preview
from tests.test_preview20 import custom


OUT = Path("results/exp28/stream.json")
SCENARIOS = {
    "ru": (["установи", "установи яркость", "установи яркость экрана на 42 процента"],
           dict(status="call", tool="set_timer", arguments={"seconds": 600})),
    "en": (["set", "set the brightness", "set the brightness to 42 percent"],
           dict(status="call", tool="set_light", arguments={"room": "kitchen", "on": True})),
}


async def record(client, lang, tools, expected, phrases=None):
    mode = "text" if phrases else "audio"
    origin = str(client.make_url("/").origin())
    ws = await client.ws_connect("/api/stream", origin=origin)
    await ws.send_json(dict(type="start", mode=mode, lang=lang, tools=tools, trace=True))
    ready = await ws.receive_json(timeout=30)
    if ready != {"type": "ready"}:
        raise RuntimeError(ready)
    start = time.monotonic()
    events, drafts = [], []
    changed = asyncio.Event()

    def elapsed():
        return round((time.monotonic() - start) * 1000, 1)

    async def consume():
        async for message in ws:
            row = message.json()
            row["received_ms"] = elapsed()
            events.append(row)
            if row["type"] == "error":
                raise RuntimeError(row)
            if row["type"] == "revision" and not row["final"]:
                drafts.append(row)
                changed.set()

    read = asyncio.create_task(consume())
    hold = {}
    try:
        if phrases:
            for i, text in enumerate(phrases):
                changed.clear()
                await ws.send_json(dict(type="text", text=text))
                await asyncio.wait_for(changed.wait(), timeout=5)
                if drafts[-1]["revision"] != i or drafts[-1]["transcript"] != text:
                    raise ValueError(f"{lang}: unexpected text revision {drafts[-1]}")
        else:
            pcm = preview.server.sample_pcm(lang)
            boundary = len(pcm) * 4 // 5 // 2 * 2
            # Pace the prefix in 50 ms blocks. Keep the final fifth out of the
            # socket until we have received a draft for the incomplete signal.
            for i in range(0, boundary, 1600):
                stop = min(i + 1600, boundary)
                await asyncio.sleep(max(0, start + stop / 32000 - time.monotonic()))
                await ws.send_bytes(pcm[i:stop])
            boundary_at = elapsed()
            await asyncio.wait_for(changed.wait(), timeout=10)
            await asyncio.sleep(.25)  # drain already queued prefix updates
            if not drafts[0]["transcript"]:
                raise ValueError(f"{lang}: empty first audio revision")
            hold = dict(file=preview.server.SAMPLES[lang].name, sha256_pcm=sha256(pcm).hexdigest(),
                        duration_ms=len(pcm) / 32, held_after_ms=boundary / 32, held_at_ms=boundary_at,
                        draft_before_hold=drafts[0]["received_ms"] <= boundary_at,
                        before_tail=drafts[-1]["revision"], tail_sent_ms=elapsed())
            await ws.send_bytes(pcm[boundary:])
        end = elapsed()
        await ws.send_json(dict(type="end"))
        await asyncio.wait_for(read, timeout=10)
    finally:
        if not read.done():
            read.cancel()
            await asyncio.gather(read, return_exceptions=True)
        await ws.close()
    finals = [r for r in events if r.get("final")]
    if len(finals) != 1 or events[-1] != finals[0] or finals[0]["received_ms"] < end:
        raise ValueError(f"{lang}: expected exactly one final after end")
    final = finals[0]
    ts = {r["revision"]: r["audio_ms"] for r in events if r["type"] == "transcript"}
    for row in drafts + [final]:
        row["audio_ms"] = ts[row["revision"]]
    return dict(expected=expected, correct=final["prediction"] == expected, end_sent_ms=end,
                first=drafts[0]["revision"], **hold, events=events)


def summary(row):
    trace = row["trace"]
    scores = " ".join(f"{r['name']}:{r['score']:.3f}" for r in trace["candidates"])
    return f"{row['audio_ms']} {row['transcript']!r} {scores} / {trace.get('threshold')} -> {row['prediction']}"


async def run(version):
    rows = {}
    async with TestClient(TestServer(preview.create_app(), host="127.0.0.1")) as client:
        for lang, (phrases, expected) in SCENARIOS.items():
            reply = await client.get("/api/catalog?lang=" + lang)
            if reply.headers["X-Toodles-Model"] != f"compact{version}":
                raise RuntimeError(f"Incorrect preview version for {lang}")
            default = await reply.json()
            menu = custom(lang)
            result = rows[lang] = {"backend": reply.headers["X-Default-STT"]}
            if result["backend"] != ("ctc" if lang == "ru" else "gigaam"):
                raise RuntimeError(f"Unexpected STT backend for {lang}")
            brightness = dict(status="call", tool="my_screen", arguments={"amount": 42})
            probes = [
                ("sample", default, expected, None),
                ("custom", menu, brightness, phrases),
                ("missing", menu[1:], dict(status="no_call"), phrases[-1:]),
                ("single", menu[:1], brightness, phrases[-1:]),
            ]
            if lang == "en":
                probes.append(("corrected", default, expected, ["light up the lights in the kitchen"]))
            for name, tools, goal, texts in probes:
                row = result[name] = await record(client, lang, tools, goal, texts)
                print(version, lang, name, row["correct"], summary(row["events"][-1]), flush=True)
                if name == "sample":
                    for d in row["events"]:
                        if d["type"] == "revision" and not d["final"] and d["revision"] in (row["first"], row["before_tail"]):
                            print("  draft", summary(d), flush=True)
    return rows


async def main():
    result = {}
    for version in (20, 28):
        # Only change the selector used by the local preview inside this process.
        with patch.object(preview, "VERSION", version):
            result[version] = await run(version)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failed = [(v, lang, probe) for v, runs in result.items() for lang, rows in runs.items()
              for probe, row in rows.items() if probe != "backend" and not row["correct"]]
    if failed:
        raise SystemExit(f"Unexpected predictions: {failed}")


if __name__ == "__main__":
    asyncio.run(main())
