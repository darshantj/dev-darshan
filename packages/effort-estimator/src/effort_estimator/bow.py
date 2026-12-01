"""Bag of words: text → tokens → IDs → a (N, vocab size) tensor of word counts."""

import re
from collections import Counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # only for the type hint; torch is imported inside vectorize
    import torch

TOKEN_RE = re.compile(r"<code>|<url>|<stacktrace>|[a-z0-9]+")
UNK = "<unk>"


def tokenize(text: str) -> list[str]:
    """Lowercase, then TOKEN_RE.findall."""
    return TOKEN_RE.findall(text.lower())


class Vocabulary:
    """Token ↔ ID. ID 0 is always <unk>."""

    def __init__(self, tokens: list[str]):
        """tokens excludes <unk>; it's added at ID 0."""
        if UNK in tokens:
            raise ValueError(f"{UNK} is added automatically, don't pass it in")
        if len(set(tokens)) != len(tokens):
            raise ValueError("tokens must be unique")
        self.tokens = [UNK, *tokens]
        self.token_to_id = {token: i for i, token in enumerate(self.tokens)}

    @classmethod
    def build(cls, texts: list[str], min_count: int = 5, max_size: int = 5000) -> "Vocabulary":
        """Count tokens across texts. Keep those seen ≥ min_count times, most frequent first,
        at most max_size tokens in total (including <unk>). Ties: alphabetical."""
        if max_size < 1:
            raise ValueError("max_size must be at least 1, for <unk>")
        counts = Counter()
        for text in texts:
            counts.update(tokenize(text))
        # Count descending, then alphabetical. Counter.most_common breaks ties by insertion
        # order, which would make the vocabulary depend on the row order of the data.
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        kept = [token for token, count in ranked if count >= min_count]
        return cls(kept[: max_size - 1])

    def __len__(self) -> int:
        return len(self.tokens)

    def encode(self, tokens: list[str]) -> list[int]:
        """Token → ID; unknown tokens → 0."""
        return [self.token_to_id.get(token, 0) for token in tokens]

    def to_dict(self) -> dict:
        """JSON-friendly form, for saving next to a trained model."""
        return {"tokens": self.tokens[1:]}

    @classmethod
    def from_dict(cls, data: dict) -> "Vocabulary":
        return cls(list(data["tokens"]))


def vectorize(texts: list[str], vocab: Vocabulary) -> "torch.Tensor":
    """(N, len(vocab)) float32 tensor of log1p(word counts)."""
    import torch  # here, not at the top, so the rest of the module works without torch (CI)

    counts = torch.zeros(len(texts), len(vocab), dtype=torch.float32)
    for row, text in enumerate(texts):
        for token_id, count in Counter(vocab.encode(tokenize(text))).items():
            counts[row, token_id] = count
    return counts.log1p()
