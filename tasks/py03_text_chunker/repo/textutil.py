import re


def token_spans(text):
    return [match.span() for match in re.finditer(r"\S+", text)]
