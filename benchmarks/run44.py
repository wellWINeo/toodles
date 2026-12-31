"""Reproduce E44 with frozen models and independent labels."""
from collections import Counter

from benchmarks import blind44, peers42
from benchmarks.compare8 import save, digest
from benchmarks.evidence44 import Engine, Live
from benchmarks.run38 import cases
from tools.check_release import verify_files, ARCHIVE_SHA256, score, fingerprint

OUT = peers42.ROOT / "results/exp44"
LOCK = "5447e5b82e4329feb44763d0bd6b8de331e5a988d94779aec1b66365198dccc7"


def check_archive(engine):
    rows = list(cases("regression", "en"))
    sessions, changed = {}, []
    totals = Counter()
    for r in rows:
        key = peers42.digest_ordered(r["tools"])
        if key not in sessions:
            sessions[key] = engine.open("en", r["tools"])
        p = sessions[key].predict(r["text"])
        if fingerprint(r["archived"]) != fingerprint(p):
            changed.append(dict(id=r["id"], prediction=p))
        flags = score(r, p)
        totals["hits"] += flags["hit"]
        totals["neg_false"] += flags["false"]
        totals["calls" if flags["positive"] else "negatives"] += 1
    return dict(ordered_hash=peers42.digest_ordered(rows), summary=totals, changed=changed)


def main():
    verify_files()
    paths = ["evidence44", "live_adapter", "pair38", "phrasing39", "timer_preview"]
    hashes = {p: digest(peers42.ROOT / f"benchmarks/{p}.py") for p in paths}
    if hashes["evidence44"] != LOCK:
        raise ValueError("Evidence policy differs from the pre-evaluation digest")
    for mode in ("live", "slots", "leader", "joint"):
        candidate = Live() if mode == "live" else Engine(mode)
        results = {}
        for panel in ("blind", "fresh", "holdout", "validation", "natural", "transfer"):
            if panel not in ("blind", "fresh") and mode not in ("joint", "live"):
                continue
            data = (blind44.evaluate(candidate.open) if panel == "blind"
                    else peers42.evaluate(panel, candidate.open))
            s = data["summary"]
            print(mode, panel, "exact", s["hits"], "selected", s["selected"], "false", s["neg_false"],
                  "attempts", s["neg_attempt"], "pairs", s.get("both"), flush=True)
            results[panel] = data
        if mode == "joint":
            results["regression"] = check_archive(candidate)
            print("regression", results["regression"]["summary"], flush=True)
        save(OUT / f"{mode}.json", dict(meta=dict(mode=mode, adapters=hashes, bytes=1932027,
                                                 release_sha256=ARCHIVE_SHA256), panels=results))


if __name__ == "__main__":
    main()
