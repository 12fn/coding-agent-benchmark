# Avoid double-counting overlapping service uptime intervals

Fix `uptime.Covered(window Span, samples []Span) int`. A Span has integer Start and
End offsets in seconds and represents the half-open interval [Start, End).
Return the number of distinct seconds inside window that appear in any sample.
Samples can be in arbitrary order. Clip to the window. Ignore empty and reversed
samples. An empty or reversed window returns zero. Offsets may be negative and
the length of a valid window fits in an int. Do not mutate samples.
Preserve `FormatSeconds(seconds int) string`, which adds the suffix `s`.

## Visible tests

From the repository root, run:

```sh
go test ./...
```
