# Build parameterized inventory queries with filters and limits

Extend `query.build_select(columns, filters, *, limit=None)`. The inventory columns are
`sku`, `warehouse`, `quantity`, and `note`. The projection is a list or tuple of
column-name strings. Filters is a mapping from column-name strings to bound values.
Column names in either argument must come from the inventory list. An empty projection,
unknown column, or limit other than a positive
integer (excluding bool) or None raises `ValueError`.

Return `(sql, parameters)`, with parameters as a tuple. Start with `SELECT <columns> FROM inventory`,
using the caller's order and comma-space separators, keeping any duplicate columns.
If filters is nonempty, add ` WHERE `
and join clauses with ` AND ` in lexicographic column order. None uses `column IS NULL`.
Every other value uses `column = ?` with the value appended as a parameter. A limit adds
` LIMIT ?` with the limit appended last. Preserve `catalog.default_columns()` returning
`("sku", "warehouse", "quantity")`.

## Visible tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
