# Combine least-recently-used eviction with per-entry expiration

Product names are cached close to the catalog adapter. The original cache caps entry count but can leave stale records resident.

## Tests

From the repository root, run:

```sh
node --test
```
