import unittest

from benchmarks import abstain45 as gate


def example(desc, value, key="x"):
    tool = dict(name="fresh", description=desc,
                parameters=dict(properties={key: dict(type="integer", description=value)}))
    pred = dict(status="call", tool=tool["name"], arguments={key: 4})
    return [tool], pred


class AbstainTests(unittest.TestCase):
    def test_numeric_role(self):
        for desc, field, total, each in (
            ("Set units per box", "Units per box", "set 4 boxes", "set 4 units per box"),
            ("Задать число книг в каждом пакете", "Количество книг в одном пакете",
             "нужно 4 пакета", "задай число книг в пакете 4"),
        ):
            tools, pred = example(desc, field)
            self.assertEqual(gate.abstain(total, tools, pred, {}, posthoc=True)["status"], "no_call")
            self.assertIs(gate.abstain(each, tools, pred, {}, posthoc=True), pred)
            self.assertIs(gate.abstain(total, tools, pred, {"rate"}, posthoc=True), pred)
            self.assertIs(gate.abstain(total, tools, pred, {}), pred)

    def test_refusals_and_unit_conversion(self):
        for status in ("no_call", "incomplete"):
            p = dict(status=status)
            self.assertIs(gate.abstain("set 3", [], p, {}), p)
        tools, pred = example("Set an interval", "seconds")
        pred["arguments"]["x"] = 240
        self.assertIs(gate.abstain("set 4 mins", tools, pred, {}, posthoc=True), pred)

    def test_replay(self):
        for lang, report in gate.read(gate.OUT / "summary.json").items():
            calibration = gate.calibrate(lang)
            self.assertEqual(calibration, report["calibration"])
            for panel in ("regression", "replication", "validation", "transfer"):
                self.assertEqual(gate.evaluate(panel, lang, calibration["excluded"]), report[panel])
