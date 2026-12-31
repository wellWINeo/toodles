"""Verify the frozen demo on the independent application catalog and pool untouched runs."""
from argparse import ArgumentParser
from pathlib import Path

from benchmarks import novel11, novel12, novel13
from benchmarks.audit11 import audit
from benchmarks.compare8 import digest, metrics, save
from benchmarks.live11 import renamed
from benchmarks.report9 import both_correct, map_rows, read
from benchmarks.run11 import display, paired, run, validate
from benchmarks.tact10 import fingerprint
from toodles.compact11 import Engine as Compact11
from toodles.compact12 import Engine as Compact12
from toodles.fields12 import Engine as Demo

OUT = Path("results/exp13")
ARMS = ("old-mid", "balanced", "fixed", "low", "mid", "zero")


def verify_freeze():
    files = read(OUT / "frozen.json")
    paths = {Path(p) for p in files}
    for root in ("results/models/compact11", "results/models/verify12"):
        assert all(p in paths for p in Path(root).rglob("*") if p.is_file())
    assert set(Path("toodles").glob("*.py")) <= paths
    for path in paths:
        if digest(path) != files[str(path)]:
            raise ValueError(f"{path} changed since the model freeze")


def evaluate():
    models = (Compact11(), Compact12(), Demo())
    checks = {lang: audit(lang, ((13, novel13),))[13] for lang in ("en", "ru")}
    save(OUT / "overlap.json", checks)
    for lang in checks:
        data = novel13.cases(lang)
        assert len(data) == 352
        masked = [dict(r, **dict(zip(("tools", "expected"), renamed(r["tools"], r["expected"]))))
                  for r in data]
        for arm in (*ARMS, "renamed", "oracle"):
            engine = {"old-mid": models[0], "balanced": models[1]}.get(arm, models[2])
            policy = {"old-mid": "mid", "fixed": "balanced", "renamed": "balanced"}.get(arm, arm)
            rows = masked if arm == "renamed" else data
            if arm == "oracle":
                rows = [r for r in data if r["group"] == "call"]
            result = run(engine, lang, rows, policy)
            validate(lang, rows, result)
            if arm == "renamed":
                original = map_rows(read(OUT / f"{lang}-fixed.json")["results"])
                blind = map_rows(result["results"])
                same = sum(renamed(r["tools"], original[r["id"]]["prediction"])[1]
                           == blind[r["id"]]["prediction"] for r in data)
                result["summary"]["same"] = same
                assert same == len(data)
            save(OUT / f"{lang}-{arm}.json", result)
            display(lang, arm, result["summary"])


def pooled(version):
    """Only combine data that were still held out at the time of each model freeze."""
    rounds = [(12, novel12), (13, novel13)]
    if version == 11:
        rounds.insert(0, (11, novel11))
    combined, trials = [], {"TACT": [], "Compact": []}
    for n, source in rounds:
        rows = source.cases("en")
        combined.extend(rows)
        arm = "balanced" if version == 12 else ("mid" if n == 11 else "old-mid")
        for key, file in [("TACT", "tact-en"), ("Compact", "en-" + arm)]:
            trial = read(Path(f"results/exp{n}/{file}.json"))
            validate("en", rows, trial)
            trials[key].extend(trial["results"])

    def catalog(lang):
        return [t for _, source in rounds for t in source.catalog(lang)]

    stats = {k: dict(**metrics(rs), both=both_correct(rs)) for k, rs in trials.items()}
    a, b = [dict(results=rs, input_hash=fingerprint(combined)) for rs in trials.values()]
    return dict(sets=[n for n, _ in rounds], stats=stats, paired=paired("en", combined, a, b, catalog))


def summarize():
    summary = {}
    for lang in ("en", "ru"):
        rows = novel13.cases(lang)
        results = {arm: read(OUT / f"{lang}-{arm}.json") for arm in ARMS}
        if lang == "en":
            results["TACT"] = read(OUT / "tact-en.json")
        stats = {}
        for name, result in results.items():
            validate(lang, rows, result)
            log = result["results"]
            actual = dict(**metrics(log), both=both_correct(log))
            assert all(result["summary"][k] == v for k, v in actual.items())
            stats[name] = result["summary"]
        pairs = [(k, "fixed") for k in ("balanced", "old-mid")]
        if lang == "en":
            pairs += [("TACT", k) for k in ARMS]
        comparisons = {f"{a}→{b}": paired(lang, rows, results[a], results[b], novel13.catalog)
                       for a, b in pairs}
        summary[lang] = dict(stats=stats, paired=comparisons)
    for version in (11, 12):
        summary[f"combined{version}"] = pooled(version)
    save(OUT / "summary.json", summary)
    print(summary["en"]["paired"]["TACT→fixed"])
    print(summary["combined12"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("evaluate", "summarize", "all"), default="all", nargs="?")
    stage = cli.parse_args().stage
    verify_freeze()
    if stage != "summarize":
        evaluate()
    if stage != "evaluate":
        summarize()
