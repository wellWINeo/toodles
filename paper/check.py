"""Cross-check the post hoc counts in the manuscript using only archived logs."""
from collections import Counter
import csv
import json

from figures import DATA, E36, E37, SCORES

with (DATA / "exp37/panel.tsv").open(encoding="utf-8") as file:
    names = [row["tool"] for row in csv.DictReader(file, delimiter="\t")]
partners = {target: names[i ^ 1] for i, target in enumerate(names)}
diagnostic = json.loads((DATA / "exp36/gate.json").read_text())
for lang, expected in {
    "en": (375, 413, 48, 34, 12, 15, 49, 0, 115),
    "ru": (371, 425, 60, 25, 9, 6, 28, 1, 181),
}.items():
    first, second, won, lost, texts, wrong, down, first_losses, original_gate = expected
    rows = [r for r in SCORES if r["language"] == lang]
    records = (DATA / f"exp37/{lang}.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(rows) == len(records) == 432
    losses = set()
    counts = Counter()
    for scores, raw in zip(rows, records):
        entry = json.loads(raw)
        assert scores["case"] == entry["id"]
        target, draw, phrasing = entry["id"].split("/")
        rival = partners[target]
        a, b = entry["control"], entry["rival"]
        assert a["prediction"] == entry["original"]["prediction"]
        assert b["prediction"] == entry["aligned"]["prediction"]
        before = int(scores["control_unique_target"])
        after = int(scores["rival_unique_target"])
        counts["control"] += before
        counts["rival"] += after
        if after and not before:
            assert a["reason"] == "tie" or a["top"] == rival
            counts["new"] += 1
        if a["prediction"]["status"] == "call" and scores["control_exact"] == "0":
            assert a["prediction"]["tool"] == rival
            counts["wrong"] += 1
        if before and after:
            x, y = float(scores["control_top_margin"]), float(scores["rival_top_margin"])
            assert scores["control_local"] == scores["rival_local"]
            assert not x < 0 <= y
            counts["cross"] += y < 0 <= x
        if scores["control_exact"] == "1" and scores["rival_exact"] == "0":
            assert before and after and y < 0 <= x
            assert b["prediction"]["status"] == b["reason"] == "no_call"
            losses.add((target, phrasing))
            counts["lost"] += 1
            counts["first"] += phrasing == "1"
    assert len(losses) == texts
    assert counts == Counter(control=first, rival=second, new=won, wrong=wrong, cross=down,
                             lost=lost, first=first_losses), counts
    previous = E36[lang]["paired"]["swap_other->swap_rival"]
    assert sum(r["threshold_loss"] for r in diagnostic[lang]["cases"].values()) == original_gate
    assert len(diagnostic[lang]["cases"]) == previous["losses"] == previous["lost_to_no_call"]
    assert E37[lang]["primary"]["losses"] == lost
    print(lang, dict(counts))
