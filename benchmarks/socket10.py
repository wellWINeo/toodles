"""Validate the web worker end-to-end on 48 WAVs, optionally with 0.5 s of leading silence."""
import asyncio
import hashlib

import aiohttp
from aiohttp.test_utils import TestServer

from benchmarks.asr8 import audio, errors, read, write
from benchmarks.asr10_offsets import prefix
from benchmarks.compare8 import assess, metrics
from benchmarks.validate10 import ROOT, OUT, load
from toodles.data import words
from toodles.server import create_app


async def request(client, origin, backend, tools, pcm=None):
    async with client.ws_connect(origin+"/api/stream",origin=origin) as ws:
        await ws.send_json(dict(type="start",lang="en",mode="sample" if pcm is None else "audio",
                                tools=tools,stt=backend,trace=True))
        response = await ws.receive_json(timeout=30)
        assert response["type"]=="ready",response
        if pcm is not None:
            for i in range(0,len(pcm),1600):
                await ws.send_bytes(pcm[i:i+1600])
            await ws.send_json(dict(type="end"))
        drafts,finals = [],[]
        async for message in ws:
            row = message.json()
            if row["type"]=="transcript":
                drafts.append(row["transcript"])
            elif row["type"]=="revision" and row["final"]:
                finals.append(row)
            else:
                assert row["type"]=="revision",row
        assert len(finals)==1 and drafts[-1]==finals[0]["transcript"]
        return finals[0]["transcript"],finals[0]["prediction"],len(drafts)


async def run():
    data = load()
    files = {str(r["uid"]):dict(path=ROOT/f"{r['row']}.wav") for r in data}
    inputs = audio(files)["vad"]
    results = {}
    async with TestServer(create_app()) as server, aiohttp.ClientSession() as client:
        origin = str(server.make_url("/")).rstrip("/")
        async with client.get(origin+"/api/catalog?lang=en") as response:
            tools = await response.json()
        for backend,name in (("gigaam","giga"),("kroko","kroko")):
            prior = read(ROOT/f"{name}.json")
            expected = read(OUT/"confirm.json")["records"][name]
            for gap in (0,500):
                rows = []
                for item,reference in zip(data,expected,strict=True):
                    key = str(item["uid"])
                    pcm = prefix(gap)+inputs[key]
                    text, prediction, count = await request(client,origin,backend,tools,pcm)
                    if gap==0:
                        assert hashlib.sha256(pcm).hexdigest()==prior[key]["pcm"]
                        assert text==prior[key]["text"] and prediction==reference["predicted"],key
                    ref = words(item["text"])
                    rows.append(dict(uid=item["uid"],words=len(ref),edits=errors(ref,words(text)),revisions=count,
                                     text_hash=hashlib.sha256(text.encode()).hexdigest(),prediction=prediction,
                                     **assess(dict(tools=tools,expected=item["expected"]),prediction)))
                stats = dict(**metrics(rows),wer=sum(r["edits"] for r in rows)/sum(r["words"] for r in rows),
                             verbatim=sum(r["edits"]==0 for r in rows))
                print(backend,gap,stats["wer"],stats["hits"],stats["neg_false"],stats["verbatim"],flush=True)
                results[f"{backend}-{gap}"] = dict(stats=stats,rows=rows)
    write(OUT/"socket.json",results)


if __name__=="__main__":
    asyncio.run(run())
