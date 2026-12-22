import json


def to_json(records):
    return json.dumps(records, separators=(",", ":")) + "\n"
