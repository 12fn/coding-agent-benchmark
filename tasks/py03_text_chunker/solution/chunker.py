from textutil import token_spans


def chunk_text(text, *, max_words, overlap=0):
    if type(max_words) is not int or type(overlap) is not int:
        raise ValueError("window sizes must be integers")
    if max_words < 1 or not 0 <= overlap < max_words:
        raise ValueError("invalid window sizes")

    spans = token_spans(text)
    chunks = []
    first = 0
    while first < len(spans):
        last = min(first + max_words, len(spans))
        start, end = spans[first][0], spans[last - 1][1]
        chunks.append({"text": text[start:end], "start": start, "end": end})
        if last == len(spans):
            break
        first = last - overlap
    return chunks
