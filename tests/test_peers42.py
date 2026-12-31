"""Integrity checks for the English TACT/Toodles comparison. No inference required."""
from collections import Counter
import unittest

from benchmarks import peers42 as p
from toodles.data import words


class Peers42(unittest.TestCase):
    def test_hashes_order_and_counts(self):
        lock = p.read(p.LOCK)
        self.assertEqual(p.digest(p.FRESH), lock["sources"]["fresh"])
        self.assertEqual(p.digest(p.ROOT / "browser/catalog.json"), lock["sources"]["catalog"])
        self.assertNotEqual(p.digest_ordered(dict(a=1, b=2)), p.digest_ordered(dict(b=2, a=1)))
        self.assertEqual(sum(m["n"] for m in lock["panels"].values()), 353)
        for panel in p.PANELS:
            if panel != "natural" or (p.ROOT / ".local/audit/massive-1.1.tar.gz").exists():
                p.verified(panel)

    def test_fresh_triples(self):
        rows = p.verified("fresh")
        self.assertEqual(len(rows), 144)
        self.assertEqual(len({r["text"] for r in rows}), 96)
        self.assertEqual(Counter(r["group"] for r in rows),
                         dict(call=48, missing=48, near=24, cancel=12, prohibit=12))
        positions = Counter()
        for i in range(0, len(rows), 3):
            call, missing, extra = rows[i:i+3]
            target = call["expected"]["tool"]
            self.assertEqual(call["text"], missing["text"])
            self.assertEqual([t for t in call["tools"] if t["name"] != target], missing["tools"])
            self.assertEqual(extra["tools"], call["tools"])
            self.assertEqual((missing["expected"], extra["expected"]), (p.REJECT, p.REJECT))
            positions[(target, [t["name"] for t in call["tools"]].index(target))] += 1
        self.assertEqual(len(positions), 48)
        self.assertEqual(set(positions.values()), {1})

    def test_overlap_with_earlier_catalogs(self):
        texts, names = set(), set()
        for v in [8, *range(10, 36)]:
            for row in p.import_module(f"benchmarks.novel{v}").cases("en"):
                texts.add(tuple(words(row["text"])))
                names.update(t["name"] for t in row["tools"])
        rows = list(p.fresh())
        self.assertFalse(texts.intersection(tuple(words(r["text"])) for r in rows))
        # One prior name and description retained, with a different required key.
        self.assertEqual(names.intersection(r["target"] for r in rows), {"city_clock"})

    def test_archived_predictions(self):
        lock = p.read(p.LOCK)
        for model in p.STANDARD:
            report = p.read(p.OUT / (model + ".json"))
            for panel in p.PANELS:
                expected = lock["panels"][panel]
                saved = report["panels"][panel]
                self.assertEqual(len(saved["results"]), expected["n"])
                for key in ("input_hash", "ordered_hash"):
                    self.assertEqual(saved[key], expected[key])
                if panel != "natural" or (p.ROOT / ".local/audit/massive-1.1.tar.gz").exists():
                    self.assertEqual(p.summarize(p.cases(panel), saved["results"]), saved["summary"])
                if model in ("base", "v39") and panel != "fresh":
                    earlier = p.read(p.ROOT / f"results/exp38/{panel}.json")["en"]["records"]
                    self.assertEqual([r["prediction"] for r in saved["results"]],
                                     [r["outputs"][model] for r in earlier])

    def test_custom_bound_adapter_and_wrong_types(self):
        used = []
        def bind(lang, tools):
            used.append((lang, len(tools)))
            return lambda text: dict(status="no_call")
        metrics = p.evaluate("fresh", bind)["summary"]
        self.assertEqual((metrics["hits"], metrics["neg_false"], metrics["neg_reject"], metrics["both"]),
                         (0, 0, 96, 0))
        self.assertTrue(all(lang == "en" and size in (3, 4) for lang, size in used))
        row = next(p.fresh())
        got = dict(row["expected"], arguments={"room": "rehearsal room", "enabled": 1})
        summary = p.summarize([row], [dict(id=row["id"], prediction=got)])
        self.assertEqual((summary["hits"], summary["invalid"]), (0, 1))
        with self.assertRaises(ValueError):
            p.summarize([row], [])

    def test_lead_diagnostic(self):
        diag = p.read(p.OUT / "diagnostic.json")
        rows = p.verified("fresh")
        self.assertEqual(p.digest_ordered(rows), diag["ordered_hash"])
        self.assertEqual([r["id"] for r in diag["results"]], [r["id"] for r in rows if r["group"] == "call"])
        self.assertEqual(Counter(r["outcome"] for r in diag["results"]), diag["counts"])
        reasons = Counter()
        for r in diag["results"]:
            if r["leads"]:
                self.assertGreater(r["score"], r["runner_up"])
            if r["reason"] == "no_call":
                self.assertLess(r["score"], r["threshold"])
            if r["outcome"] == "only_tact":
                reasons[(r["reason"] + "/" + r["status"]) if r["leads"] else "not_leading"] += 1
        self.assertEqual(reasons, diag["only_tact"])
