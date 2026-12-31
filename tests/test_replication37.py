"""Public-input and pairing safeguards for the prospective catalog study."""
from collections import Counter, defaultdict
from importlib import import_module
import json
import re
import unittest

from benchmarks import replication37 as study


class Replication37(unittest.TestCase):
    def test_hashes_and_panel_overlap(self):
        self.assertEqual(study.manifest(), json.loads((study.OUT / "inputs.json").read_text()))
        for lang in study.LANGS:
            batches = list(study.batches(lang))
            texts = {r["text"].casefold() for _, batch in batches for r in batch}
            names = {t["name"] for arms, _ in batches for menu in arms.values() for t in menu}
            self.assertEqual(len(texts), 144)
            for version in [8, *range(10, 36)]:
                earlier = import_module(f"benchmarks.novel{version}").cases(lang)
                self.assertFalse(texts.intersection(r["text"].casefold() for r in earlier), version)
                self.assertFalse(names.intersection(t["name"] for r in earlier for t in r["tools"]), version)

    def test_semantics_of_edits(self):
        panel = study.rows("panel")
        rivals = {row["tool"]: panel[i ^ 1]["tool"] for i, row in enumerate(panel)}
        for i, row in enumerate(panel):
            self.assertEqual(row["family"], panel[i ^ 1]["family"])
        contexts = defaultdict(set)
        replacements = defaultdict(set)
        totals = Counter()
        for arms, batch in study.batches("en"):
            expected = batch[0]["expected"]
            target, rival = expected["tool"], rivals[expected["tool"]]
            names = {arm: [t["name"] for t in menu] for arm, menu in arms.items()}
            self.assertEqual(set(names), set(study.ARMS))
            for arm, menu in names.items():
                self.assertEqual(len(menu), 10)
                self.assertEqual(len(set(menu)), 10)
                self.assertEqual(target in menu, arm != "missing")
                self.assertEqual(rival in menu, arm not in ("aligned", "rival"))
                if arm != "missing":
                    self.assertEqual(menu.index(target), names["original"].index(target))
            original = set(names["original"])
            control, = original - set(names["control"])
            replacement, = set(names["control"]) - original
            contexts[target].add(control)
            replacements[target].add(replacement)
            self.assertNotIn(control, (target, rival))
            self.assertEqual(set(names["rival"]), original - {rival} | {replacement})
            self.assertEqual(set(names["missing"]), original - {target} | {replacement})
            self.assertCountEqual(names["aligned"], names["rival"])
            self.assertEqual([(a, b) for a, b in zip(names["control"], names["aligned"]) if a != b],
                             [(rival, control)])
            for tools in arms.values():
                for tool in tools:
                    if tool["name"] in (target, rival, control, replacement):
                        self.assertEqual(len(tool["parameters"]["required"]), batch[0]["arity"])
            for row in batch:
                totals[row["family"]] += 1
        self.assertEqual(list(totals.values()), [18] * 24)
        for group in (contexts, replacements):
            self.assertEqual(list(map(len, group.values())), [3] * 48)

    def test_translation_keeps_menus_and_values(self):
        for (en, left), (ru, right) in zip(study.batches("en"), study.batches("ru"), strict=True):
            for arm in study.ARMS:
                self.assertEqual([t["name"] for t in en[arm]], [t["name"] for t in ru[arm]])
            for a, b in zip(left, right, strict=True):
                self.assertEqual(a["id"], b["id"])
                self.assertEqual(a["expected"], b["expected"])
                for row in (a, b):
                    self.assertEqual([int(x) for x in re.findall(r"\d+", row["text"])],
                                     list(row["expected"]["arguments"].values()))
                    self.assertLessEqual(len(row["text"].split()), 24)

    def test_scoring_loss_vs_gain(self):
        left = dict(hit=True, reject=False, leads=True, reason="selected")
        reject = dict(hit=False, reject=True, leads=True, reason="no_call")
        other = dict(hit=False, reject=False, leads=False, reason="selected")
        cases = [dict(control=left, rival=reject), dict(control=left, rival=other),
                 dict(control=other, rival=left), dict(control=left, rival=left)]
        self.assertEqual(study.compare(cases, "rival"),
                         dict(n=4, control=3, hits=2, losses=2, gains=1, delta_pp=-25,
                              lost_to_no_call=1, lost_still_leading=1, lost_leading_below_cutoff=1))

    def test_archive_recomputed_from_outputs(self):
        archive = json.loads((study.OUT / "summary.json").read_text())
        for lang in study.LANGS:
            records = [json.loads(line) for line in (study.OUT / f"{lang}.jsonl").read_text().splitlines()]
            self.assertEqual(study.summarize(lang, records), archive[lang])
            with self.assertRaises(ValueError):
                list(study.scored(lang, records[1:]))
