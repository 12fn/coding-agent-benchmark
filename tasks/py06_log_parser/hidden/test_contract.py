import pytest
from levels import is_alert
from service_log import parse_line

STAMP = "2024-02-29T23:59:59Z"


@pytest.mark.parametrize("suffix,level,service,message", [
    (" DEBUG web-2 - ", "DEBUG", "web-2", ""),
    (" WARN svc_a -  delayed - queue \r\n", "WARN", "svc_a", " delayed - queue "),
    (" ERROR app - café\t🦉\n", "ERROR", "app", "café\t🦉"),
    (" INFO a - ready", "INFO", "a", "ready"),
])
def test_records(suffix, level, service, message):
    assert parse_line(STAMP + suffix) == dict(timestamp=STAMP, level=level, service=service, message=message)


@pytest.mark.parametrize("line", [
    "2023-02-29T00:00:00Z INFO a - x", "2024-01-01T23:59:60Z INFO a - x",
    "2024-01-01T00:00:00+00:00 INFO a - x",
    STAMP+" INFO A - x", STAMP+"  WARN a - x", STAMP+" warn a - x",
    STAMP+" INFO a - x\ny", STAMP+" INFO a - x\r", STAMP+" INFO a -",
])
def test_invalid_line(line):
    assert parse_line(line) is None


def test_alert_routing():
    assert [name for name in ("INFO","WARN","ERROR","DEBUG") if is_alert(name)] == ["WARN","ERROR"]
