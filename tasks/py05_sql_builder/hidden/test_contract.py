import pytest
from catalog import default_columns
from query import build_select


@pytest.mark.parametrize("columns,filters,limit,expected", [
    (["sku"], {}, None, ("SELECT sku FROM inventory", ())),
    (["note","sku"], {"warehouse":"west","note":None}, None,
     ("SELECT note, sku FROM inventory WHERE note IS NULL AND warehouse = ?", ("west",))),
    (["quantity"], {"warehouse":"w","quantity":0,"sku":"O'Reilly"}, 2,
     ("SELECT quantity FROM inventory WHERE quantity = ? AND sku = ? AND warehouse = ? LIMIT ?", (0,"O'Reilly","w",2))),
    (["sku","sku"], {"sku":""}, None, ("SELECT sku, sku FROM inventory WHERE sku = ?", ("",))),
    (["warehouse"], {}, 1, ("SELECT warehouse FROM inventory LIMIT ?", (1,))),
])
def test_query(columns, filters, limit, expected):
    assert build_select(columns, filters, limit=limit) == expected


@pytest.mark.parametrize("columns,filters,limit", [
    ([], {}, None), (["unknown"], {}, None), (["sku"], {"bad":1}, None),
    (["sku"], {}, 0), (["sku"], {}, True), (["sku"], {}, 3.5), (["sku"], {}, -1),
])
def test_invalid_query(columns, filters, limit):
    with pytest.raises(ValueError):
        build_select(columns, filters, limit=limit)


def test_default_columns():
    assert default_columns() == ("sku","warehouse","quantity")
