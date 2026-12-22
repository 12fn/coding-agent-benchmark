# Parse exact binary storage sizes with fractional units

Extend `size.ParseBytes(raw string) (int64, error)` for a service quota file.
Trim surrounding Unicode whitespace. Read a decimal using ASCII digits and an
optional dot followed by at least one digit. There must be at least one digit
before the dot. An optional case-sensitive unit follows, with zero or more ASCII
spaces or tabs between the amount and the unit. Units are B, KiB, MiB, and GiB,
with multipliers 1, 1024, 1048576, and 1073741824. An omitted unit means B.
Signs, grouping, scientific notation, and other units are invalid.

Return the exact product in bytes. If invalid, non-integral in bytes, or outside
the signed int64 range, return zero and `ErrSize`. Do not round or truncate.
Preserve `QuotaLabel(bytes int64)`, which formats decimal bytes and the suffix ` B`.

## Visible tests

From the repository root, run:

```sh
go test ./...
```
