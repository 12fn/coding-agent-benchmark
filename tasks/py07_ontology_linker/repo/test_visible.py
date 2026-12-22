from linker import link_entities


def test_prefer_longer_alias():
    entities = [{"id":"ny", "name":"NY", "aliases":["New York"]}, {"id":"n", "name":"New"}]
    assert link_entities("in New-York.", entities) == [
        {"id":"ny", "start":3, "end":11, "text":"New-York"}
    ]
