from query import build_select


def test_filter_and_limit():
    assert build_select(["sku"], {"warehouse":"west"}, limit=4) == (
        "SELECT sku FROM inventory WHERE warehouse = ? LIMIT ?", ("west",4)
    )
