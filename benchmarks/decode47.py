"""Measure full calls under the E47 score-only cutoff on the two small E46 menus."""
from math import nextafter, inf

from benchmarks import run46, peers42 as p
from benchmarks.abstain45 import abstain, calibrate
from benchmarks.align46 import Engine as Aligned
from benchmarks.live_adapter import Engine as Live
from benchmarks.pair32 import Engine as Frozen
from benchmarks.recalibrate47 import OUT


class Small(Frozen):
    """Apply the small-catalog threshold before the usual checks and decoder."""
    def __init__(self, cutoff):
        super().__init__()
        self.cutoff = nextafter(cutoff, inf)

    def open(self, lang, tools):
        s = super().open(lang, tools)
        if len(tools) in (3, 4):
            s.selector.threshold = self.cutoff
        return s


def main():
    report = p.read(OUT / "summary.json")
    cutoff = report["systems"]["compact"]["summary"]["cutoff"]["cutoff"]
    model = Small(cutoff)
    live, aligned = Live(frozen=model), Aligned()
    aligned.core.live = live
    results = dict(cutoff=cutoff)
    for lang in ("en", "ru"):
        panel = run46.verified(lang)
        policy = calibrate(lang)["excluded"]
        results[lang] = {}
        for name, engine in (("live", live), ("aligned", aligned)):
            print(lang, name)
            raw = run46.evaluate(lang, panel, engine.open)
            results[lang][name] = run46.summarize(panel, raw)
            filtered = [dict(id=r["id"], prediction=abstain(r["text"], r["tools"], pred["prediction"],
                                                        policy, posthoc=True))
                        for r, pred in zip(panel, raw, strict=True)]
            results[lang][name+"_veto"] = run46.summarize(panel, filtered)
    p.save(OUT / "calls.json", results)


if __name__ == "__main__":
    main()
