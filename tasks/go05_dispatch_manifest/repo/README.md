# Batch tenant records under byte and count limits and emit a JSON manifest

The export dispatcher currently sends a single batch per tenant. The remote ingestion service enforces both record count and payload size limits.

## Tests

From the repository root, run:

```sh
go test ./...
```
