# Add a standard-input CLI for tag frequency summaries

Complete `node cli.ts [--min N]`, a CLI that reads all UTF-8 input from standard input.
There is one tag per line. The existing `counts.summarize(input, minimum)` counts
nonempty lines after trimming and lowercasing, filters by minimum count, and returns
an array of `{ tag, count }` sorted by tag in JavaScript string order. Preserve
that function and use it for the CLI.

With no arguments, use minimum 1. With `--min N`, N must consist solely of ASCII
digits and denote a positive safe integer. Leading zeros are allowed. On success,
write compact JSON followed by one LF to stdout, leave stderr empty, and exit 0.
With `--help` alone, write `Usage: node cli.ts [--min N]` and one LF to stdout with
exit 0 and empty stderr. Any other arguments write that usage line only to stderr
and exit 2. Help and invalid arguments must work without reading standard input.

## Visible tests

From the repository root, run:

```sh
node --test
```
