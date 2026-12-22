# Extract shared billing calculations while preserving invoices and receipts

Extract the duplicated billing calculations into a new module, `billing_math.ts`.
Export `lineTotal(line: { unitCents: number; units: number }): number` (multiply the
two fields) and `taxFor(netCents: number, basisPoints: number): number` (use
`Math.round(netCents * basisPoints / 10_000)`). Inputs are finite numbers for
which the arithmetic is finite. Rounding follows JavaScript, including negative ties.

Make `invoice.ts` call the shared functions for line totals and tax. Make
`receipt.ts` use the exported tax function. Preserve both established exports and
their output.

- `invoice(lines, basisPoints)` returns `{ items, netCents, taxCents, grossCents }`.
  Items contain `{ sku, cents }` in the supplied order, including repeated SKUs.
  Sum the item amounts for net, calculate tax once on net, and sum net and tax
  for gross. Empty input gives empty items and zero totals.
- `taxLabel(cents, basisPoints)` returns `Tax: <rounded amount> cents`.

## Visible tests

From the repository root, run:

```sh
node --test
```
