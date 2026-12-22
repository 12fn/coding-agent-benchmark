# Resolve ontology aliases and ambiguous overlapping mentions

Implement `linker.link_entities(text, entities)` for a glossary importer. Entities are dictionaries
with a unique string `id`, a string `name`, optional `aliases` (a list of strings), and
optional integer `priority` (default 0). Each name and alias is a match candidate.

Use `words.words_with_spans` for both labels and input. The helper splits into maximal
ASCII alphanumeric runs, lowercases them, and retains their Python string offsets.
Ignore labels with no tokens. A match consists of consecutive tokens equal to a label,
even across punctuation and whitespace. Repeated equivalent labels for an entity
produce a single candidate at that position.

Scan tokens from left to right. At the current token, choose the matching candidate with
the most tokens. For equal lengths prefer higher priority, then lexicographically smaller
ID. After a match, resume at the token following it. Otherwise advance one token.

Return a list of dictionaries with exactly `id`, `start`, `end`, and `text`, in source
order. Start at the first token's first character, end just after the final token, and
slice the original text using those offsets. Do not mutate the entities. Preserve the
helper's existing tokenization and `exporter.entity_url(id)` behavior.

## Visible tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
