"""Build the Pages site and a comparison archive for GitHub Actions."""
from hashlib import sha256
import os
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
SITE = ROOT / "site"


def build():
    revision = os.getenv("CF_PAGES_COMMIT_SHA") or os.getenv("GITHUB_SHA", "")
    if re.fullmatch(r"[a-f0-9]{40}", revision):
        print("Source commit:", revision, flush=True)

    for component in ("browser", "voice"):
        subprocess.run([sys.executable, "-B", str(ROOT / component / "build.py")], check=True, cwd=ROOT)
    OUT.mkdir(exist_ok=True)
    (SITE / "notices").mkdir(exist_ok=True)
    for name in ("NOTICE.txt", "notices/Apache-2.0.txt", "notices/E5.txt"):
        copyfile(ROOT / name, SITE / name)
    if (ROOT / "LICENSE").is_file():
        copyfile(ROOT / "LICENSE", SITE / "LICENSE.txt")

    # Keep the checked-in model link unless this checkout published a new copy.
    hub = OUT / "hub-id.txt"
    if hub.is_file():
        repo = hub.read_text().strip()
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]*/toodles-compact-32", repo):
            raise ValueError("Invalid Hub model ID")
        index = SITE / "index.html"
        content = index.read_text()
        content = re.sub(r'<a id="hub" href="[^"]+"><span[^>]*>[^<]+</span>',
                         f'<a id="hub" href="https://huggingface.co/{repo}"><span>Hugging Face</span>', content)
        index.write_text(content)
    files = sorted(p for p in SITE.rglob("*") if p.is_file() and p.name != ".DS_Store")
    # ZIP metadata such as file timestamps differs between independent builds.
    # Log the same fingerprint in Pages and Actions for identical site contents.
    contents = sha256()
    for path in files:
        if path.is_symlink() or any(part.startswith(".") for part in path.relative_to(SITE).parts):
            raise ValueError(f"Unexpected site file {path}")
        if path.stat().st_size > 25 * 1024**2:
            raise ValueError(f"File too large for Cloudflare Pages: {path.name}")
        contents.update(path.relative_to(SITE).as_posix().encode("utf-8") + b"\0")
        contents.update(sha256(path.read_bytes()).digest())
    print("Static site SHA-256:", contents.hexdigest(), flush=True)
    output = OUT / "toodles-pages.zip"
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(SITE))
    print(f"{len(files)} static assets, {output.name} ({output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
