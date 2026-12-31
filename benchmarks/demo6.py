"""Loopback acceptance test against the running demo. Does not access a microphone."""
import argparse
import asyncio
import json
from pathlib import Path
import time
import wave
import aiohttp


async def run(port, output, extended):
    origin=f"http://127.0.0.1:{port}"
    results=[]
    async with aiohttp.ClientSession() as session:
        async def test(lang,mode,expected,text="",modify=False):
            async with session.get(f"{origin}/api/catalog?lang={lang}") as res:
                res.raise_for_status()
                tools=await res.json()
            if modify:
                timer=tools[0]
                timer.update(name="my_countdown",parameters=dict(type="object",required=["value"],
                    properties={"value":dict(type="integer",description="длительность в минутах" if lang=="ru" else "duration in minutes")}))
            async with session.ws_connect(f"{origin}/api/stream",origin=origin) as ws:
                await ws.send_json(dict(type="start",mode=mode,lang=lang,tools=tools))
                header=await ws.receive_json(timeout=30)
                assert header["type"]=="ready",header
                start=time.monotonic()
                async def upload():
                    if mode=="sample":
                        return
                    if mode=="text":
                        for i in range(len(text.split())):
                            await ws.send_json(dict(type="text",text=" ".join(text.split()[:i+1])))
                            await asyncio.sleep(.075)
                    else:
                        filename=".local/ru/golos-0-736.wav" if lang=="ru" else ".local/en/slurp-227.wav"
                        with wave.open(filename,"rb") as wav:
                            while chunk:=wav.readframes(800):
                                await ws.send_bytes(chunk)
                                await asyncio.sleep(.05)
                    await ws.send_json(dict(type="end"))
                task=asyncio.create_task(upload())
                records=[]
                async for msg in ws:
                    row=msg.json()
                    assert row["type"]=="revision",row
                    records.append({**row,"elapsed":round(time.monotonic()-start,3)})
                await task
                assert len(records)>1 and sum(r["final"] for r in records)==1 and records[-1]["final"], records
                assert all(i["revision"]<=j["revision"] for i,j in zip(records,records[1:]))
                assert records[-1]["prediction"] == expected, (expected, records[-1])
                result=dict(lang=lang,mode=mode,custom=modify,n=len(records),events=records)
                results.append(result)
                print(lang,mode,modify,len(records),records[-1]["transcript"],records[-1]["prediction"],flush=True)
        for lang in ("ru","en"):
            timer="поставь таймер на пять минут" if lang=="ru" else "set a timer for five minutes"
            def call(tool, **args):
                return dict(status="call", tool=tool, arguments=args)
            await test(lang,"text",call("set_timer", seconds=300),timer)
            await test(lang,"text",call("my_countdown", value=5),timer,True)
            await test(lang,"text",call("set_timer", seconds=120),
                       timer+(" нет на две" if lang=="ru" else " actually make it two"))
            await test(lang,"text",dict(status="no_call"),
                       timer+(" нет отмени" if lang=="ru" else " cancel that"))
            target = (call("set_timer", seconds=600) if lang=="ru"
                      else call("set_light", room="kitchen", on=True))
            await test(lang,"sample",target)
            await test(lang,"audio",target)
            if extended:
                await test(lang,"text",call("set_timer", seconds=3900),
                           "поставь таймер на один час и пять минут" if lang=="ru"
                           else "set a timer for one hour and five minutes")
    output.write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",default=8765,type=int)
    p.add_argument("--output",type=Path,default=Path("results/exp6/demo-release.json"))
    p.add_argument("--extended",action="store_true")
    args=p.parse_args()
    asyncio.run(run(args.port, args.output, args.extended))
