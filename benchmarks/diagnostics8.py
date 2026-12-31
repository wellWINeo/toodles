"""Small post-hoc slices made from predictions, with no neural inference."""
import json

from benchmarks.compare8 import OUT, inputs, metrics, percentiles, save
from toodles.data import words
from toodles.values3 import candidates


def representable(row):
    def canonical(v):
        return (type(v), v.casefold() if isinstance(v, str) else v)
    offered = {canonical(v) for _,_,v in candidates(words(row["text"]), "en")}
    return all(canonical(v) in offered for v in row["expected"]["arguments"].values())


def run():
    report = {}
    official = inputs("official")
    allowed = {r["id"] for r in official if representable(r)}
    report["representable_ids"] = sorted(allowed)
    report["official"] = {}
    report["valid_latency_ms"] = {}
    for model in ("tact","toodles","toodles_cpu"):
        records = json.loads((OUT/f"{model}-novel_en.json").read_text())["results"]
        times = [r["ms"] for r in records if r["valid"]]
        report["valid_latency_ms"][model] = dict(n=len(times), p50_p95=percentiles(times))
        if model != "toodles_cpu":
            records = json.loads((OUT/f"{model}-official.json").read_text())["results"]
            assert {r["id"] for r in records} == {r["id"] for r in official}
            report["official"][model] = metrics([r for r in records if r["id"] in allowed])
    save(OUT/"diagnostics.json", report)
    print(report)


if __name__ == "__main__":
    run()
