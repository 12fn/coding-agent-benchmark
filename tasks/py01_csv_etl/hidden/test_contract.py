from io import StringIO
import pytest

from etl import summarize_orders
from ledger import normalize_row

HEADER = "order_id,region,cents\n"


@pytest.mark.parametrize("rows,expected", [
    ("", []),
    ("A,z,5\nB,a,6\n", [("A", 1, 6), ("Z", 1, 5)]),
    ("a, x , +4\nB,X,-9\n", [("X", 2, -5)]),
    ('"A,1",west,2\n"A,1",west,10\n', [("WEST", 1, 10)]),
    ("a,x,1\nA,y,2\n a ,y,3\n", [("Y", 2, 5)]),
    ('"A\n1",west,2\n\n"A\n1",east,3\n', [("EAST", 1, 3)]),
])
def test_rollups(rows, expected):
    assert summarize_orders(StringIO(HEADER + rows)) == [
        dict(region=region, orders=count, cents=cents) for region, count, cents in expected
    ]


@pytest.mark.parametrize("data", [
    "", "region,order_id,cents\n", HEADER+"A,X\n", HEADER+"A,X,1,2\n",
    HEADER+" ,X,1\n", HEADER+"A, ,1\n", HEADER+"A,X,1_0\n", HEADER+"A,X,١\n",
    HEADER+'A,X,"1', HEADER+'A,"X"Y,1\n',
])
def test_invalid_export(data):
    with pytest.raises(ValueError):
        summarize_orders(StringIO(data))


def test_normalize_row():
    assert normalize_row(dict(order_id=" abc ", region=" nw ", cents=" -02 ")) == ("abc", "NW", -2)
