"""Build the model upload from an allowlist. Publishing requires --publish."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.check_release import ARCHIVE, verify_files

OUT = ROOT / "dist"
NAME = "toodles-compact-32"


def build(folder):
    verify_files()
    doc = json.loads((ARCHIVE.parent / "frozen.json").read_text())
    payload = {"README.md": ROOT / "hub/README.md", "compact32.zip": ARCHIVE}
    for path in ["NOTICE.txt", "notices/Apache-2.0.txt", "notices/E5.txt", *doc["sizes"]]:
        payload[path] = ROOT / path
    if (ROOT / "LICENSE").is_file():
        payload["LICENSE"] = ROOT / "LICENSE"
    sums = []
    for path, source in sorted(payload.items()):
        dest = folder / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, dest)
        sums.append(f"{sha256(dest.read_bytes()).hexdigest()}  {path}")
    (folder / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    OUT.mkdir(exist_ok=True)
    with ZipFile(OUT / "toodles-hub.zip", "w", compression=ZIP_DEFLATED) as archive:
        for path in [*payload, "SHA256SUMS"]:
            archive.write(folder / path, path)
    print("Prepared dist/toodles-hub.zip")


def publish(folder):
    from huggingface_hub import HfApi, ModelCard
    api = HfApi()
    user = api.whoami()["name"]
    repo = f"{user}/{NAME}"
    ModelCard.load(folder / "README.md").validate()
    # Do not silently overwrite an existing repository under this account.
    api.create_repo(repo_id=repo, repo_type="model", private=False, exist_ok=False)
    api.upload_folder(repo_id=repo, repo_type="model", folder_path=folder,
                      commit_message="Release Toodles Compact 32 for English and Russian")
    info = api.model_info(repo)
    expected = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    if info.private or not expected.issubset({s.rfilename for s in info.siblings}):
        raise RuntimeError("The uploaded model repository is incomplete or private")
    (OUT / "hub-id.txt").write_text(repo + "\n")
    print(f"https://huggingface.co/{repo}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Create a public model on the signed-in personal account")
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        build(Path(work))
        if args.publish:
            publish(Path(work))
