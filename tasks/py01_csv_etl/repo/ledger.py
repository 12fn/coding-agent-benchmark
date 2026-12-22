COLUMNS = ("order_id", "region", "cents")


def normalize_row(row):
    return row["order_id"], row["region"], int(row["cents"])
