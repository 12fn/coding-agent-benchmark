from io import StringIO

from etl import summarize_orders
from report import to_json


def test_order_can_move_regions():
    data = StringIO("order_id,region,cents\nA, west ,9\nA,east,14\n")
    assert to_json(summarize_orders(data)) == '[{"region":"EAST","orders":1,"cents":14}]\n'
