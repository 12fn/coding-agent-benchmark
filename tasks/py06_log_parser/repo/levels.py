LEVELS = {"DEBUG", "INFO", "WARN", "ERROR"}


def is_alert(level):
    return level in {"WARN", "ERROR"}
