"""Exercise the dry-run interface with real encoding and a model stand-in."""
from copy import deepcopy
import json
import unittest
from unittest.mock import Mock, patch

import numpy as np

from toodles.codec3 import TOOLS
from toodles.corpus3 import catalog
from toodles.data import LENGTH
from toodles.infer3 import Recognizer, _object, validate_tools


class InferenceTests(unittest.TestCase):
    def setUp(self):
        self.tool = catalog("ru")["set_timer"]
        self.tool["name"] = "create_timer"

    def test_revision_replaces_transcript_and_empty_does_not_repeat_call(self):
        model = Mock()
        # First use the null candidate. Then choose minutes x60 for each
        # normalized transcript, even if a revision changes the number.
        model.side_effect = [np.array([[1, 0, 0, 0]]), np.array([[1, 7, 0, 0]]),
                             np.array([[1, 7, 0, 0]])]
        with patch("toodles.infer3._load", return_value=("ru", model, np.asarray)) as load:
            r = Recognizer("unused", [self.tool])
            self.tool["name"] = "changed_outside"
            self.assertEqual(r.revise("Поставь таймер"), {
                "status": "incomplete", "tool": "create_timer", "arguments": {}})
            for phrase, seconds in (("Поставь таймер на ПЯТЬ минут!", 300),
                                    ("поставь таймер на 2 минуты", 120)):
                self.assertEqual(r.revise(phrase), {
                    "status": "call", "tool": "create_timer", "arguments": {"seconds": seconds}})
                self.assertEqual(r.revise("...  "), {"status": "no_call"})
            with self.assertRaises(ValueError):
                r.revise("слово " * (LENGTH + 1))
            self.assertEqual(model.call_count, 3)
            self.assertEqual(model.prepare.call_count, 3)
            load.assert_called_once()

    def test_valid_catalog_and_duplicate_keys(self):
        tools = list(catalog("en").values())[:TOOLS]
        tools[0]["parameters"]["additionalProperties"] = False
        validate_tools(tools)
        with self.assertRaises(ValueError):
            json.loads('{"properties":{"x":{}, "x":{}}}', object_pairs_hook=_object)

    def test_reject_invalid_catalogs_before_loading_weights(self):
        invalid = [[], {}, [None], [self.tool, self.tool],
                   [dict(self.tool, name=" ")], [dict(self.tool, description="...")],
                   list(catalog("ru").values())[:TOOLS + 1]]
        for extra in ({"type": "array"}, {"type": "object"}, {"type": ["integer", "null"]},
                      {"type": "number"}, {"enum": [1, 2]}, {"minimum": 1}, {"oneOf": []}):
            tool = deepcopy(self.tool)
            tool["parameters"]["properties"]["seconds"].update(extra)
            invalid.append([tool])
        for extra in ({"required": []}, {"required": ["seconds"] * 2}, {"required": ["other"]},
                      {"required": [None]}, {"properties": []}, {"additionalProperties": True},
                      {"maxProperties": 2}, {"type": "array"}):
            tool = deepcopy(self.tool)
            tool["parameters"].update(extra)
            invalid.append([tool])
        many = {str(i): {"type": "string", "description": "word"} for i in range(4)}
        invalid.append([dict(self.tool, parameters=dict(type="object", properties=many, required=list(many)))])
        with patch("toodles.infer3._load") as load:
            for tools in invalid:
                with self.subTest(tools=tools), self.assertRaises(ValueError):
                    Recognizer("unused", tools)
            load.assert_not_called()


if __name__ == "__main__":
    unittest.main()
