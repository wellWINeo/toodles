"""Loopback preview using real decoder weights, custom schemas and live revisions."""
from pathlib import Path
import unittest

from aiohttp import WSServerHandshakeError, WSMsgType
from aiohttp.test_utils import TestClient,TestServer

from benchmarks import preview20 as preview


def custom(lang):
    ru=lang=="ru"
    return [
        dict(name="my_screen",description="Установить яркость экрана в процентах" if ru else
             "Set the screen brightness in percent",
             parameters=dict(type="object",required=["amount"],properties=dict(
                 amount=dict(type="integer",description="Яркость в процентах" if ru else "Brightness in percent")))),
        dict(name="my_clock",description="Узнать местное время" if ru else "Get the current time",
             parameters=dict(type="object",required=[],properties={}))
    ]


class PreviewTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client=TestClient(TestServer(preview.create_app(),host="127.0.0.1"))
        self.addAsyncCleanup(self.client.close)
        await self.client.start_server()
        self.origin=str(self.client.make_url("/").origin())

    async def test_preview_asset_and_origin(self):
        page=await (await self.client.get("/")).text()
        self.assertIn(preview.LABEL,page)
        self.assertLess(page.index("/app.js"),page.index("/preview.js"))
        for path in ("/app.js","/recorder.js","/style.css"):
            response=await self.client.get(path)
            self.assertEqual(await response.read(),Path("web"+path).read_bytes())
        response=await self.client.get("/preview.js")
        self.assertIn("candidate.independent",await response.text())
        for lang,backend in (("ru","ctc"),("en","gigaam")):
            response=await self.client.get("/api/catalog?lang="+lang)
            self.assertEqual(response.headers["X-Toodles-Model"],f"compact{preview.VERSION}")
            self.assertEqual(response.headers["X-Default-STT"],backend)
            self.assertEqual(await response.json(),preview.default_tools(lang))
        self.assertEqual((await self.client.get("/api/catalog?lang=fr")).status,400)
        with self.assertRaises(WSServerHandshakeError):
            await self.client.ws_connect("/api/stream",origin="http://not-local.invalid")

    async def submit(self,lang,menu,phrases):
        ws=await self.client.ws_connect("/api/stream",origin=self.origin)
        await ws.send_json(dict(type="start",mode="text",lang=lang,tools=menu,trace=True))
        self.assertEqual(await ws.receive_json(timeout=15),dict(type="ready"))
        for i,text in enumerate(phrases):
            await ws.send_json(dict(type="text",text=text))
            row=await ws.receive_json(timeout=5)
            self.assertEqual(row,dict(type="transcript",transcript=text,revision=i,audio_ms=None))
            draft=await ws.receive_json(timeout=5)
            self.assertEqual((draft["type"],draft["revision"],draft["final"]),("revision",i,False))
            candidates = draft["trace"]["candidates"]
            self.assertEqual(len(candidates), min(3, len(menu)))
            self.assertEqual(len({c["name"] for c in candidates}), len(candidates))
            self.assertLessEqual({c["name"] for c in candidates}, {t["name"] for t in menu})
        await ws.send_json(dict(type="end"))
        final=await ws.receive_json(timeout=5)
        self.assertEqual(final,dict(draft,final=True))
        self.assertEqual((await ws.receive(timeout=5)).type,WSMsgType.CLOSE)
        return final

    async def test_minute_timer_in_live_catalog(self):
        menu = preview.default_tools("en")
        for text, seconds in (("set timer for fifteen minutes", 900),
                              ("set a timer for 15 minutes", 900),
                              ("start a timer for twenty five minutes", 1500),
                              ("set a timer for one minute", 60),
                              ("set a timer for thirty seconds", 30),
                              ("set a timer for an hour and five minutes", 3900)):
            with self.subTest(text=text):
                final = await self.submit("en", menu, ["set", "set timer", text])
                self.assertEqual(final["transcript"], text)
                self.assertEqual(final["prediction"], dict(status="call", tool="set_timer",
                                                           arguments={"seconds": seconds}))
                if text == "set timer for fifteen minutes":
                    self.assertEqual(final["trace"]["input"], text)
                    self.assertEqual(final["trace"]["query"], "set timer for 900 seconds")

    async def test_timer_field_units(self):
        command = "set timer for fifteen minutes"
        timer = preview.default_tools("en")[0]
        for unit, value, query in (("seconds", 900, "set timer for 900 seconds"),
                                   ("minutes", 15, command)):
            with self.subTest(unit=unit):
                tool = dict(timer, name="my_countdown", parameters=dict(
                    type="object", required=["length"], properties=dict(
                        length=dict(type="integer", description=f"Duration in {unit}"))))
                result = await self.submit("en", [tool], [command])
                self.assertEqual(result["trace"]["query"], query)
                self.assertEqual(result["prediction"], dict(status="call", tool="my_countdown",
                                                            arguments={"length": value}))
                pair = await self.submit("en", [tool, timer], [command])
                self.assertEqual(pair["trace"]["query"], command)

    async def test_timer_missing_or_withdrawn(self):
        menu = preview.default_tools("en")
        command = "set timer for fifteen minutes"
        missing = [t for t in menu if t["name"] != "set_timer"]
        result = await self.submit("en", missing, [command])
        self.assertEqual(result["prediction"], {"status": "no_call"})
        for text in (command + " never mind", "cancel the timer for fifteen minutes",
                     "add fifteen minutes to the timer", "set an alarm for fifteen minutes",
                     "set timer for five minutes or ten minutes"):
            with self.subTest(text=text):
                result = await self.submit("en", menu, [command, text])
                self.assertEqual(result["prediction"], {"status": "no_call"})
                self.assertEqual(result["trace"]["query"], text)

    async def test_live_custom_tools_and_refusal(self):
        for lang,phrases in (("ru",["установи","установи яркость","установи яркость экрана на 42 процента"]),
                             ("en",["set","set the brightness","set the brightness to 42 percent"])):
            menu=custom(lang)
            final=await self.submit(lang,menu,phrases)
            self.assertEqual(final["prediction"],dict(status="call",tool="my_screen",arguments={"amount":42}))
            trace=final["trace"]
            self.assertEqual(trace["reason"],"selected")
            self.assertEqual(len(trace["passes"]),4)
            self.assertGreaterEqual(trace["candidates"][0]["score"],trace["threshold"])
            self.assertIn("independent",trace["candidates"][0])
            self.assertIn("no_call_score",trace)
            other=await self.submit(lang,menu[1:],phrases[-1:])
            self.assertEqual(other["prediction"],dict(status="no_call"))
            self.assertEqual(other["trace"]["pair_null"],trace["pair_null"])
            self.assertEqual(other["trace"]["candidates"][0]["independent"],
                             trace["candidates"][1]["independent"])
            self.assertEqual(other["trace"]["contrast_weight"],0)

    @unittest.skipUnless(all(p.is_file() for p in (*preview.server.SAMPLES.values(),
        Path(".local/ru/model.safetensors"),Path(".local/ru/venv/bin/python"))),"Requires local GigaAM and speech samples")
    async def test_real_pcm_revises_before_end(self):
        for lang,tool,arguments in (("ru","set_timer",{"seconds":600}),
                                     ("en","set_light",{"room":"kitchen","on":True})):
            ws=await self.client.ws_connect("/api/stream",origin=self.origin)
            await ws.send_json(dict(type="start",mode="audio",lang=lang,trace=True,
                                    tools=preview.default_tools(lang)))
            self.assertEqual(await ws.receive_json(timeout=30),dict(type="ready"))
            pcm=preview.server.sample_pcm(lang)
            boundary=len(pcm)*4//5//2*2
            # Hold the last fifth of the signal until a real model draft arrives.
            for i in range(0,boundary,1600):
                await ws.send_bytes(pcm[i:min(i+1600,boundary)])
            while True:
                event=await ws.receive_json(timeout=10)
                if event["type"]=="revision":
                    self.assertFalse(event["final"])
                    self.assertTrue(event["transcript"])
                    break
                self.assertEqual(event["type"],"transcript")
            await ws.send_bytes(pcm[boundary:])
            await ws.send_json(dict(type="end"))
            replies=[m.json() async for m in ws]
            self.assertEqual(sum(r.get("final",False) for r in replies),1)
            final=replies[-1]
            self.assertTrue(final["final"])
            self.assertEqual(final["prediction"],dict(status="call",tool=tool,arguments=arguments))
