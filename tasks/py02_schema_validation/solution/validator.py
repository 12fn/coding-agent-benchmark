from fields import matches_type, pointer_part


def validate(value, schema):
    errors = []

    def visit(item, rule, path):
        kind = rule["type"]
        if not matches_type(item, kind):
            errors.append({"path": path, "code": "type"})
            return
        if kind == "array" and "items" in rule:
            for index, child in enumerate(item):
                visit(child, rule["items"], f"{path}/{index}")
        if kind == "object":
            for key in sorted(set(rule.get("required", ())) - item.keys()):
                errors.append({"path": f"{path}/{pointer_part(key)}", "code": "required"})
            properties = rule.get("properties", {})
            for key in sorted(item):
                child_path = f"{path}/{pointer_part(key)}"
                if key in properties:
                    visit(item[key], properties[key], child_path)
                elif rule.get("additionalProperties") is False:
                    errors.append({"path": child_path, "code": "additional"})
        if kind == "string" and len(item) < rule.get("minLength", 0):
            errors.append({"path": path, "code": "minLength"})

    visit(value, schema, "")
    return errors
