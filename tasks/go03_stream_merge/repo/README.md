# Fan in event streams while honoring closure and cancellation

The event feed combines channels from several collectors. An idle collector currently prevents active collectors from forwarding events.

## Tests

From the repository root, run:

```sh
go test ./...
```
