# Chunk retrieval documents with overlapping windows and source offsets

Implement `chunker.chunk_text(text, *, max_words, overlap=0)` for the retrieval index.
Words are the maximal runs of non-whitespace characters as in Python's Unicode `\S+`.
Each window includes up to `max_words` words. After a full window, start the next window
`overlap` words before its end. Stop immediately when a window reaches the last word.

Return a list of dictionaries with exactly `text`, `start`, and `end` in window order.
Offsets are zero-based Python string indices with an exclusive end. Start at the first
word's first character and end just after the final word. Preserve intervening source
characters verbatim. A whitespace-only or empty string returns an empty list.

Both sizes must be ints excluding bool. Raise `ValueError` unless `max_words >= 1` and
`0 <= overlap < max_words`, including for empty input. Keep `records.document_id(source, index)`
returning `source` followed by a colon and the decimal index.

## Visible tests

From the repository root, run:

```sh
/models/bench/coding/venvs/grade/bin/python -m pytest
```
