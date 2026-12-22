# Retry transient operations with capped exponential backoff

Update `retry.ts`'s exported async function `retry<T>(operation, options): Promise<T>`.
Call the operation with one-based attempt numbers and return its first successful value.
An operation can return a value, return a promise, or throw synchronously.

Options are `attempts`, the maximum total calls, `baseMs` and `maxMs`, the backoff delays,
`sleep(ms)`, an async delay function, and optional `shouldRetry(error, attempt)`.
Before calling anything, reject with RangeError unless the three numbers are safe
integers with attempts at least one and both delays nonnegative.

After a failure with attempts remaining, call the predicate if present. Retry only
when it returns true, or when absent. Call and await sleep with
`min(maxMs, baseMs * 2 ** (attempt - 1))` before the next attempt, including delay 0.
On the final failure or a predicate veto, reject with the original thrown value.
If the predicate throws or sleep rejects, propagate that failure immediately.
Preserve `errors.isTransientStatus(status)` accepting 429 and 500 through 599.

## Visible tests

From the repository root, run:

```sh
node --test
```
