from words import words_with_spans


def link_entities(text, entities):
    index = {}
    for entity in entities:
        for label in [entity["name"], *entity.get("aliases", ())]:
            phrase = tuple(word for word, _, _ in words_with_spans(label))
            if not phrase:
                continue
            lengths = index.setdefault(phrase[0], {})
            choices = lengths.setdefault(len(phrase), {})
            candidate = (-entity.get("priority", 0), entity["id"])
            if phrase not in choices or candidate < choices[phrase]:
                choices[phrase] = candidate

    words = words_with_spans(text)
    tokens = [word for word, _, _ in words]
    matches = []
    start = 0
    while start < len(words):
        lengths = index.get(tokens[start], {})
        for size in sorted(lengths, reverse=True):
            end = start + size
            candidate = lengths[size].get(tuple(tokens[start:end]))
            if candidate is not None:
                low, high = words[start][1], words[end - 1][2]
                matches.append({"id": candidate[1], "start": low, "end": high, "text": text[low:high]})
                start = end
                break
        else:
            start += 1
    return matches
