import math
import random

import pytest

from effort_estimator.bow import UNK, Vocabulary, tokenize, vectorize

TEXTS = [
    "fix the login bug",
    "fix the logout bug",
    "add login page",
    "fix crash in <code>",
    "the page is slow",
    "update docs",
]


def test_tokenize():
    assert tokenize("Fix NPE in <code>!") == ["fix", "npe", "in", "<code>"]


def test_tokenize_keeps_all_placeholders():
    assert tokenize("see <url> and <stacktrace>") == ["see", "<url>", "and", "<stacktrace>"]


def test_unk_is_id_zero_and_unknown_words_encode_to_it():
    vocab = Vocabulary.build(TEXTS, min_count=1)
    assert vocab.tokens[0] == UNK
    assert vocab.encode([UNK]) == [0]
    assert vocab.encode(["fix", "zebra"])[1] == 0
    assert vocab.encode(["fix"]) != [0]


def test_min_count_drops_rare_words():
    vocab = Vocabulary.build(TEXTS, min_count=2)
    assert "logout" not in vocab.tokens  # seen once
    assert "login" in vocab.tokens  # seen twice


def test_max_size_keeps_the_most_frequent_words():
    vocab = Vocabulary.build(TEXTS, min_count=1, max_size=3)
    assert len(vocab) == 3
    # fix: 3, the: 3, then bug/login/page: 2. Ties go alphabetically, so fix before the.
    assert vocab.tokens == [UNK, "fix", "the"]


def test_ties_are_alphabetical():
    vocab = Vocabulary.build(["b a", "a b", "c"], min_count=1)
    assert vocab.tokens == [UNK, "a", "b", "c"]


def test_shuffled_input_gives_the_same_vocabulary():
    expected = Vocabulary.build(TEXTS, min_count=1).tokens
    for seed in range(5):
        shuffled = TEXTS.copy()
        random.Random(seed).shuffle(shuffled)
        assert Vocabulary.build(shuffled, min_count=1).tokens == expected


def test_round_trip_through_dict():
    vocab = Vocabulary.build(TEXTS, min_count=1)
    restored = Vocabulary.from_dict(vocab.to_dict())
    tokens = tokenize("fix the zebra page <code>")
    assert restored.encode(tokens) == vocab.encode(tokens)
    assert len(restored) == len(vocab)


def test_unk_cannot_be_passed_in():
    with pytest.raises(ValueError):
        Vocabulary([UNK, "a"])


def test_vectorize():
    torch = pytest.importorskip("torch")  # skips only this test when torch isn't installed
    vocab = Vocabulary.build(TEXTS, min_count=1)
    x = vectorize(["fix fix zebra", ""], vocab)

    assert x.shape == (2, len(vocab))
    assert x.dtype == torch.float32
    fix_id = vocab.encode(["fix"])[0]
    assert x[0, fix_id].item() == pytest.approx(math.log1p(2))
    assert x[0, 0].item() == pytest.approx(math.log1p(1))  # zebra → <unk>
    assert x[0].count_nonzero() == 2
    assert torch.equal(x[1], torch.zeros(len(vocab)))
