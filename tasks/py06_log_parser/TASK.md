# Parse service log lines and preserve message text

Update `service_log.parse_line(line)` to parse the wire format
`YYYY-MM-DDTHH:MM:SSZ LEVEL service - message`. Structural spaces are single ASCII
spaces. A single trailing LF or CRLF may be present. Require an actual UTC calendar
timestamp to the second (no leap seconds, fractions, or offsets), and a level from
`DEBUG`, `INFO`, `WARN`, `ERROR`. The service matches `[a-z][a-z0-9_-]*`.

Return a dictionary with exactly `timestamp`, `level`, `service`, and `message`, all strings.
The message can be empty and must retain all characters after the delimiter, including
leading and trailing spaces. Embedded CR or LF is invalid. Return None for malformed
lines. Keep `levels.is_alert(level)` returning true only for WARN and ERROR.

## Visible tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
