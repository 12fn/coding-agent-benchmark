# Refill independent request token buckets with a supplied clock

Implement a token bucket per key in `limiter.ts`'s `RateLimiter`. Keep
`new RateLimiter(capacity: number, refillPerSecond: number, now: () => number)`
and `allow(key: string, cost = 1): boolean`. Capacity is a positive safe integer.
The refill rate is a finite nonnegative number. Invalid constructor arguments or
a cost other than a positive safe integer raise RangeError before reading the clock.

The clock returns finite nonnegative, nondecreasing milliseconds. A key starts
with a full bucket on its first call. At each call add elapsed milliseconds
times refillPerSecond divided by 1000, preserving fractional tokens and capping at
capacity. Advance the key's timestamp even when denying a request. If tokens
cover the cost, subtract the cost and return true. Otherwise spend no tokens and
return false. Costs above capacity are valid requests that always return false.
All keys are independent. Preserve `client.bucketKey(tenant, resource)`, which
joins the URL-encoded tenant and resource with a colon.

## Visible tests

From the repository root, run:

```sh
node --test
```
