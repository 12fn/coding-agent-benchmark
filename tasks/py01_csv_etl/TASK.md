# Summarize order exports by region

The billing dashboard reads CSV order exports. Update `etl.summarize_orders(source)` and
`ledger.normalize_row(row)`. The dashboard places the result directly into a JSON response.

- The input is an open text stream with a CSV header of exactly `order_id,region,cents`, in that order. Use Python's standard CSV dialect with strict parsing. Malformed CSV, an invalid or missing header, missing or extra fields, and invalid values raise `ValueError`. Blank physical lines between records may be ignored.
- `normalize_row` takes a dictionary of strings keyed by the three column names and returns a tuple `(order_id, region, cents)`. Strip surrounding whitespace from the ID and region, uppercase the region, and reject empty IDs or regions. Parse the trimmed cents field as an integer using ASCII decimal digits and an optional leading sign.
- The last record for an ID wins globally, even if it moves to a different region. IDs are case-sensitive. Each surviving order contributes one order and its signed amount.
- Return a list of dictionaries with exactly `region`, `orders`, and `cents`, sorted by region. A header-only file returns an empty list.
- Keep `report.to_json(records)` returning compact JSON with a trailing newline.

## Visible tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
