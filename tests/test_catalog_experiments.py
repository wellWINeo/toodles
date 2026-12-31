"""Recompute routing and end-to-end comparisons from ordered inputs."""
import unittest
import numpy as np

from benchmarks import blind44, kmini43, numbers45, peers42 as p, recalibrate47, run46
from benchmarks.evidence44 import grounded, parser


class CatalogExperiments(unittest.TestCase):
    def assert_log(self, rows, data):
        self.assertEqual(p.digest_ordered(rows), data["ordered_hash"])
        self.assertEqual(data["summary"], p.summarize(rows, data["results"]))

    def test_locked_bilingual_and_earlier_catalogs(self):
        rows = blind44.verified()
        for model in ("live", "slots", "leader", "joint", "tact"):
            data = p.read(p.ROOT / f"results/exp44/{model}.json")
            self.assert_log(rows, data["panels"]["blind"])
            if model != "tact":
                self.assert_log(p.verified("fresh"), data["panels"]["fresh"])
        numeric = p.read(p.ROOT / "results/exp45/numbers.json")
        calls = p.read(recalibrate47.OUT / "calls.json")
        for lang in ("en", "ru"):
            rows = run46.verified(lang)
            logs = p.read(run46.OUT / (lang+".json"))
            for data in [*logs["models"].values(), *calls[lang].values()]:
                self.assert_log(rows, data)
            if lang == "en":
                self.assert_log(rows, p.read(run46.OUT / "tact.json")["panel"])
            quantities = list(numbers45.cases(lang))
            self.assertEqual(p.fingerprint(quantities), numbers45.LOCK[lang])
            for key, records in numeric[lang]["results"].items():
                self.assertEqual(p.summarize(quantities, records), numeric[lang]["summary"][key])

    def test_replay_peer_routes(self):
        panels = recalibrate47.panels()
        for rows, matrices in zip(panels, recalibrate47.external(panels), strict=True):
            for name, rec in matrices.items():
                self.assertEqual([r["id"] for r in rows], [r["id"] for r in rec["results"]])
                for mode in (["fused", "raw"] if name != "kmini" else ["fused"]):
                    values = [r.get(mode, r) for r in rec["results"]]
                    self.assertTrue(all(v["best"] in {t["name"] for t in r["tools"]}
                                        for r, v in zip(rows, values, strict=True)))
                    field = "raw_summary" if mode == "raw" else "summary"
                    self.assertEqual(kmini43.grouped(rows, values), rec[field])

    def test_calibration_keeps_test_labels_out(self):
        data = p.read(recalibrate47.OUT / "summary.json")
        panels = recalibrate47.panels()
        self.assertEqual(data["ordered_hash"], [p.digest_ordered(rows) for rows in panels])
        ext = list(recalibrate47.external(panels))
        for name, logged in data["systems"].items():
            proposals = data["compact"] if name == "compact" else [rec[name]["results"] for rec in ext]
            result = recalibrate47.evaluate(panels, proposals)
            np.testing.assert_allclose(result["weights"], logged["weights"], rtol=1e-5, atol=1e-6)
            for key, part in result["summary"].items():
                if key != "released":
                    self.assertLessEqual(part["calibration"]["attempts"], 4)
                self.assertEqual(part["evaluation"], logged["summary"][key]["evaluation"])
                self.assertEqual(part["selected_ids"], logged["summary"][key]["selected_ids"])
            altered = [*panels[:2], [dict(r, expected=p.REJECT) for r in panels[2]]]
            replay = recalibrate47.evaluate(altered, proposals)
            for key, part in result["summary"].items():
                self.assertEqual(part["selected_ids"], replay["summary"][key]["selected_ids"])

    def test_multiple_parses_and_withdrawals_never_override(self):
        t = p.verified("fresh")[0]["tools"][0]
        single = {"a": parser(t)}
        query = "Turn off the projector in the recital hall"
        self.assertEqual(grounded(query, single)["arguments"], {"room":"recital hall", "enabled":False})
        self.assertIsNone(grounded(query, dict(single, b=parser(t))))
        for text in ("Do not " + query, query + " tomorrow", query + " never mind", query + " or lobby"):
            self.assertIsNone(grounded(text, single))
