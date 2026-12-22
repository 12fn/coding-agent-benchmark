from chunker import chunk_text
from records import document_id


def test_two_overlapping_chunks():
    assert chunk_text("red green blue", max_words=2, overlap=1) == [
        {"text":"red green", "start":0, "end":9},
        {"text":"green blue", "start":4, "end":14},
    ]
    assert document_id("manual", 1) == "manual:1"
