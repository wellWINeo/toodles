import unittest

from toodles.copy11 import repair


def schema(description, label):
    fields = {"value": {"type": "string", "description": label}}
    return {"name": "x", "description": description, "parameters": {"properties": fields}}


class CopyTests(unittest.TestCase):
    def setUp(self):
        self.tool = schema("Select a folder", "Folder name")
        self.base = dict(status="call", tool="x", arguments={"value": "folder"})

    def test_adjacent_value_keeps_other_fields_and_input(self):
        self.tool["parameters"]["properties"]["limit"] = {"type": "integer", "description": "Count"}
        self.base["arguments"]["limit"] = 4
        got = repair("select the sunrise folder for 4".split(), "en", self.tool, self.base)
        self.assertEqual(got["arguments"], {"value": "sunrise", "limit": 4})
        self.assertEqual(self.base["arguments"]["value"], "folder")

    def test_russian_inflection_and_incomplete_call(self):
        tool = schema("Выбрать папку", "Название папки")
        raw = dict(status="incomplete", tool="x", arguments={})
        got = repair("выбери папку март".split(), "ru", tool, raw)
        self.assertEqual(got, dict(status="call", tool="x", arguments={"value": "март"}))

    def test_skip_revisions_quantifiers_and_ambiguity(self):
        for text in ("select folder march no june", "select every folder",
                     "select folder march and folder june"):
            with self.subTest(text=text):
                self.assertIs(repair(text.split(), "en", self.tool, self.base), self.base)

    def test_bypass_room_multiple_strings_and_rejection(self):
        self.assertIs(repair("select room west".split(), "en", schema("Pick a room", "Room"), self.base),
                      self.base)
        no_call = {"status": "no_call"}
        self.assertIs(repair("select folder mars".split(), "en", self.tool, no_call), no_call)
        self.tool["parameters"]["properties"]["second"] = {"type": "string", "description": "Target"}
        self.assertIs(repair("select folder mars".split(), "en", self.tool, self.base), self.base)
