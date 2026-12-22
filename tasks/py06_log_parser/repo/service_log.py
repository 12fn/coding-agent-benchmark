from levels import LEVELS


def parse_line(line):
    parts = line.split()
    if len(parts) != 5:
        return None
    timestamp, level, service, separator, message = parts
    if level not in LEVELS or separator != "-":
        return None
    return dict(timestamp=timestamp, level=level, service=service, message=message)
