import pytest
from validator import validate


@pytest.mark.parametrize("item,rule,expected", [
    (None, {"type":"null"}, []),
    (True, {"type":"integer"}, [("", "type")]),
    (False, {"type":"number"}, [("", "type")]),
    (2.0, {"type":"integer"}, [("", "type")]),
    (2.0, {"type":"number"}, []),
    ("🦉", {"type":"string", "minLength":2}, [("", "minLength")]),
    ([1,"2",3.0], {"type":"array","items":{"type":"integer"}}, [("/1","type"),("/2","type")]),
    ([1,None], {"type":"array"}, []),
    ([], {"type":"object","required":["x"]}, [("", "type")]),
    ({"p":1}, {"type":"object"}, []),
    ({"z":1,"a/~":False}, {
        "type":"object", "required":["z","b","a"], "additionalProperties":False,
        "properties":{"a/~":{"type":"string"}},
    }, [("/a","required"),("/b","required"),("/a~1~0","type"),("/z","additional")]),
    ({"": [None]}, {"type":"object","properties":{"":{"type":"array","items":{"type":"boolean"}}}},
     [("//0","type")]),
])
def test_validation(item, rule, expected):
    got = validate(item, rule)
    want = [{"path": path, "code": code} for path, code in expected]
    # TASK.md does not say whether a missing key is reported at the key ("/a") or at the object that
    # lacks it (""), so both count. Only `required` entries may differ, and one style must be used throughout.
    at_object = [{"path": path.rpartition("/")[0], "code": code} if code == "required" else {"path": path, "code": code}
                 for path, code in expected]
    assert got in (want, at_object)
