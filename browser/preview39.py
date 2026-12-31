"""Build and serve an isolated experimental copy of the static site on loopback."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist/preview39"


def build():
    subprocess.run([sys.executable, "-B", "tools/build_site.py"], cwd=ROOT, check=True)
    with ZipFile(ROOT / "dist/toodles-pages.zip") as release:
        release.extractall(OUT)
    engine = OUT / "engine"
    with ZipFile(engine / "backend.zip", "a", compression=ZIP_DEFLATED) as backend:
        for name in ("benchmarks/pair38.py", "benchmarks/phrasing39.py", "browser/runtime39.py"):
            backend.write(ROOT / name, "runtime39.py" if name.startswith("browser/") else name)

    def replace(name, old, new):
        path = OUT / name
        text = path.read_text()
        if text.count(old) != 1:
            raise RuntimeError(f"Unexpected {name} template")
        path.write_text(text.replace(old, new))

    replace("engine/worker.js", "from browser_runtime import predict", "from runtime39 import predict")
    replace("index.html", 'class="dash"></span>Compact 32', 'class="dash"></span>Compact 32 · Exp 39')
    replace("index.html", "string из одного слова", "string, включая короткие названия комнат и мест")
    replace("index.html", "single-word string", "string, including short room and place names")
    print(f"Experiment 39 built in {OUT}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--port", type=int, default=8739)
    args = parser.parse_args()
    build()
    if not args.build_only:
        handler = partial(SimpleHTTPRequestHandler, directory=str(OUT))
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()
