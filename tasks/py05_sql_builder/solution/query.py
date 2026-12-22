from catalog import COLUMNS


def build_select(columns, filters, *, limit=None):
    if not columns or any(column not in COLUMNS for column in columns):
        raise ValueError("invalid projection")
    if any(key not in COLUMNS for key in filters):
        raise ValueError("invalid filter field")
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("invalid limit")

    sql = f"SELECT {', '.join(columns)} FROM inventory"
    clauses = []
    parameters = []
    for key in sorted(filters):
        value = filters[key]
        if value is None:
            clauses.append(f"{key} IS NULL")
        else:
            clauses.append(f"{key} = ?")
            parameters.append(value)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    if limit is not None:
        sql += " LIMIT ?"
        parameters.append(limit)
    return sql, tuple(parameters)
