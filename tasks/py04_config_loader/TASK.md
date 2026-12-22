# Apply explicit environment overrides to service settings

Fix `config.load_config(path, env)`. It reads a UTF-8 JSON object from a filesystem path
and returns a dictionary containing only `host`, `port`, and `debug`. Defaults are
`localhost`, `8080`, and `False`. Recognized file keys override defaults, then keys
`APP_HOST`, `APP_PORT`, and `APP_DEBUG` in the supplied string mapping override file values.
An empty override is still an override. Ignore unrelated file and environment keys.

Validate the final values after applying precedence. Strip the host and require a nonempty
string. Port accepts an integer (excluding bool) or a trimmed string of ASCII digits,
in the range 1–65535. Debug accepts a bool or a trimmed, case-insensitive `true` or
`false` string. Bad values or a JSON root other than an object raise `ValueError`.
Do not change `banner.address(config)`, which formats the host and port as `host:port`.

## Visible tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
