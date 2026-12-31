"""Post hoc score traces for the matched, supported arms of experiment 37."""
import csv
import json

from benchmarks.replication37 import OUT, batches, check_inputs, scored


def margins(engine, lang):
    archive = [json.loads(line) for line in (OUT / f"{lang}.jsonl").read_text().splitlines()]
    pairs = iter(zip(archive, scored(lang, archive), strict=True))
    for tools, batch in batches(lang):
        sessions = {k: engine.open(lang, tools[k]) for k in ("control", "rival")}
        for item in batch:
            ref, flags = next(pairs)
            assert item["id"] == ref["id"]
            target = item["expected"]["tool"]
            record = {"language": lang, "case": ref["id"]}
            for arm, session in sessions.items():
                trace = {}
                pred = session.predict(item["text"], trace=trace)
                top, second = trace["candidates"][:2]
                if ref[arm] != dict(prediction=pred, top=top["name"], reason=trace["reason"]):
                    raise ValueError(f"{lang} {ref['id']} {arm} differs from the original run")
                cutoff = trace["threshold"]
                unique_target = top["name"] == target and top["score"] > second["score"]
                record[arm + "_exact"] = int(flags[arm]["hit"])
                record[arm + "_unique_target"] = int(unique_target)
                record[arm + "_top_margin"] = f"{top['score'] - cutoff:.7f}"
                record[arm + "_local"] = f"{top['independent']:.7f}"
                if arm == "control":
                    original_cutoff = cutoff
                assert cutoff == original_cutoff
            yield record
    assert next(pairs, None) is None


if __name__ == "__main__":
    from benchmarks.pair32 import Engine

    check_inputs()
    model = Engine(mode="strict")
    rows = [r for lang in ("en", "ru") for r in margins(model, lang)]
    assert len(rows) == 864
    with (OUT / "margins.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
