"""Local-only Toodles demo. Run with python -m toodles.server [--port 8765]."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
import wave

from aiohttp import web, WSMsgType
import numpy as np

from speech.pcm import EN_STT

from .adapter import CTCWords
from .data import LANGUAGES, LENGTH, words
from .infer3 import validate_tools
from .pcm import SpeechWorker
from .stream import AsyncSession


HOST = "127.0.0.1"
ROOT = Path(__file__).resolve().parents[1]
ASSETS = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css", "/recorder.js": "recorder.js"}
SAMPLES = {"ru": ROOT / ".local/ru/golos-0-736.wav", "en": ROOT / ".local/en/slurp-227.wav"}
BYTES_PER_SECOND = 32000
AUDIO_LIMIT = 20 * BYTES_PER_SECOND
MODEL_LABELS = {"classic": "v02", "compact": "compact11", "verify": "compact12", "refine": "compact12.1"}


class InvalidInput(ValueError):
    """Only these messages are safe to return to the client."""


@web.middleware
async def local_only(request, handler):
    port = request.transport.get_extra_info("sockname")[1]
    hosts = [h if port == 80 else f"{h}:{port}" for h in (HOST, "localhost")]
    host = request.headers.getall("Host", [])
    origins = request.headers.getall("Origin", [])
    if (len(host) != 1 or host[0].lower() not in hosts
            or ((origins or request.path == "/api/stream") and origins != ["http://" + host[0].lower()])):
        raise web.HTTPForbidden()
    response = await handler(request)
    if not response.prepared:
        response.headers.update({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                                 "X-Frame-Options": "DENY", "Cross-Origin-Resource-Policy": "same-origin"})
    return response


def parse(message):
    if message.type != WSMsgType.TEXT:
        raise InvalidInput("Ожидалось сообщение JSON.")
    try:
        data = json.loads(message.data)
    except (ValueError, RecursionError):
        raise InvalidInput("Не удалось прочитать JSON.") from None
    if not isinstance(data, dict):
        raise InvalidInput("Ожидался объект JSON.")
    return data


def configuration(message, en_stt):
    data = parse(message)
    lang, mode, tools = data.get("lang"), data.get("mode"), data.get("tools")
    if (data.get("type") != "start" or lang not in LANGUAGES
            or mode not in ("audio", "sample", "text")):
        raise InvalidInput("Укажите язык, режим и каталог в начале реплики.")
    backend = data.get("stt", en_stt if lang == "en" else "ctc")
    trace = data.get("trace", False)
    if backend not in (EN_STT if lang == "en" else ("ctc",)) or not isinstance(trace, bool):
        raise InvalidInput("Проверьте распознаватель и режим показа шагов.")
    try:
        validate_tools(tools)
        for tool in tools:
            entries = [(tool["name"], tool), *tool["parameters"]["properties"].items()]
            if any(len(name) > 128 or len(obj["description"]) > 1024 for name, obj in entries):
                raise InvalidInput("Имя длиннее 128 символов или описание длиннее 1024 символов.")
    except InvalidInput:
        raise
    except ValueError:
        raise InvalidInput("Некорректный каталог. Проверьте имена, описания и обязательные поля.") from None
    return lang, mode, tools, backend, trace


async def receive(ws):
    message = await ws.receive()
    if message.type in (WSMsgType.CLOSE, WSMsgType.CLOSING, WSMsgType.CLOSED):
        raise ConnectionError("Client disconnected")
    if message.type == WSMsgType.ERROR:
        raise InvalidInput("Сообщение повреждено или превышает ограничение размера.")
    return message


async def together(*coroutines):
    """Join all tasks or stop the other producers on the first failure."""
    tasks = [asyncio.create_task(coro) for coro in coroutines]
    try:
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def sample_pcm(lang):
    with wave.open(str(SAMPLES[lang]), "rb") as f:
        n = f.getnframes()
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (16000, 1, 2) or not 0 < 2*n <= AUDIO_LIMIT:
            raise ValueError("Invalid sample WAV")
        pcm = f.readframes(n)
        if len(pcm) != 2*n:
            raise ValueError("Truncated sample WAV")
        return pcm


class Demo:
    def __init__(self, engine_factory, catalog, worker_factory, en_stt, model="classic"):
        self.engine_factory = engine_factory
        self.catalog = catalog
        self.worker_factory = worker_factory
        self.en_stt = en_stt
        self.model = model
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="toodles")
        self.engine = None
        self.workers = {}
        self.active = None

    async def call(self, fn, *args):
        return await asyncio.get_running_loop().run_in_executor(self.executor, fn, *args)

    def open(self, lang, tools):
        if self.engine is None:
            self.engine = self.engine_factory()
        return self.engine.open(lang, tools)

    async def shutdown(self, app):
        if self.active is not None:
            await self.active.close(code=1001)

    async def cleanup(self, app):
        for worker in self.workers.values():
            await worker.close()
        await asyncio.to_thread(self.executor.shutdown, cancel_futures=True)

    async def tools(self, request):
        lang = request.query.get("lang")
        if lang not in LANGUAGES:
            raise web.HTTPBadRequest()
        return web.json_response(await self.call(self.catalog, lang),
                                 headers={"X-Default-STT": self.en_stt if lang == "en" else "ctc",
                                          "X-Toodles-Model": MODEL_LABELS[self.model]})

    async def stream(self, request):
        ws = web.WebSocketResponse(max_msg_size=128 * 1024, compress=False, timeout=2)
        await ws.prepare(request)
        error = None
        try:
            async with asyncio.timeout(10):
                lang, mode, tools, backend, trace = configuration(await receive(ws), self.en_stt)
            if self.active is not None:
                raise InvalidInput("Сервер уже обрабатывает команду. Завершите её и повторите попытку.")
            self.active = ws
            try:
                async with asyncio.timeout(60):
                    recognizer = await self.call(self.open, lang, tools)
                    await Utterance(self, ws, recognizer, backend, trace).run(lang, mode)
            finally:
                self.active = None
        except InvalidInput as exc:
            error = str(exc)
        except TimeoutError:
            error = "Время обработки истекло. Начните новую реплику."
        except ConnectionError:
            error = "Соединение с локальным обработчиком прервано."
        except Exception:
            request.app.logger.exception("Local recognition failed")
            error = "Ошибка локальной модели. Проверьте файлы модели и окружение выбранного языка."
        if error and not ws.closed:
            try:
                await ws.send_json({"type": "error", "message": error})
            except ConnectionError:
                pass
        await ws.close()
        return ws


class Utterance:
    def __init__(self, demo, ws, recognizer, backend, trace):
        self.demo = demo
        self.ws = ws
        self.recognizer = recognizer
        self.backend = backend
        self.trace = trace
        self.diagnostics = {}
        self.previews = {}
        self.transcripts = []
        self.timings = {}
        self.outbox = asyncio.Queue()
        self.session = AsyncSession(self.infer, self.outbox.put_nowait)
        self.aborted = False

    def predict(self, tokens, soft):
        start = time.perf_counter()
        details = {}
        if self.trace or self.demo.model!="classic":
            result = self.recognizer.predict(tokens, soft, trace=details)
        else:
            result = self.recognizer.predict(tokens, soft) if tokens else {"status": "no_call"}
        return result, (time.perf_counter() - start) * 1000, details

    async def infer(self, turn, revision, payload):
        if self.aborted:
            return {"status": "no_call"}
        try:
            result, elapsed, details = await self.demo.call(self.predict, *payload)
        except Exception as exc:
            self.outbox.put_nowait(exc)
            raise
        self.timings[revision] = elapsed
        if self.demo.model!="classic" and "preview" in details:
            self.previews[revision] = details.pop("preview")
        if self.trace:
            self.diagnostics[revision] = details
        return result

    async def publish(self):
        while True:
            event = await self.outbox.get()
            if isinstance(event, Exception):
                raise event
            if isinstance(event, dict):
                await self.ws.send_json(event)
                continue
            i = event.revision
            row = dict(type="revision", transcript=self.transcripts[i],
                       prediction=event.prediction, revision=i, final=event.final,
                       ms=round(self.timings[i], 3))
            if self.trace:
                row["trace"] = self.diagnostics[i]
            if not event.final and i in self.previews:
                hint = self.previews[i]
                row["prediction"] = dict(status="incomplete",tool=hint["name"],arguments={})
                if self.trace:
                    row["trace"] = dict(row["trace"],reason="prefix",threshold=hint["cut"],
                                        candidates=[dict(name=hint["name"],score=hint["score"])])
            await self.ws.send_json(row)
            if event.final:
                return

    async def revise(self, text, soft=None, *, audio_seconds=None):
        tokens = words(text) if soft is None else text.split()
        if len(tokens) > LENGTH or len(text) > 1024:
            raise InvalidInput("Команда слишком длинная. Допустимо до 24 слов и 1024 символов.")
        revision = len(self.transcripts)
        self.transcripts.append(text)
        if self.trace:
            # The STT may revise its answer again before inference finishes.
            # Surface every hypothesis without waiting for a model prediction.
            self.outbox.put_nowait(dict(type="transcript", revision=revision, transcript=text,
                                        audio_ms=None if audio_seconds is None else round(audio_seconds*1000)))
        await self.session.submit("demo", revision, (tokens, soft))

    async def listen_text(self):
        while True:
            data = parse(await receive(self.ws))
            if data.get("type") == "end":
                break
            text = data.get("text")
            if data.get("type") != "text" or not isinstance(text, str) or not text.strip():
                raise InvalidInput("Передайте текст текущей версии фразы.")
            if len(self.transcripts) >= 48:
                raise InvalidInput("Слишком много версий одной фразы.")
            await self.revise(text)
        await self.session.finish_turn("demo")

    async def listen_mic(self, worker):
        count = total = 0
        while True:
            message = await receive(self.ws)
            if message.type != WSMsgType.BINARY:
                if parse(message).get("type") == "end":
                    break
                raise InvalidInput("Ожидались данные PCM или конец записи.")
            count += 1
            total += len(message.data)
            if not message.data or count > 2048 or total > AUDIO_LIMIT:
                raise InvalidInput("Нужна запись PCM длительностью не более 20 секунд.")
            await worker.send(message.data)
        if total % 2:
            raise InvalidInput("Неполный отсчёт PCM16.")

    async def play_sample(self, worker, pcm):
        # Also notice an early browser cancellation while the sample is playing.
        incoming = asyncio.create_task(receive(self.ws))
        try:
            start = time.monotonic()
            for offset in range(0, len(pcm), 640):
                block = pcm[offset:offset + 640]
                due = start + (offset + len(block)) / BYTES_PER_SECOND
                done, _ = await asyncio.wait([incoming], timeout=max(0, due - time.monotonic()))
                if done:
                    incoming.result()
                    raise InvalidInput("Во время примера дополнительные данные не принимаются.")
                await worker.send(block)
        finally:
            incoming.cancel()
            await asyncio.gather(incoming, return_exceptions=True)

    async def send_audio(self, worker, sample):
        if sample is None:
            await self.listen_mic(worker)
        else:
            await self.play_sample(worker, sample)
        await self.session.finish_turn("demo")
        await worker.finish()

    async def receive_audio(self, worker, adapter):
        previous = None
        async for elapsed, packet in worker.packets():
            text, matrix = (packet, None) if adapter is None else adapter.push(packet)
            if (not text and not self.transcripts) or (self.transcripts and text == self.transcripts[-1]
                            and np.array_equal(matrix, previous)):
                continue
            previous = matrix
            await self.revise(text, matrix, audio_seconds=elapsed)

    async def collect(self, lang, mode):
        if mode == "text":
            await self.ws.send_json({"type": "ready"})
            await self.listen_text()
        else:
            key = (lang, self.backend)
            if key not in self.demo.workers:
                self.demo.workers[key] = self.demo.worker_factory(lang, self.backend)
            worker = self.demo.workers[key]
            try:
                tokens, blank = await worker.start()
                adapter = None if blank is None else CTCWords(tokens, blank, self.recognizer.vocab, lang)
                sample = await self.demo.call(sample_pcm, lang) if mode == "sample" else None
                await self.ws.send_json({"type": "ready"})
                await together(self.send_audio(worker, sample), self.receive_audio(worker, adapter))
            except BaseException:
                try:
                    await asyncio.wait_for(worker.reset(), timeout=3)
                except Exception:
                    await worker.close()
                raise
        if not self.transcripts:
            await self.revise("")
        # Promote the last revision, including a delayed STT flush, without
        # running inference a second time for the identical input.
        await self.session.submit("demo", len(self.transcripts) - 1, None, final=True)
        await self.session.drain()

    async def run(self, lang, mode):
        try:
            await together(self.collect(lang, mode), self.publish())
        finally:
            self.aborted = True
            # A native prediction already running in the executor cannot be
            # preempted. Do not let a stalled call defeat the WebSocket deadline.
            async with asyncio.timeout(2):
                await self.session.drain()


def _engine(normalize_timers=True, model="classic"):
    if model=="refine":
        from .fields12 import Engine
    elif model=="verify":
        from .compact12 import Engine
    elif model=="compact":
        from .compact11 import Engine
    else:
        from .runtime import Engine
    return Engine(normalize_timers=normalize_timers)


def _catalog(lang):
    from .runtime import default_tools
    return default_tools(lang)


async def asset(request):
    return web.FileResponse(ROOT / "web" / ASSETS[request.path])


def create_app(engine_factory=None, catalog=_catalog, worker_factory=None, *, en_stt="kroko",
               model="classic", normalize_timers=True):
    if model not in MODEL_LABELS:
        raise ValueError("Unknown demo model")
    factory = SpeechWorker if worker_factory is None else lambda lang, backend: worker_factory(lang)
    app = web.Application(middlewares=[local_only], client_max_size=128 * 1024)
    if engine_factory is None:
        def engine_factory():
            return _engine(normalize_timers, model)
    demo = Demo(engine_factory, catalog, factory, en_stt, model)
    for path in ASSETS:
        app.router.add_get(path, asset, allow_head=False)
    app.router.add_get("/api/catalog", demo.tools, allow_head=False)
    app.router.add_get("/api/stream", demo.stream, allow_head=False)
    app.on_shutdown.append(demo.shutdown)
    app.on_cleanup.append(demo.cleanup)
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--en-stt", choices=EN_STT, default="kroko")
    models = parser.add_mutually_exclusive_group()
    parser.set_defaults(model="classic")
    models.add_argument("--compact", action="store_const", const="compact", dest="model",
                        help="Load the standalone experiment 11 weights")
    models.add_argument("--verify", action="store_const", const="verify", dest="model",
                        help="Use the experiment 12 description-only verifier")
    models.add_argument("--refine", action="store_const", const="refine", dest="model",
                        help="Use experiment 12 with the follow-up field corrections")
    parser.add_argument("--no-timer-normalization", action="store_true",
                        help="Use the original v0.2 duration handling")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    web.run_app(create_app(model=args.model, normalize_timers=not args.no_timer_normalization,
                           en_stt=args.en_stt), host=HOST, port=args.port,
                access_log=None, handler_cancellation=True)

