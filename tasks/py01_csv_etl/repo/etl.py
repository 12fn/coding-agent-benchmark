import csv

from ledger import normalize_row


def summarize_orders(source):
    regions = {}
    for row in csv.DictReader(source):
        _, region, cents = normalize_row(row)
        record = regions.setdefault(region, {"region": region, "orders": 0, "cents": 0})
        record["orders"] += 1
        record["cents"] += cents
    return list(regions.values())
