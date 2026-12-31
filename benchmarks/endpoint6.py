"""Loopback time after last detected speech. Use the actual browser JS on WAV."""
import argparse
import asyncio
import base64
import json
from pathlib import Path
import subprocess
import time

import aiohttp


async def run(port, repeats, output, trace=False):
    pcm = subprocess.check_output(["node", "benchmarks/endpoint6.mjs"])
    samples = [json.loads(row) for row in pcm.splitlines()]
    origin = f"http://127.0.0.1:{port}"
    results = []
    async with aiohttp.ClientSession() as session:
        for sample in samples:
            lang = sample["lang"]
            async with session.get(f"{origin}/api/catalog?lang={lang}") as res:
                res.raise_for_status()
                tools = await res.json()
            blocks = [base64.b64decode(b) for b in sample["blocks"]]
            for i in range(repeats):
                async with session.ws_connect(f"{origin}/api/stream", origin=origin) as ws:
                    await ws.send_json(dict(type="start", mode="audio", lang=lang, tools=tools, trace=trace))
                    ready = await ws.receive_json(timeout=30)
                    assert ready["type"] == "ready", ready
                    start = time.monotonic()

                    async def upload():
                        for j, block in enumerate(blocks, 1):
                            await asyncio.sleep(max(0, start + .05*j - time.monotonic()))
                            await ws.send_bytes(block)
                        end = time.monotonic() - start
                        await ws.send_json({"type": "end"})
                        return end

                    task = asyncio.create_task(upload())
                    events, hypotheses = [], []
                    async for msg in ws:
                        row = msg.json()
                        if trace and row["type"] == "transcript":
                            assert row["revision"] == len(hypotheses)
                            hypotheses.append((time.monotonic() - start, row))
                            continue
                        assert row["type"] == "revision", row
                        if trace:
                            assert hypotheses[row["revision"]][1]["transcript"] == row["transcript"]
                            assert len(row["trace"]["passes"]) == (4 if "tool" in row["prediction"] else 0)
                        events.append((time.monotonic() - start, row))
                    end = await task
                    last, reply = events[-1]
                    assert len(events) > 1 and sum(e["final"] for _, e in events) == 1
                    assert reply["final"] and last >= end
                    first = next(t for t, e in (hypotheses or events) if e["transcript"])
                    if trace:
                        assert len(hypotheses) == reply["revision"]+1
                        assert reply["trace"]["reason"] == "selected"
                        assert reply["trace"]["candidates"][0]["name"] == reply["prediction"]["tool"]
                    correct = (dict(tool="set_timer", arguments={"seconds": 600}) if lang=="ru"
                               else dict(tool="set_light", arguments={"room":"kitchen","on":True}))
                    row = dict(lang=lang, run=i, frames=len(blocks), last_voiced_ms=sample["lastVoice"]*1000,
                               first_text_ms=first*1000, end_ms=end*1000,
                               after_voice_ms=(last-sample["lastVoice"])*1000,
                               after_end_ms=(last-end)*1000, revisions=len(events), streaming=first<end,
                               hit=reply["prediction"]==dict(status="call", **correct),
                               prediction=reply["prediction"])
                    if trace:
                        row.update(hypotheses=len(hypotheses), first_prediction_ms=events[0][0]*1000)
                    print(lang, i, row["hit"], round(row["after_voice_ms"]), round(first*1000),
                          reply["transcript"], flush=True)
                    results.append(row)
    output.write_text(json.dumps(results,indent=2) + "\n")
    assert all(row["hit"] for row in results)
    assert all(row["streaming"] for row in results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--trace", action="store_true", help="Exercise the interactive UI protocol")
    parser.add_argument("--output", type=Path, default=Path("results/exp6/endpoint-release.json"))
    args = parser.parse_args()
    asyncio.run(run(args.port, args.repeats, args.output, args.trace))
