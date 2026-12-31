"""Experimental local demo. Run with python -m benchmarks.preview20."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path

from aiohttp import web

from toodles import server
from toodles.runtime import default_tools
from benchmarks.timer_preview import adapt_timer

# Swap only the candidate while retaining the shared speech and WebSocket pipeline.
VERSION = 32
PORT = 8769
LABEL = f"Compact {VERSION} · эксперимент"


def candidate():
    return import_module(f"benchmarks.pair{VERSION}").Engine()


class Preview(server.Demo):
    def open(self, lang, tools):
        session = super().open(lang, tools)
        if self.model == "compact32":
            adapt_timer(session, lang, tools)
        return session

    async def tools(self, request):
        lang = request.query.get("lang")
        if lang not in server.LANGUAGES:
            raise web.HTTPBadRequest()
        return web.json_response(await self.call(self.catalog, lang), headers={
            "X-Default-STT": self.en_stt if lang == "en" else "ctc",
            "X-Toodles-Model": self.model,
            "X-Toodles-Preview": "1",
        })


async def page(request):
    html = (server.ROOT / "web/index.html").read_text(encoding="utf-8")
    html = html.replace("Локальное демо", LABEL).replace(
        "</title>", f" · {LABEL}</title>").replace(
        "</head>", '  <script src="/preview.js" defer></script>\n</head>')
    # On a narrow display the header badge is hidden by the shared stylesheet.
    html = html.replace("Демо только предлагает", f"Compact {VERSION} только предлагает")
    return web.Response(text=html, content_type="text/html")


async def overlay(request):
    return web.FileResponse(Path(__file__).with_suffix(".js"))


def create_app(*, en_stt="gigaam"):
    demo = Preview(candidate, default_tools, server.SpeechWorker, en_stt, model=f"compact{VERSION}")
    app = web.Application(middlewares=[server.local_only], client_max_size=128 * 1024)
    for path in server.ASSETS:
        app.router.add_get(path, page if path == "/" else server.asset, allow_head=False)
    app.router.add_get("/preview.js", overlay, allow_head=False)
    app.router.add_get("/api/catalog", demo.tools, allow_head=False)
    app.router.add_get("/api/stream", demo.stream, allow_head=False)
    app.on_shutdown.append(demo.shutdown)
    app.on_cleanup.append(demo.cleanup)
    return app


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, choices=(20, 22, 24, 26, 28, 30, 32, 34), default=VERSION)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--en-stt", choices=server.EN_STT, default="gigaam")
    args = parser.parse_args()
    VERSION = args.version
    LABEL = f"Compact {VERSION} · эксперимент"
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    web.run_app(create_app(en_stt=args.en_stt), host=server.HOST, port=args.port,
                access_log=None, handler_cancellation=True)
