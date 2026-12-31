"""Build the static worker from the verified release and pinned Pyodide files."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from time import sleep
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
TARGET = ROOT / "site" / "engine"
RELEASE = ROOT / "results" / "exp32" / "compact32.zip"
DIGEST = "514437fde0ad1f5924db0e83f5a7abc45e626c6e376c7ba5b01982beadf02d96"
CDN = "https://cdn.jsdelivr.net/pyodide/v0.28.3/full/"
LICENSES = {
    "LICENSE-pyodide.txt": "https://raw.githubusercontent.com/pyodide/pyodide/0.28.3/LICENSE",
    "LICENSE-python.txt": "https://raw.githubusercontent.com/python/cpython/v3.13.2/LICENSE",
}
FILES = {
    "pyodide.js": "24a458425dcb4ea9836eb5ce26701d18cb769374e2b79247602ba605bf093278",
    "pyodide.asm.js": "b22e5831eade9ff10e6fe2c811c68688cd91f10154377b4f80debcf5bafa1e56",
    "pyodide.asm.wasm": "5effb6a1a6cc4a1a85bec4622701aa797c031e1de923cbbaf2ad47abdc4ab325",
    "pyodide-lock.json": "f6e6f42f451f42affbbcddb00e8c9a3278dcbf399f57aab9f3f568839a7ff4a6",
    "python_stdlib.zip": "71fee17f88a6260ec8c9c7c063533ee59c021fdc88a1ce76247378d3c4a35f4c",
    "numpy-2.2.5-cp313-cp313-pyodide_2025_0_wasm32.whl": "3db3c4f3e0448f4d62a85c262692f1260ccd8a91335442bd2442f21ffeddb558",
    "lzma-1.0.0-cp313-cp313-pyodide_2025_0_wasm32.whl": "18523e1b59a6acc64857615fb48718ed6666ad1a562abf6707541427d3b01ace",
    "LICENSE-pyodide.txt": "1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5",
    "LICENSE-python.txt": "78b12c3a81360b357002334f0e70ea0e92eebf7a9b358805c03c48484945f3bb",
}


def fetch(name):
    target = TARGET / name
    if target.exists() and sha256(target.read_bytes()).hexdigest() == FILES[name]:
        return
    for attempt in range(3):
        try:
            with urlopen(LICENSES.get(name, CDN + name), timeout=60) as response:
                data = response.read()
            break
        except OSError:
            if attempt == 2:
                raise
            sleep(attempt + 1)
    if sha256(data).hexdigest() != FILES[name]:
        raise ValueError(f"Invalid digest for {name}")
    target.write_bytes(data)


def build():
    if sha256(RELEASE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected the frozen bilingual Compact 32 ZIP")
    TARGET.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(fetch, FILES))
    # Keep the canonical archive intact. Only the worker sees this tiny subset
    # of the mlx interface, so a native installation cannot be shadowed.
    with ZipFile(TARGET / "backend.zip", "w") as archive:
        def add(name, data):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

        add("mlx/__init__.py", b"")
        for name in ("core.py", "nn.py", "utils.py"):
            add("mlx/" + name, (SOURCE / "numpy_backend" / name).read_bytes())
        for module in ("timer_preview", "pair38", "phrasing39", "live_adapter"):
            name = f"benchmarks/{module}.py"
            add(name, (ROOT / name).read_bytes())
        add("browser_runtime.py", (SOURCE / "runtime.py").read_bytes())
    copyfile(RELEASE, TARGET / RELEASE.name)
    for name in ("worker.js", "catalog.json", "NOTICE.txt"):
        copyfile(SOURCE / name, TARGET / name)
    copyfile(SOURCE / "engine.js", TARGET.parent / "engine.js")
    with ZipFile(next(TARGET.glob("numpy-*.whl"))) as numpy:
        (TARGET / "LICENSE-numpy.txt").write_bytes(numpy.read("numpy-2.2.5.dist-info/LICENSE.txt"))
    print("Compact 32 assets ready in site/engine/")


if __name__ == "__main__":
    build()
