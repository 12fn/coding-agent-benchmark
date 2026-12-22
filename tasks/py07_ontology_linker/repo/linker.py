from words import words_with_spans


def link_entities(text, entities):
    by_name = {entity["name"].lower(): entity["id"] for entity in entities}
    return [
        {"id": by_name[word], "start": start, "end": end, "text": text[start:end]}
        for word, start, end in words_with_spans(text) if word in by_name
    ]
