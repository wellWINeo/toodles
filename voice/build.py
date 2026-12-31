"""Package the two pinned Vosk models and their worker for static hosting."""
import base64
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import tarfile
import urllib.request
import zipfile


HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / ".local/voice"
OUT = HERE.parent / "site/voice"
PART = 23 * 1024 * 1024
BROWSER = ("https://registry.npmjs.org/vosk-browser/-/vosk-browser-0.0.8.tgz",
           "fd16fc7e64c935d7a79cf07c8f67d84232b6485376a59144af8a234979a9a4b4")
MODELS = {
    "en": ("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
           "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"),
    "ru": ("https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip",
           "961d5ff98a17f4aa6de69864d0aa71fa5bac682301d2b5d17a3f24c5c99a46d4"),
}


def obtain(url, expected):
    dest = CACHE / url.split("/")[-1]
    if not dest.exists():
        print(f"Downloading {dest.name}", flush=True)
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected download for {dest.name}")
        dest.write_bytes(data)
    if hashlib.sha256(dest.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected cache entry {dest}. Remove it to retry.")
    return dest


def worker():
    # Keep the original WASM bytes and the worker's message protocol. The
    # published UMD wrapper is a redundant second base64 encoding of this file.
    with tarfile.open(obtain(*BROWSER)) as package:
        script = package.extractfile("package/dist/vosk.js").read()
    payload = re.search(rb"var WorkerFactory = createBase64WorkerFactory\('([^']+)", script)
    js = base64.b64decode(payload[1], validate=True).decode()
    # Blob URLs are unique. Persistent IDBFS would duplicate the full model
    # on every visit. Let the browser cache the immutable HTTP chunks instead.
    # Use static Embind closures under the site's Content Security Policy.
    replacements = {
        'this.Vosk.FS.mount(this.Vosk.IDBFS, {}, storagePath);': '',
        'return this.Vosk.syncFilesystem(true);': '',
        'return this.Vosk.syncFilesystem(false);': '',
        'this.logger.debug(JSON.stringify(message));': '',
        js[js.index('function createNamedFunction('):js.index('var emval_free_list=')]:
            (HERE / 'bindings.js').read_text(),
        js[js.index('function craftInvokerFunction('):js.index('function heap32VectorToArray(')]: '',
        js[js.index('function __emval_get_method_caller('):js.index('function __emval_incref(')]: '',
    }
    for old, new in replacements.items():
        if js.count(old) != 1:
            raise ValueError("Unexpected vosk-browser worker")
        js = js.replace(old, new)
    header = ("// Adapted from vosk-browser 0.0.8 (Apache-2.0). Toodles removed persistent\n"
              "// model storage, dynamic functions and PCM debug logging. See NOTICE.txt.\n")
    (OUT / "vosk-worker.js").write_text(header + js)


def model(lang, source):
    # vosk-browser expects a gzip-compressed tar with a single top-level folder.
    buf = io.BytesIO()
    with zipfile.ZipFile(source) as archive, gzip.GzipFile(
            fileobj=buf, mode="wb", mtime=0, compresslevel=6) as gz, tarfile.open(
            mode="w|", fileobj=gz, format=tarfile.USTAR_FORMAT) as tar:
        for info in archive.infolist():
            entry = tarfile.TarInfo(info.filename)
            if info.is_dir():
                # The Wasm extractor requires explicit parent directory entries.
                entry.type = tarfile.DIRTYPE
                entry.mode = 0o755
                tar.addfile(entry)
                continue
            entry.size = info.file_size
            with archive.open(info) as file:
                tar.addfile(entry, file)
    payload = buf.getvalue()
    parts = []
    digest = hashlib.sha256(payload).hexdigest()
    for i in range(0, len(payload), PART):
        name = f"{lang}-{digest[:16]}-{i // PART}.bin"
        (OUT / name).write_bytes(payload[i:i + PART])
        parts.append(name)
    print(f"{lang} {len(payload):,} bytes in {len(parts)} parts")
    return {"size": len(payload), "parts": parts, "sha256": digest}


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    worker()
    manifest = {lang: model(lang, obtain(*src)) for lang, src in MODELS.items()}
    (OUT / "models.json").write_text(json.dumps(manifest, indent=2) + "\n")
    current = {name for entry in manifest.values() for name in entry["parts"]}
    for chunk in OUT.glob("*.bin"):
        if re.fullmatch(r"(en|ru)-[0-9a-f]{16}-[0-9]+\.bin", chunk.name) and chunk.name not in current:
            chunk.unlink()
    for name in ("voice.js", "capture.js", "NOTICE.txt", "EMSCRIPTEN-LICENSE.txt"):
        shutil.copyfile(HERE / name, OUT / name)
    shutil.copyfile(HERE.parent / "notices/Apache-2.0.txt", OUT / "Apache-2.0.txt")


if __name__ == "__main__":
    main()
