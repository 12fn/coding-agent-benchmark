import pytest
from chunker import chunk_text


@pytest.mark.parametrize("source,size,overlap,spans", [
    ("", 1, 0, []),
    (" \u2003\n ", 8, 7, []),
    ("  café!\n\t🦉  fin ", 2, 1, [(2,10),(9,15)]),
    ("a b c d", 2, 0, [(0,3),(4,7)]),
    ("a b c d", 3, 2, [(0,5),(2,7)]),
    ("one", 7, 6, [(0,3)]),
    ("x x x", 1, 0, [(0,1),(2,3),(4,5)]),
    ("a\u2003b", 2, 1, [(0,3)]),
])
def test_windows(source, size, overlap, spans):
    assert chunk_text(source, max_words=size, overlap=overlap) == [
        {"text":source[a:b], "start":a, "end":b} for a,b in spans
    ]


@pytest.mark.parametrize("size,overlap", [(0,0),(-1,0),(2,-1),(2,2),(True,0),(3,False),(2.0,0)])
def test_invalid_sizes_still_fail_on_empty_input(size, overlap):
    with pytest.raises(ValueError):
        chunk_text("", max_words=size, overlap=overlap)
