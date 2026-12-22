def matches_type(value, kind):
    allowed = {
        "object": (dict,), "array": (list,), "string": (str,), "integer": (int,),
        "number": (int, float), "boolean": (bool,), "null": (type(None),),
    }
    return type(value) in allowed[kind]


def pointer_part(key):
    return key.replace("~", "~0").replace("/", "~1")
