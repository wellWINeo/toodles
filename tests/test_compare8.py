"""Common typed scoring and saved novel-tool trials. No local models or downloads."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import unittest

from benchmarks.ablation9 import ARMS, SUPPORT
from benchmarks.compare8 import assess, from_calls, metrics
from benchmarks.novel8 import cases

ROOT = Path(__file__).resolve().parents[1]
EXP8 = ROOT / "results/exp8"
EXP9 = ROOT / "results/exp9"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class ScoringTests(unittest.TestCase):
    def setUp(self):
        properties = {"active": {"type": "boolean"}, "count": {"type": "integer"},
                      "label": {"type": "string"}}
        tools = [dict(name="set", parameters=dict(properties=properties, required=list(properties)))]
        self.args = dict(active=True, count=1, label="Main Room")
        self.call = dict(name="set", arguments=self.args)
        self.pos = dict(tools=tools, expected=dict(status="call", tool="set", arguments=self.args))
        self.neg = dict(tools=tools, expected={"status": "no_call"})

    def test_exact_names_keys_and_types(self):
        result = assess(self.pos, from_calls([self.call]))
        self.assertTrue(result["hit"] and result["strict"] and result["valid"])
        for change in ({"active": 1}, {"count": True}, {"count": 1.0}, {"count": "1"},
                       {"label": 1}, {"extra": "value"}):
            with self.subTest(change=change):
                wrong = from_calls([dict(self.call, arguments=self.args | change)])
                result = assess(self.pos, wrong)
                self.assertTrue(result["selected"] and result["invalid"])
                self.assertFalse(result["hit"] or result["strict"] or result["valid"])
        self.assertTrue(assess(self.pos, from_calls([dict(self.call, name="SET")]))["foreign"])

    def test_only_string_values_fold_case_and_spaces(self):
        args = dict(label="  MAIN   room ", count=1, active=True)
        folded = assess(self.pos, from_calls([dict(self.call, arguments=args)]))
        self.assertTrue(folded["hit"])
        self.assertFalse(folded["strict"])
        args["Label"] = args.pop("label")
        wrong = assess(self.pos, from_calls([dict(self.call, arguments=args)]))
        self.assertFalse(wrong["hit"])
        self.assertTrue(wrong["invalid"])
        wrong_value = assess(self.pos, from_calls([dict(self.call, arguments=self.args | {"count": 2})]))
        self.assertTrue(wrong_value["valid"])
        self.assertFalse(wrong_value["hit"])

    def test_incomplete_is_selection_without_valid_call(self):
        result = dict(status="incomplete", tool="set", arguments={"active": True})
        pos, neg = (assess(row, result) for row in (self.pos, self.neg))
        self.assertTrue(pos["selected"] and pos["incomplete"])
        self.assertFalse(pos["valid"] or pos["hit"])
        self.assertTrue(neg["attempt"] and neg["incomplete"])
        self.assertFalse(neg["false"] or neg["reject"])

    def test_rejection_invalid_and_unknown_function_are_distinct(self):
        rejected = assess(self.neg, from_calls([]))
        invalid = assess(self.neg, from_calls(None))
        unknown = assess(self.neg, from_calls([{"name": "unknown"}]))
        self.assertTrue(rejected["reject"])
        self.assertFalse(rejected["attempt"] or rejected["invalid"])
        self.assertTrue(invalid["invalid"])
        self.assertFalse(invalid["attempt"] or invalid["reject"])
        self.assertTrue(unknown["attempt"] and unknown["foreign"] and unknown["invalid"])
        self.assertFalse(unknown["reject"] or unknown["false"])
        totals = metrics([rejected, invalid, unknown])
        self.assertEqual(totals["correct"], 1)
        self.assertEqual(totals["invalid"], 2)

    def test_multiple_calls_never_hit_but_any_valid_call_counts_as_false(self):
        calls = from_calls([self.call, {"name": "unknown", "arguments": {}}])
        pos, neg = (assess(row, calls) for row in (self.pos, self.neg))
        self.assertTrue(pos["multiple"] and pos["foreign"])
        self.assertFalse(pos["hit"] or pos["selected"])
        self.assertTrue(neg["false"] and neg["valid"])
        self.assertFalse(neg["reject"])
        self.assertEqual(metrics([neg])["neg_false"], 1)


@unittest.skipUnless((EXP8 / "inputs.json").is_file(), "Requires archived experiments 8 and 9")
class SavedTrialTests(unittest.TestCase):
    def check_records(self, records, truth):
        self.assertCountEqual([row["id"] for row in records], list(truth))
        for row in records:
            case = truth[row["id"]]
            self.assertEqual((row["target"], row["group"]), (case["target"], case["group"]))
            flags = assess(case, row["prediction"])
            self.assertEqual({k: row[k] for k in flags}, flags, row["id"])
        return {r["id"]: r["prediction"] for r in records}

    def test_reassess_every_novel_trial_and_verify_shared_inputs(self):
        inputs = read(EXP8 / "inputs.json")
        support_hash = hashlib.sha256((ROOT / SUPPORT).read_bytes()).hexdigest()
        for lang in ("en", "ru"):
            rows = cases(lang)
            encoded = json.dumps(rows, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
            input_hash = hashlib.sha256(encoded.encode()).hexdigest()
            split = "novel_" + lang
            self.assertEqual(input_hash, inputs["sha256"][split])
            self.assertEqual(Counter(r["group"] for r in rows), inputs[lang]["groups"])
            truth = {r["id"]: r for r in rows}
            self.assertEqual(len(truth), len(rows))
            positives = {i: r for i, r in truth.items() if r["group"] == "call"}
            systems = ("toodles", "toodles_cpu", "tact") if lang == "en" else ("toodles",)
            trials = {}
            for system in systems:
                with self.subTest(lang=lang, system=system):
                    run = read(EXP8 / f"{system}-{split}.json")
                    self.assertEqual(run["input_hash"], input_hash)
                    trials[system] = self.check_records(run["results"], truth)
            report = read(EXP9 / f"{lang}.json")
            self.assertEqual(report["input_sha256"], input_hash)
            self.assertEqual(report["support_sha256"], support_hash)
            self.assertEqual(set(report["stats"]), {*ARMS, "oracle"})
            for arm in (*ARMS, "oracle"):
                with self.subTest(lang=lang, arm=arm):
                    records = read(EXP9 / f"{lang}-{arm}.json")
                    answers = self.check_records(records, positives if arm == "oracle" else truth)
                    if arm == "base":
                        self.assertEqual(report["replay_differences"], [])
                        self.assertEqual(answers, trials["toodles"])
