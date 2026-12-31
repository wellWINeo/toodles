"""English route-only comparison of s6-route and s6-route7-nano on exp42 fresh.

Reproduce from the repository root with Git, Rust and the project environment:

    git clone https://github.com/maxgfr/skycmd.git .local/s6/sky
    git -C .local/s6/sky checkout --detach 5f3436ce856a150b4e2d19891eb161474be2e856
    (cd .local/s6/sky && cargo build --locked --release -p sky-infer --bin sky-route)
    python -m benchmarks.sky43 --fetch

The --fetch flag downloads missing GGUF files only. Reruns work offline.
Only fresh has complete catalogs within the seven-tool limit. No tool is pruned.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from benchmarks.compare8 import digest, save
from benchmarks.kmini43 import grouped
from benchmarks.peers42 import digest_ordered, verified
from tools.check_release import fingerprint

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".local/s6"
SRC = CACHE / "sky"
RUNTIME = "5f3436ce856a150b4e2d19891eb161474be2e856"
NONE = "none of these tools fits the request"
MODELS = {
    "sky3": ("maxgfr/s6-route", "a8af01357ea67e2be0cbf14ee3338091c449704b", {
        "s6-route-nano.gguf": "a124dfe86f76e9547db98edc03351f66908617ae2be3f5a4f423a876b7956c82",
        "s6-route-embed.gguf": "c53fb76dc8a56a696d859e80b7383d7e9db168e54c024525f220851fbacda67a",
    }),
    "sky7": ("maxgfr/s6-route7-nano", "1b4f41cc1f01776df65c6d6cb6f3b54444634621", {
        "s6-route7-nano.gguf": "5fbe51b451023730c0517254eed43ce5c96c9a2384563bca6d8ddac3b77c7a9d",
        "s6-route7-embed.gguf": "717dc3d89f096d063de9af52636fdafca834c53d484ecde533d2043047e7dafd",
    }),
}


def weights(repo, revision, checksums, fetch):
    for name, checksum in checksums.items():
        path = CACHE / name
        if fetch and not path.exists():
            with urlopen(f"https://huggingface.co/{repo}/resolve/{revision}/{name}", timeout=90) as response:
                data = response.read()
            if sha256(data).hexdigest() != checksum:
                raise ValueError(f"Bad download: {name}")
            path.write_bytes(data)
        if digest(path) != checksum:
            raise ValueError(f"Unexpected SHA-256 for {path}")
    return [CACHE / name for name in checksums]


def slate(i, row):
    if not 1 <= len(row["tools"]) <= 7:
        raise ValueError("S6 requires one to seven tools")
    options = []
    for tool in row["tools"]:
        # Match sky_data::route::cut_description. All fresh descriptions fit.
        desc = " ".join(tool["description"].split())
        first = re.split(r"(?<=[.!?]) ", desc, maxsplit=1)[0]
        short = " ".join(first.split()[:30])
        options.append(f"{tool['name']}: {short}" if short else tool["name"])
    return dict(uid=i, state="User: " + row["text"], opts=options + [NONE])


def infer(rows, model, embed):
    with TemporaryDirectory() as temp:
        slates, output = Path(temp) / "slates.jsonl", Path(temp) / "output.jsonl"
        slates.write_text("".join(json.dumps(slate(i, row)) + "\n" for i, row in enumerate(rows)))
        cmd = [SRC / "target/release/sky-route", "fuse", "--model", model, "--embed", embed,
               "--slates", slates, "--out", output]
        # The CLI's accuracy expects gold targets, which are deliberately withheld.
        meta = json.loads(subprocess.check_output(cmd))
        outputs = [json.loads(line) for line in output.read_text().splitlines()]
    if len(outputs) != len(rows) or meta["fast"] or meta["n"] != len(rows):
        raise ValueError("Incomplete full-depth run")
    return outputs, {k: meta[k] for k in ("render", "beta", "tau_ask3", "fast")}


def route(names, probs, ask=False):
    if len(probs) != len(names) + 1 or not math.isclose(sum(probs), 1, abs_tol=1e-5):
        raise ValueError(f"Invalid route distribution: {probs}")
    best = max(range(len(names)), key=probs.__getitem__)
    none = probs[-1] > probs[best]  # The runtime takes the earliest index on ties.
    return dict(best=names[best], act=not (ask or none), none=none,
                p_best=probs[best], p_none=probs[-1])


def evaluate(rows, name, fetch=False):
    repo, rev, checksums = MODELS[name]
    model, embed = weights(repo, rev, checksums, fetch)
    outputs, config = infer(rows, model, embed)
    results = []
    for i, (row, out) in enumerate(zip(rows, outputs, strict=True)):
        names = [t["name"] for t in row["tools"]]
        p = out["probs"]
        if (out["uid"] != i or out["answer"] != p.index(max(p))
                or out["ask"] != (max(p) < config["tau_ask3"])):
            raise ValueError(f"CLI output mismatch on {row['id']}")
        results.append(dict(id=row["id"], raw=route(names, out["model"]),
                            fused=route(names, p, out["ask"]), ask=out["ask"]))
    panel = dict(input_hash=fingerprint(rows), ordered_hash=digest_ordered(rows),
                 summary=grouped(rows, [r["fused"] for r in results]),
                 raw_summary=grouped(rows, [r["raw"] for r in results]),
                 asked=sum(r["ask"] for r in results), results=results)
    meta = dict(model=repo, runtime_revision=RUNTIME, weights_revision=rev, sha256=checksums,
                raw_bytes=model.stat().st_size, bytes=model.stat().st_size + embed.stat().st_size,
                language="en", config=config, input="User: request and ordered name: description options plus none",
                scope="Routing only. rank1 excludes none. raw_summary uses argmax including none. "
                      "summary uses fused argmax with both ask and none counted as abstentions.")
    return dict(meta=meta, panel=panel)


def verify_runtime():
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SRC, text=True).strip() != RUNTIME:
        raise ValueError(f"Expected skycmd revision {RUNTIME}")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "crates", "Cargo.toml", "Cargo.lock"],
                   cwd=SRC, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing GGUF files")
    args = parser.parse_args()
    verify_runtime()
    rows = verified("fresh")
    for name in MODELS:
        report = evaluate(rows, name, args.fetch)
        fresh = report["panel"]
        save(ROOT / f"results/exp43/{name}.json", dict(meta=report["meta"], panels=dict(fresh=fresh)))
        for key in ("raw_summary", "summary"):
            s = fresh[key]
            print(name, key, f"rank1 {s['rank1']}/{s['calls']}, selected {s['selected']}/{s['calls']}, "
                  f"negative routes {s['neg_attempt']}/{s['negatives']}")


if __name__ == "__main__":
    main()
