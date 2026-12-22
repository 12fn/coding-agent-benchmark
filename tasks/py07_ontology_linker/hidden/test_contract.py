from copy import deepcopy
import pytest
from linker import link_entities
from exporter import entity_url


@pytest.mark.parametrize("text,entities,expected", [
    ("no match", [], []),
    ("", [{"id":"a","name":"a"}], []),
    ("..!", [{"id":"a","name":"!"}], []),
    ("cab CA ab", [{"id":"a","name":"ab"}], [("a",7,9)]),
    ("New York City", [{"id":"1","name":"new york"},{"id":"2","name":"york city"}], [("1",0,8)]),
    ("NEW_york, 9", [{"id":"2","name":"new", "priority":99},{"id":"1","name":"new york 9"}], [("1",0,11)]),
    ("x", [{"id":"a","name":"x"},{"id":"z","name":"x","priority":1}], [("z",0,1)]),
    ("x", [{"id":"z","name":"x"},{"id":"a","name":"x"}], [("a",0,1)]),
    ("x", [{"id":"a","name":"other","priority":-1,"aliases":["x"]},{"id":"z","name":"x"}], [("z",0,1)]),
    ("α: M&A / m a", [{"id":"m","name":"M A","aliases":["m-a","m+a"]}], [("m",3,6),("m",9,12)]),
    ("wh $42", [{"id":"c","name":"#","aliases":["wh 42"]}], [("c",0,6)]),
])
def test_linking(text, entities, expected):
    before = deepcopy(entities)
    assert link_entities(text, entities) == [
        {"id":id, "start":start, "end":end, "text":text[start:end]} for id,start,end in expected
    ]
    assert entities == before


def test_glossary_url():
    assert entity_url("team/a b") == "/glossary/team%2Fa%20b"
