"""Fresh SLURP test recordings for v0.2. Run plan, fetch, stt and score in order."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from urllib.parse import urlparse

from speech.en.fetch import SERVER, DATA_REV, FILES, checksum

ROOT = Path(".local/slurp6")
OUT = Path("results/exp6/slurp.json")
# Frozen before running STT: first recording only, indexed by official SLURP ID.
# Each value is the offset of that recording in the pinned HF test mirror.
ROWS = {4580: 140, 660: 343, 12957: 877, 1158: 912, 468: 2122, 0: 3966,
        61: 4281, 80: 4474, 12982: 5356, 3586: 5974, 2927: 6100, 3503: 6974,
        1374: 7446, 2220: 8264, 1639: 8295, 13016: 9636, 59: 10517, 3884: 12924}


def plan():
    from toodles import corpus3, corpus5, real4
    from toodles.codec3 import target
    from toodles.values3 import candidates
    from toodles.data import words
    from toodles.runtime import default_tools

    blocked = set()
    ids = {x["slurp_id"] for x in json.loads(Path("speech/en/commands.json").read_text()).values()}
    for lang in ("ru", "en"):
        ids.update(int(row[0]) for row in real4._selected()[lang, "train"])
        mix, _ = corpus5.training(lang)
        for group in [corpus3.dataset(lang)["train"], *mix.values()]:
            for c in group:
                for i in range(1, 4):
                    blocked.add(real4._normalize(" ".join(c.chunks[:i])))
    for row in map(json.loads, Path("results/exp3/speech.jsonl").read_text().splitlines()):
        blocked.update(real4._normalize(s) for s in (row["reference"], row["transcript"]) if s)
    tools = default_tools("en")
    labels = {int(row[0]): row[3:] for row in real4._selected()["en", "test"]}
    offset, selected = 0, []
    with (real4.ROOT/"slurp/test.jsonl").open() as stream:
        for x in map(json.loads, stream):
            uid = x["slurp_id"]
            if uid in ROWS:
                rec = x["recordings"][0]
                text, kind, expected = labels[uid]
                if (offset != ROWS[uid] or uid in ids or text in blocked or
                        real4._normalize(x["sentence"]) != text or rec["status"] != "correct"):
                    raise ValueError(f"Bad inclusion: {uid}")
                target(tools, candidates(words(text), "en"), expected)
                selected.append(dict(uid=uid, row=offset, intent=x["intent"], text=text,
                                     kind=kind, expected=expected))
                blocked.add(text)
            offset += len(x["recordings"])
    if len(selected) != len(ROWS) or sum(r["kind"] == "near" for r in selected) != 6:
        raise ValueError("Unexpected selection")
    ROOT.mkdir(exist_ok=True, parents=True)
    (ROOT/"plan.json").write_text(json.dumps(selected, indent=2) + "\n")
    print("Fixed selection", checksum(ROOT/"plan.json"))


def get(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != SERVER:
        raise ValueError("Unexpected host")
    # No redirect following, user curl config, or dataset code.
    return subprocess.check_output(["curl", "-q", "--proto", "=https", "-fsS", "--retry", "1",
                                    "--max-time", "25", "--max-filesize", "2000000", url])


def download(item):
    uid, row = item
    wav = ROOT/f"{row}.wav"
    flac = wav.with_suffix(".flac")
    if not flac.exists():
        url = (f"https://{SERVER}/rows?dataset=marcel-gohsen%2Fslurp"
               f"&config=default&split=test&offset={row}&length=1")
        sample = json.loads(get(url))["rows"][0]["row"]
        audio = sample["audio"][0]["src"]
        path = f"/cached-assets/marcel-gohsen/slurp/--/{DATA_REV}/--/default/test/{row}/audio/audio.flac"
        if sample["id"] != uid or urlparse(audio).path != path:
            raise ValueError(f"Unexpected audio for {uid}")
        payload = get(audio)
        if not payload.startswith(b"fLaC"):
            raise ValueError(f"Expected FLAC for {uid}")
        flac.write_bytes(payload)
    if OUT.exists():
        frozen = {r["row"]: r["sha256"] for r in json.loads(OUT.read_text())["samples"]}
        if checksum(flac) != frozen[row]:
            raise ValueError("Changed audio")
    subprocess.run(["flac", "--silent", "--decode", "--force", "-o", str(wav), str(flac)], check=True)
    print(row, checksum(flac), flush=True)


def fetch():
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(download, ROWS.items()))


def stt():
    from speech.en.probe import MODEL, ROOT as MODELS, Zipformer, extract
    for path, digest in FILES.items():
        name = Path(path).name
        if name in (MODEL, "tokens.txt") and checksum(MODELS/name) != digest:
            raise ValueError(f"Unexpected STT asset {name}")
    net = Zipformer()
    for row in ROWS.values():
        extract(net, ROOT/f"{row}.wav", ROOT/f"{row}.npz")


def errors(expected, heard):
    """Word edit distance, summed over utterances for corpus WER."""
    previous = list(range(len(heard)+1))
    for i, word in enumerate(expected, 1):
        current = [i]
        for j, candidate in enumerate(heard, 1):
            current.append(min(previous[j]+1, current[-1]+1, previous[j-1]+(word != candidate)))
        previous = current
    return previous[-1]


def score():
    from toodles.adapter import recording
    from toodles.data import words
    from toodles.evaluate3 import measure
    from toodles.runtime import Engine, default_tools, PACKAGE

    manifest = json.loads((PACKAGE/"checksums.json").read_text())["en"]
    if any(checksum(PACKAGE/"en"/f) != digest for f, digest in manifest.items()):
        raise ValueError("Frozen weights required")
    model = Engine().open("en", default_tools("en"))
    samples = []
    for case in json.loads((ROOT/"plan.json").read_text()):
        row = case["row"]
        packets = list(recording(ROOT/f"{row}.npz", model.vocab, "en"))
        for _, transcript, soft in packets:
            ctc = model.predict(transcript, soft)
        text = model.predict(case["text"])
        hard = model.predict(transcript.split())
        reference = words(case["text"])
        edits = errors(reference, words(transcript))
        samples.append(dict(uid=case["uid"], row=row, intent=case["intent"], expected=case["expected"],
                            sha256=checksum(ROOT/f"{row}.flac"), packets=len(packets),
                            verbatim=edits == 0, words=len(reference), edits=edits,
                            text=text, greedy=hard, ctc=ctc))
    stats = {k: measure([s["expected"] for s in samples], [s[k] for s in samples])
             for k in ("text", "greedy", "ctc")}
    result = dict(source="marcel-gohsen/slurp", revision=DATA_REV, split="test", lang="en",
                  selection_sha256=checksum(ROOT/"plan.json"), weights=manifest,
                  wer=sum(s["edits"] for s in samples)/sum(s["words"] for s in samples),
                  verbatim=sum(r["verbatim"] for r in samples), stats=stats, samples=samples)
    OUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result["verbatim"], stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    steps = dict(plan=plan, fetch=fetch, stt=stt, score=score)
    parser.add_argument("step", choices=steps)
    step = parser.parse_args().step
    if step != "plan" and checksum(ROOT/"plan.json") != (
            "705780d0eb7e6e503a36c26c0915d7b221629e1ba6a5e422bffc805d07946da8"):
        raise ValueError("Selection changed")
    steps[step]()
