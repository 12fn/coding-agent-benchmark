# Roll up active JSON events by normalized source

Fix `rollup.rollup(input: unknown[])`, where input is a decoded JSON array.
Count only records with `active` strictly equal to true and a nonempty string
`source` after trimming. Normalize the source with JavaScript trim and
toLowerCase before grouping. Ignore nulls, arrays, primitives, and invalid records.
Return an array of objects with exactly `source` and `count`, sorted by source
using JavaScript's default string sort. An empty collection returns `[]`.
Do not mutate input. Preserve `events.normalize`, which returns normalized valid
records with either boolean active value and undefined for invalid records.

## Visible tests

From the repository root, run:

```sh
node --test
```
