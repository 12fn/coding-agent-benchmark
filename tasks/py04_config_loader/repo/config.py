import json

from settings import DEFAULTS, parse_bool, parse_port


def load_config(path, env):
    with open(path, encoding="utf-8") as stream:
        values = json.load(stream)
    if not isinstance(values, dict):
        raise ValueError("settings must be an object")

    merged = dict(DEFAULTS)
    for key in DEFAULTS:
        name = f"APP_{key.upper()}"
        if env.get(name):
            merged[key] = env[name]

    for key in DEFAULTS:
        if key in values:
            merged[key] = values[key]

    host = merged["host"]
    if not isinstance(host, str) or not host.strip():
        raise ValueError("invalid host")
    return {"host": host.strip(), "port": parse_port(merged["port"]), "debug": parse_bool(merged["debug"])}
