# Batch tenant records under byte and count limits and emit a JSON manifest

Update both `Plan(records []Record, maxRecords, maxBytes int) ([]Batch, error)` and
`Manifest(records []Record, maxRecords, maxBytes int) ([]byte, error)` in package dispatch.

Each Record has Tenant, ID, and Bytes fields. Limits must both be positive, or return
nil and `ErrLimits`. Reject records with an empty tenant or ID, negative byte size,
or size above maxBytes. Return nil and `ErrRecord` on any such record. IDs are opaque
strings and may repeat. Do not trim or mutate inputs. Byte counts and limits fit in int.

Plan first groups by tenant and processes tenants in ascending Go string order, preserving
input order within each group. Within a group, append to the current batch until the next
record would exceed either limit. Start a fresh batch before adding that record.
Return a non-nil empty slice when there are no records. A Batch holds Tenant, IDs in
batch order, and summed Bytes. Do not emit empty batches.

Manifest uses Plan, propagates its errors with nil bytes, and emits compact JSON without
a trailing newline, using encoding/json and the existing Batch tags in field order
(`tenant`, `ids`, `bytes`). An empty plan serializes as `[]`.

## Visible tests

From the repository root, run:

```sh
go test ./...
```
