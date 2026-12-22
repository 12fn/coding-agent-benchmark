import csv

from ledger import COLUMNS, normalize_row


def summarize_orders(source):
    totals = {}
    reader = csv.DictReader(source, strict=True)
    try:
        if reader.fieldnames != list(COLUMNS):
            raise ValueError("invalid header")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("invalid row")
            order_id, region, cents = normalize_row(row)
            totals[order_id] = (region, cents)
    except csv.Error as error:
        raise ValueError("invalid CSV") from error

    regions = {}
    for region, cents in totals.values():
        record = regions.setdefault(region, {"region": region, "orders": 0, "cents": 0})
        record["orders"] += 1
        record["cents"] += cents
    return [regions[region] for region in sorted(regions)]
