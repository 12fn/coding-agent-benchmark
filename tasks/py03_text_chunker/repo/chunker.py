def chunk_text(text, *, max_words, overlap=0):
    words = text.split()
    return [
        {"text": " ".join(words[index:index + max_words]), "start": 0, "end": len(text)}
        for index in range(0, len(words), max_words)
    ]
