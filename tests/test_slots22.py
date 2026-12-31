"""Small transfer checks on free-form descriptions, including opaque identifiers."""
from copy import deepcopy
import unittest

from benchmarks.slots22 import resolve, _directed
from toodles.data import words


def answer(lang, text, description, specs, name="service", values=None):
    properties={key:dict(type=kind,description=label) for key,kind,label in specs}
    tool=dict(name=name,description=description,
              parameters=dict(type="object",properties=properties,required=list(properties)))
    raw=dict(tool=name,status="incomplete",arguments=values or {})
    before=deepcopy((tool,raw))
    result=resolve(words(text),lang,tool,raw)
    assert (tool,raw)==before
    return result


class SlotRules(unittest.TestCase):
    def test_phrase_and_copies(self):
        for lang,text,description,field,expected in [
            ("en","check if jasper is in the warehouse","Look up warehouse inventory","Item name","jasper"),
            ("en","read the latest version of cadmium","Read a model release","Release title","cadmium"),
            ("ru","скажи доступен ли орфей для импорта","Проверить наличие проекта","Имя проекта","орфей"),
            ("ru","архив когда последний перенос","Узнать дату переноса пакета","Название пакета","архив"),
        ]:
            for k in ("input","arbitrary_id"):
                with self.subTest(text=text,key=k):
                    result=answer(lang,text,description,[(k,"string",field)])
                    self.assertEqual(result["arguments"],{k:expected})

    def test_explicit_access(self):
        for lang,text,description,label,expected in [
            ("en","revoke export permission","Grant or deny the ability to export","Whether export is allowed",False),
            ("en","give users of quartz permission to build","Allow users to build","Whether users are allowed",True),
            ("en","allow owners only","Allow editing","Whether regular users can edit",False),
            ("ru","отзови право создавать заметки","Управление доступом","Разрешить создание заметок",False),
            ("ru","дай сотрудникам право ставить оценки","Настроить права","Могут ли сотрудники оценивать",True),
        ]:
            with self.subTest(text=text):
                result=answer(lang,text,description,[("y","boolean",label)],values={"y":not expected})
                self.assertIs(result["arguments"].get("y"),expected)

    def test_distinct_roles_independent_of_order(self):
        for lang,text,labels,pair in [
            ("en","ship from kyoto to osaka",["Origin city","Destination city"],["kyoto","osaka"]),
            ("ru","отправь из бреста в минск",["Город отправления","Город назначения"],["бреста","минск"]),
        ]:
            specs=[("target","string",labels[0]),("source","string",labels[1])]
            for desc in [specs,specs[::-1]]:
                result=answer(lang,text,"Shipment",desc)
                self.assertEqual(result["arguments"],dict(target=pair[0],source=pair[1]))

    def test_multiword_and_ambiguous_pairs_are_not_guessed(self):
        props={"x":{"description":"Sender"},"y":{"description":"Recipient"}}
        for text in ("from mia to anna maria","from aida to ed and from tess to jo","from amy to amy"):
            self.assertEqual(_directed(words(text),"en",props,list(props)),{})
