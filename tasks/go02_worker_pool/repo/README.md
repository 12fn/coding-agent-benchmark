# Run bounded parallel work with ordered results and cancellation

The document sync worker indexes each input and places per-document errors back into the caller’s original order.

## Tests

From the repository root, run:

```sh
go test ./...
```
