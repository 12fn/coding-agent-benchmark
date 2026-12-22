# Validate nested JSON records and return JSON Pointer errors

Extend `validator.validate(value, schema)` to return a list of dictionaries with exactly
`path` and `code`. The inputs are decoded JSON values and well-formed schemas in the subset
below. The root path is the empty string. Escape object path segments with JSON Pointer
rules (`~` becomes `~0`, then `/` becomes `~1`), and use zero-based indices for arrays.

- Every schema has one `type` from `object`, `array`, `string`, `integer`, `number`,
  `boolean`, and `null`. An integer is a Python int, excluding bool. A number accepts ints
  and floats, excluding bool. A mismatch emits `type` and ends traversal of that value.
- For objects, first emit `required` for missing keys named in `required`, sorted by key.
  Then visit present keys in lexicographic order. Recurse for keys in `properties`.
  Emit `additional` for undeclared keys only when `additionalProperties` is false.
  An absent `properties` or `required` is empty.
- For arrays, recurse into each element in index order if `items` is specified.
- For strings, emit `minLength` if the Unicode code point count is below `minLength`.
- Return an empty list for valid input. Preserve the existing `examples.profile_schema()` export.

## Visible tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
