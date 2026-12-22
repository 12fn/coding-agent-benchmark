import re

DEFAULTS = {"host": "localhost", "port": 8080, "debug": False}


def parse_port(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value.strip()):
        value = int(value)
    if type(value) is not int or not 1 <= value <= 65535:
        raise ValueError("invalid port")
    return value


def parse_bool(value):
    if isinstance(value, str):
        value = {"true": True, "false": False}.get(value.strip().lower())
    if type(value) is not bool:
        raise ValueError("invalid debug setting")
    return value
