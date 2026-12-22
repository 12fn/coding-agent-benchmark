# Refill independent request token buckets with a supplied clock

The upload gateway budgets requests per tenant and resource. Its initial implementation uses a fixed lifetime budget.

## Tests

From the repository root, run:

```sh
node --test
```
