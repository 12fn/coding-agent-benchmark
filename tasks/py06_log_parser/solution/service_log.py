from datetime import datetime
import re

from levels import LEVELS


LINE = re.compile(
    r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z)"
    r" (\S+) ([a-z][a-z0-9_-]*) - ([^\r\n]*)"
)


def parse_line(line):
    if line.endswith("\r\n"):
        line = line[:-2]
    elif line.endswith("\n"):
        line = line[:-1]
    match = LINE.fullmatch(line)
    if not match:
        return None
    timestamp, level, service, message = match.groups()
    if level not in LEVELS:
        return None
    try:
        datetime.fromisoformat(timestamp)
    except ValueError:
        return None
    return dict(timestamp=timestamp, level=level, service=service, message=message)
