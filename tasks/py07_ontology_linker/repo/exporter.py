from urllib.parse import quote


def entity_url(id):
    return "/glossary/" + quote(id, safe="")
