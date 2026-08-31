"""Small tests that do not need the API key or network."""

from src.evaluate import has_citation, is_refusal, groundedness_score


def test_has_citation_true():
    assert has_citation("You have the right of access [1].") is True


def test_has_citation_false():
    assert has_citation("You have the right of access.") is False


def test_is_refusal():
    assert is_refusal("This is not covered in the provided guidance.") is True


def test_groundedness_perfect_overlap():
    sources = [{"text": "the right of access lets you get a copy"}]
    score = groundedness_score("right of access copy", sources)
    assert score == 1.0