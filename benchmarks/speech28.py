"""Replay old SLURP transcripts and the bilingual real4 test split. No fitting or ASR."""
from hashlib import sha256
from pathlib import Path

from benchmarks import asr8, compare8, freeze28, pair20, pair24, pair26, pair28, slurp12
from benchmarks.compare8 import assess, digest, metrics, save
from benchmarks.run11 import run, validate
from benchmarks.slurp12 import fingerprint, read
from toodles.real4 import dataset

OUT = Path("results/exp28")
MODELS = {"20": pair20.Engine, "24": pair24.Engine, "26": pair26.Engine, "28": pair28.Engine}
TACT = {
    "gigaam": slurp12.OUT / "slurp48-tact.json",
    "reference": slurp12.OUT / "slurp48-reference-tact.json",
    "massive": compare8.OUT / "tact-massive.json",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_tact(split):
    doc = read(TACT[split])
    m = doc["meta"]
    require((m["code"], m["weights"], m["bytes"]) == (compare8.GIT_REV, compare8.HF_REV, 2458093),
            f"Unexpected TACT revision for {split}")
    return doc


def slurp_inputs():
    # slurp12 checks the 12 live records, 48 archived hashes and target removals.
    cases = slurp12.inputs(full=True)
    samples = asr8.samples()
    pcm = asr8.audio(samples)["vad"]
    by_id = {str(r["uid"]): (r, sha256(pcm[k]).hexdigest()) for k, r in samples.items()}
    require(len(by_id) == 48 and {r["uid"] for r in cases} == set(by_id), "Unexpected SLURP IDs")
    reference = []
    for r in cases:
        item, checksum = by_id[r["uid"]]
        require(checksum == r["pcm_sha256"], f"Different VAD audio for {r['uid']}")
        if r["group"] == "default":
            require(fingerprint(item["expected"]) == fingerprint(r["expected"]), f"Label mismatch for {r['uid']}")
        text = item["reference"]
        reference.append(dict(r, text=text, text_sha256=sha256(text.encode()).hexdigest()))
    return {"gigaam": cases, "reference": reference}


def saved_slurp(split, cases, doc):
    require(digest(slurp12.LIVE) == doc["source"], "Live menu archive changed")
    require(doc["input_hash"] == fingerprint(cases), f"Unpaired TACT input for {split}")
    if split == "gigaam":
        require(doc["archive"] == digest(slurp12.FULL), "GigaAM archive changed")
    else:
        require(doc["reference"] == fingerprint({r["uid"]: r["text"] for r in cases}), "Reference changed")
    for row, case in zip(doc["rows"], cases, strict=True):
        fixed = {k: case[k] for k in ("uid", "group", "expected", "pcm_sha256", "text_sha256")}
        fixed["menu_sha256"] = fingerprint(case["tools"])
        fixed.update(assess(case, row["prediction"]))
        require(fingerprint(fixed) == fingerprint({k: row[k] for k in fixed}),
                f"Unpaired TACT result for {case['uid']} {case['group']}")
    require(doc["summary"] == slurp12.summary(doc["rows"]), "TACT scores changed")
    return doc["rows"]


def compact_slurp(engine, cases):
    menus, logs = {}, []
    for case in cases:
        key = fingerprint(case["tools"])
        if key not in menus:
            menus[key] = engine.open("en", case["tools"])
        prediction = menus[key].predict(case["text"])
        logs.append(dict(uid=case["uid"], group=case["group"], **assess(case, prediction)))
    return logs


def ids(rows, key):
    # No utterance, transcript, schema, prediction or argument is exported.
    return dict(hit=[r[key] for r in rows if r["hit"]],
                pos_reject=[r[key] for r in rows if r["positive"] and r["reject"]],
                **{"neg_" + flag: [r[key] for r in rows if not r["positive"] and r[flag]]
                   for flag in ("false", "reject", "incomplete", "invalid")})


def speech_summary(rows):
    return dict(**slurp12.summary(rows), ids={
        group: ids([r for r in rows if r["group"] == group], "uid") for group in ("default", "missing")})


def massive_inputs(lang):
    rows = []
    for i, case in enumerate(dataset(lang)["test"]):
        label = case.labels[-1]
        rows.append(dict(id=f"massive-{i}", text=case.text.strip(), group=case.kind,
                         expected=label, tools=list(case.tools), target=label.get("tool")))
    if lang == "en":
        require(fingerprint(rows) == fingerprint(compare8.inputs("massive")), "Changed MASSIVE EN split")
    return rows


def massive_summary(lang, cases, trial):
    validate(lang, cases, trial)
    gold = {r["id"]: r for r in cases}
    for r in trial["results"]:
        case = gold[r["id"]]
        require((r["target"], r["group"]) == (case["target"], case["group"]), f"Label mismatch for {r['id']}")
    return dict(summary=metrics(trial["results"]), ids=ids(trial["results"], "id"))


def predictions(log):
    return fingerprint({r["id"]: r["prediction"] for r in log["results"]})


def evaluate(models=MODELS, directory=OUT, version_id="28"):
    freeze28.verify()  # Includes frozen ancestors 26, 24 and 20.
    voice, massive = slurp_inputs(), {lang: massive_inputs(lang) for lang in ("en", "ru")}
    report = dict(frozen_sha256={v: digest(Path(f"results/exp{v}/frozen.json")) for v in models},
                  tact_sha256={k: digest(v) for k, v in TACT.items()}, slurp={}, massive={})
    for split, cases in voice.items():
        tact = saved_slurp(split, cases, load_tact(split))
        report["slurp"][split] = dict(input_hash=fingerprint(cases), models={"TACT": speech_summary(tact)})
    for lang, cases in massive.items():
        report["massive"][lang] = dict(input_hash=fingerprint(cases), models={})
    en = report["massive"]["en"]["models"]
    tact = load_tact("massive")
    require(tact["input_hash"] == digest(compare8.STORE / "massive.json"), "Unpaired MASSIVE TACT inputs")
    en["TACT"] = massive_summary("en", massive["en"], dict(tact, input_hash=fingerprint(massive["en"])))
    for version, constructor in models.items():
        engine = constructor()
        for split, cases in voice.items():
            trial = compact_slurp(engine, cases)
            report["slurp"][split]["models"][version] = speech_summary(trial)
        for lang, cases in massive.items():
            trial = run(engine, lang, cases, "base")
            report["massive"][lang]["models"][version] = massive_summary(lang, cases, trial)
            if lang == "en":
                old = read(Path(f"results/exp{version}/massive-strict.json"))
                validate(lang, cases, old)
                require(predictions(old) == predictions(trial), f"Different MASSIVE answers for {version}")
    previous = read(directory / "regression.json")["massive"]
    for version, stats in en.items():
        require(previous["strict" if version == version_id else version] == stats["summary"],
                f"Different MASSIVE EN summary for {version}")
    return report


if __name__ == "__main__":
    save(OUT / "speech.json", evaluate())
