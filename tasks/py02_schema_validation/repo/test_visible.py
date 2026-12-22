from examples import profile_schema
from validator import validate


def test_profile_with_empty_name():
    assert validate({"name": ""}, profile_schema()) == [
        {"path": "/name", "code": "minLength"}
    ]
