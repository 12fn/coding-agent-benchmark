# Avoid double-counting overlapping service uptime intervals

Uptime spans originate from overlapping collectors. The dashboard clips them to a reporting window and displays covered seconds.

## Tests

From the repository root, run:

```sh
go test ./...
```
