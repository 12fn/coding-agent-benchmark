# Extract shared billing calculations while preserving invoices and receipts

The invoice feed and printable receipt use the same rounding policy. The reporting team needs to reuse those calculations without importing either rendering entry point.

## Tests

From the repository root, run:

```sh
node --test
```
