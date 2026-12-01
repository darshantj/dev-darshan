import pytest

from mini_gpt.bpe import ASSISTANT, END, END_OF_TEXT, SPECIAL_TOKENS, USER, BPETokenizer

TEXT = (
    "Once upon a time, there was a little dog. The dog liked to play. "
    "One day, the little dog saw a big cat. The cat was happy to play with the dog. "
) * 20


@pytest.fixture(scope="module")
def tok():
    return BPETokenizer.train(TEXT, vocab_size=300)


def test_vocab_size(tok):
    assert tok.vocab_size == 300
    assert len(tok.merges) == 300 - 256 - len(SPECIAL_TOKENS)


@pytest.mark.parametrize(
    "text",
    ["Once upon a time", "Héllo wörld 👋 — 123,456!", "  spaces\n\nand\ttabs ", "", "x"],
)
def test_round_trip(tok, text):
    assert tok.decode(tok.encode(text)) == text


def test_merges_make_text_shorter(tok):
    text = "The little dog liked to play."
    assert len(tok.encode(text)) < len(text.encode("utf-8"))


def test_first_merge_is_the_most_frequent_pair():
    tok = BPETokenizer.train("aaab aaab aaab", vocab_size=256 + len(SPECIAL_TOKENS) + 1)
    assert tok.merges == [(ord("a"), ord("a"))]


def test_training_is_deterministic():
    assert BPETokenizer.train(TEXT, 290).merges == BPETokenizer.train(TEXT, 290).merges


def test_special_tokens_are_single_ids(tok):
    ids = tok.encode(f"{USER}hi{END}{ASSISTANT}hello{END}{END_OF_TEXT}")
    for special in SPECIAL_TOKENS:
        assert ids.count(tok.special[special]) >= 1
    assert ids[0] == tok.special[USER]
    assert tok.decode(ids) == f"{USER}hi{END}{ASSISTANT}hello{END}{END_OF_TEXT}"


def test_special_tokens_can_be_treated_as_text(tok):
    ids = tok.encode(END, allow_special=False)
    assert tok.special[END] not in ids
    assert tok.decode(ids) == END


def test_special_tokens_in_training_text_are_ignored():
    tok = BPETokenizer.train((END_OF_TEXT + "ab ") * 50, vocab_size=280)
    learned = {tok.vocab[256 + i] for i in range(len(tok.merges))}
    assert not any(b"<|" in token for token in learned)


def test_save_and_load(tmp_path, tok):
    path = tmp_path / "tok" / "tokenizer.json"
    tok.save(path)
    copy = BPETokenizer.load(path)
    assert copy.merges == tok.merges and copy.special == tok.special
    assert copy.encode(TEXT[:200]) == tok.encode(TEXT[:200])


def test_too_small_vocab_raises():
    with pytest.raises(ValueError):
        BPETokenizer.train(TEXT, vocab_size=100)
