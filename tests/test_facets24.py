"""Contradictions depend on the command and descriptions, never identifiers."""
import unittest
from benchmarks.facets24 import features


def schema(description, kind=None, label=""):
    props={} if not kind else {"n":dict(type=kind,description=label)}
    return dict(name="unknown",description=description,parameters=dict(properties=props))


class Facets(unittest.TestCase):
    def test_antagonistic_modifiers(self):
        for lang,text,other in [
            ("en","move the conveyor forward","Move the conveyor backward"),
            ("ru","поверни на юг","Повернуть датчик на север"),
            ("en","switch to manual metering","Enable automatic metering"),
            ("ru","увеличь размер","Уменьшить размер"),
            ("en","read the maximum level","Read the minimum level"),
            ("ru","замерь температуру","Измерить влажность"),
            ("en","activate the east gate","Activate the west gate"),
            ("ru","нарисуй круг","Нарисовать треугольник"),
            ("en","move all files","Move a single file"),
            ("ru","сохрани в облако","Сохранить локально"),
        ]:
            with self.subTest(text=text):
                self.assertGreaterEqual(features(text,schema(other),lang)[0],1)

    def test_agreement_and_unrelated_qualifiers(self):
        for lang,text,desc in [
            ("en","reduce fan speed","Reduce motor speed"),
            ("en","raise the volume","Adjust playback volume"),
            ("en","move the camera right now","Move the front camera"),
            ("ru","включи свет","Включить или выключить свет"),
            ("ru","выключи ночной свет","Включить или выключить ночной свет"),
            ("en","enable auto pause","Enable or disable auto pause"),
            ("en","make it blue","Set the object's color"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(features(text,schema(desc),lang)[0],0)

    def test_descriptions_and_roles(self):
        tool=schema("Allow or deny sensor access","boolean","Whether microphone use is allowed")
        for text in ("grant camera access","who has permission to use my microphone"):
            self.assertGreater(features(text,tool,"en")[0],1)
        self.assertEqual(features("grant microphone access",tool,"en")[0],0)
        tool["name"]="open_camera"
        tool["parameters"]["properties"]["west"]=tool["parameters"]["properties"].pop("n")
        self.assertEqual(features("grant microphone access",tool,"en")[0],0)

    def test_values_bounded_and_stable(self):
        for desc in ("", "Blue", "West in summer", "Enable the west lamp"):
            for text in ("","east","hello","disable the east lamp actually never mind"):
                f=features(text,schema(desc),"en")
                self.assertEqual(len(f),50)
                self.assertTrue(all(isinstance(x,float) for x in f))
                self.assertTrue(0<=f[0]<=4)
