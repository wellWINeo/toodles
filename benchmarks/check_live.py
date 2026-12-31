"""Re-evaluate the adapters against locked inputs and original predictions."""
from collections import Counter
import json
from hashlib import sha256

from benchmarks.live_adapter import Engine
from benchmarks.run38 import cases, PANELS, LANGS, ROOT, OUT
from tools.check_release import verify_files, fingerprint, score, read


def measure(engine, panel, lang):
    archive = read(OUT / (panel + ".json"))[lang]
    rows = list(cases(panel, lang))
    if fingerprint(rows) != archive["inputs"]:
        raise ValueError(f"{lang}/{panel} inputs changed")
    logs = {r["id"]: r["outputs"] for r in archive["records"]}
    totals, changes, sessions = Counter(), [], {}
    for case in rows:
        key = case["id"]
        menu = case["tools"]
        cache_key = json.dumps(menu)
        if cache_key not in sessions:
            sessions[cache_key] = engine.open(lang, menu)
        proposal = sessions[cache_key].predict(case["text"])
        reference = logs[key]["v39"] if key in logs else case["archived"]
        before, now = score(case, reference), score(case, proposal)
        totals["calls" if now["positive"] else "negatives"] += 1
        totals["exact"] += now["hit"]
        totals["false"] += now["false"]
        totals["reject"] += now["reject"] and not now["positive"]
        totals["losses"] += before["hit"] and not now["hit"]
        totals["gains"] += now["hit"] and not before["hit"]
        totals["new_false"] += now["false"] and not before["false"]
        if fingerprint(proposal) != fingerprint(reference):
            changes.append(dict(id=key, prediction=proposal))
    print(lang, panel, dict(totals), len(changes), flush=True)
    return dict(inputs=archive["inputs"], summary=totals, changes_from_v39=changes)


if __name__ == "__main__":
    verify_files()
    engine = Engine()
    report = {"adapter": sha256((ROOT / "benchmarks/live_adapter.py").read_bytes()).hexdigest()}
    for panel in PANELS:
        report[panel] = {lang: measure(engine, panel, lang) for lang in LANGS}
    folder = ROOT / "results/live"
    folder.mkdir(exist_ok=True)
    (folder / "checks.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
