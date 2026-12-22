# Parse service log lines and preserve message text

The collector parses one line at a time and routes alerts by level. Its current reader handles only single-word payloads.

## Tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
