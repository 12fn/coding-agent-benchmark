from catalog import COLUMNS


def build_select(columns, filters, *, limit=None):
    if not columns or any(column not in COLUMNS for column in columns):
        raise ValueError("invalid projection")
    return f"SELECT {', '.join(columns)} FROM inventory", ()
