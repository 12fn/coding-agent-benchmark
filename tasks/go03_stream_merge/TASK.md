# Fan in event streams while honoring closure and cancellation

Implement `stream.Merge(ctx context.Context, inputs ...<-chan Event) <-chan Event`.
Return a non-nil receive-only channel promptly, including for open inputs. Forward
each received Event exactly once while the context is live. Preserve order from
each individual input. Interleaving across inputs is unspecified. Repeated equal
events are valid, and the input channels are distinct. Any open input must be able
to make progress even when other inputs have no values.

Ignore nil input channels. Close the output when all non-nil inputs have closed and
their events have been forwarded, or promptly when the context is canceled, even if
the consumer stops receiving or inputs never close. A send racing with cancellation may
complete. A context canceled before the call yields a closed channel without consuming
input. Never close an input channel. Keep `Event` and `Format(Event)` unchanged.

## Visible tests

From the repository root, run:

```sh
go test ./...
```
