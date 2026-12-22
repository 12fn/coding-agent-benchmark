import re

COLUMNS = ("order_id", "region", "cents")


def normalize_row(row):
    order_id = row["order_id"].strip()
    region = row["region"].strip().upper()
    amount = row["cents"].strip()
    if not order_id or not region or re.fullmatch(r"[+-]?[0-9]+", amount) is None:
        raise ValueError("invalid order")
    return order_id, region, int(amount)
