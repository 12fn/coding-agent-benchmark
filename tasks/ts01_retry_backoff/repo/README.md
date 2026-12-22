# Retry transient operations with capped exponential backoff

The ingestion client delegates transient-status classification and retry timing to separate modules.

## Tests

From the repository root, run:

```sh
node --test
```
