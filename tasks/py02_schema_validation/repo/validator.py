from fields import matches_type


def validate(value, schema):
    if not matches_type(value, schema["type"]):
        return [{"path": "", "code": "type"}]
    return []
