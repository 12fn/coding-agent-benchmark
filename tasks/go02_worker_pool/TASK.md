# Run bounded parallel work with ordered results and cancellation

Update `worker.Map(ctx context.Context, inputs []string, workers int,
fn func(context.Context, string) (string, error)) ([]Result, error)`.
Each call to fn receives the supplied context and one input. fn may do concurrent-safe
work and may return both a value and an error. It cooperates with cancellation.

- A worker count below one returns nil results and `ErrWorkerCount`, even for empty
  input or an already canceled context. If the context is already canceled, return
  nil results and `ctx.Err()` without calling fn.
- Otherwise process inputs concurrently, using at most workers simultaneous calls.
  If there are enough available inputs and workers, a blocked callback must not
  prevent a different worker from starting. Invoke fn once per index on a normal run,
  including duplicated values, and keep each value and per-item error in its input
  position as `Result{Value: value, Err: err}`. Per-item failures do not stop other work.
- On cancellation, stop scheduling queued jobs, wait for callbacks already running
  to exit, and return nil results and `ctx.Err()`. A callback already claimed as
  cancellation happens may run. Do not call fn after Map returns.
- A valid empty run returns a non-nil empty slice and nil error. Preserve
  `JobKey(value)` returning `job:` followed by value.

## Visible tests

From the repository root, run:

```sh
go test ./...
```
