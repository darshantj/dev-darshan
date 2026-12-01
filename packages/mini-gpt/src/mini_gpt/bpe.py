"""Byte-pair encoding (BPE): the kind of tokenizer GPT models use, trained from scratch.

The video uses one token per character (9:28). BPE starts from the 256 possible bytes and
repeatedly merges the most frequent neighbouring pair into a new token, so common chunks
like "the" or "ing" become single tokens. Same text, far fewer tokens, so the model sees
more of it at once.

    tok = BPETokenizer.train(text, vocab_size=4096)
    tok.encode("Once upon a time")  # → [ids]
    tok.decode(tok.encode(s)) == s   # always round-trips
"""

import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from itertools import pairwise
from pathlib import Path

# Text is first split into chunks (words, numbers, punctuation, spaces) and merges never
# cross a chunk boundary, so "dog." and "dog!" share the token for " dog". This is GPT-2's
# split pattern, written for Python's built-in `re` ([^\W\d_] means "a letter").
SPLIT_PATTERN = r"""'(?:[sdmt]|ll|ve|re)| ?[^\W\d_]+| ?\d{1,3}| ?[^\s\w]+|\s+(?!\S)|\s+"""

# Tokens with a job, never produced by merging. Their IDs come after all the merged tokens.
END_OF_TEXT = "<|endoftext|>"  # between documents in pretraining
USER = "<|user|>"  # starts a user message in chat fine-tuning
ASSISTANT = "<|assistant|>"  # starts an assistant reply
END = "<|end|>"  # ends a message; the model learns to stop here
SPECIAL_TOKENS = (END_OF_TEXT, USER, ASSISTANT, END)

Pair = tuple[int, int]


def _pairs(ids: list[int]) -> list[Pair]:
    return list(pairwise(ids))


def _merge(ids: list[int], pair: Pair, new_id: int) -> list[int]:
    """Replace every occurrence of pair in ids with new_id."""
    out, i = [], 0
    while i < len(ids):
        if i + 1 < len(ids) and ids[i] == pair[0] and ids[i + 1] == pair[1]:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


class BPETokenizer:
    def __init__(self, merges: list[Pair], special_tokens: Iterable[str] = SPECIAL_TOKENS):
        self.merges = [tuple(m) for m in merges]  # in the order they were learned
        self.ranks = {pair: 256 + i for i, pair in enumerate(self.merges)}  # pair → new token ID
        self.vocab = {i: bytes([i]) for i in range(256)}
        for pair, new_id in self.ranks.items():
            self.vocab[new_id] = self.vocab[pair[0]] + self.vocab[pair[1]]
        first_special = 256 + len(self.merges)
        self.special = {tok: first_special + i for i, tok in enumerate(special_tokens)}
        self.special_by_id = {i: tok for tok, i in self.special.items()}
        self._split = re.compile(SPLIT_PATTERN)
        self._special_split = re.compile("(" + "|".join(map(re.escape, self.special)) + ")")
        self._cache: dict[str, list[int]] = {}

    # ---- training -------------------------------------------------------------------------

    @classmethod
    def train(cls, text: str, vocab_size: int, special_tokens=SPECIAL_TOKENS, log=None):
        """Learn vocab_size - 256 - len(special_tokens) merges from text.

        Counts each distinct chunk once (with its frequency) and only re-counts the chunks a
        merge actually touches, so training on tens of MB takes minutes, not hours.
        """
        n_merges = vocab_size - 256 - len(special_tokens)
        if n_merges < 0:
            raise ValueError(f"vocab_size must be at least {256 + len(special_tokens)}")
        for tok in special_tokens:
            text = text.replace(tok, " ")  # special tokens are added by hand, never learned

        chunk_counts = Counter(re.findall(SPLIT_PATTERN, text))
        words = [list(chunk.encode("utf-8")) for chunk in chunk_counts]
        freqs = list(chunk_counts.values())

        pair_counts: Counter[Pair] = Counter()
        where: defaultdict[Pair, set[int]] = defaultdict(set)  # pair → words containing it
        for w, (ids, freq) in enumerate(zip(words, freqs, strict=True)):
            for pair in _pairs(ids):
                pair_counts[pair] += freq
                where[pair].add(w)

        merges: list[Pair] = []
        for step in range(n_merges):
            if not pair_counts:
                break  # nothing left to merge: the text is too small for this vocab_size
            # Most frequent pair; ties go to the smallest pair, so training is repeatable.
            best = min(pair_counts, key=lambda p: (-pair_counts[p], p))
            new_id = 256 + len(merges)
            merges.append(best)
            for w in list(where[best]):
                old = words[w]
                for pair in _pairs(old):
                    pair_counts[pair] -= freqs[w]
                    if pair_counts[pair] <= 0:
                        del pair_counts[pair]
                    where[pair].discard(w)
                new = _merge(old, best, new_id)
                words[w] = new
                for pair in _pairs(new):
                    pair_counts[pair] += freqs[w]
                    where[pair].add(w)
            if log and (step + 1) % 500 == 0:
                log(f"  {step + 1}/{n_merges} merges")
        return cls(merges, special_tokens)

    # ---- encoding -------------------------------------------------------------------------

    @property
    def vocab_size(self) -> int:
        return 256 + len(self.merges) + len(self.special)

    def _encode_chunk(self, chunk: str) -> list[int]:
        cached = self._cache.get(chunk)
        if cached is not None:
            return cached
        ids = list(chunk.encode("utf-8"))
        while len(ids) >= 2:
            # Apply the earliest-learned merge first, exactly as in training.
            pair = min(_pairs(ids), key=lambda p: self.ranks.get(p, float("inf")))
            if pair not in self.ranks:
                break
            ids = _merge(ids, pair, self.ranks[pair])
        if len(self._cache) < 500_000:  # common words repeat endlessly; cache them
            self._cache[chunk] = ids
        return ids

    def encode_ordinary(self, text: str) -> list[int]:
        """Encode text, treating special-token strings as plain text."""
        ids: list[int] = []
        for chunk in self._split.findall(text):
            ids.extend(self._encode_chunk(chunk))
        return ids

    def encode(self, text: str, allow_special: bool = True) -> list[int]:
        """Encode text. With allow_special, "<|end|>" etc. become their single special token."""
        if not allow_special or not self.special:
            return self.encode_ordinary(text)
        ids: list[int] = []
        for part in self._special_split.split(text):
            if part in self.special:
                ids.append(self.special[part])
            elif part:
                ids.extend(self.encode_ordinary(part))
        return ids

    def decode(self, ids: Iterable[int]) -> str:
        out = bytearray()
        for i in ids:
            if i in self.special_by_id:
                out.extend(self.special_by_id[i].encode("utf-8"))
            else:
                out.extend(self.vocab[i])
        return out.decode("utf-8", errors="replace")  # a cut-off multi-byte char → "�"

    # ---- saving ---------------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "type": "bpe",
            "pattern": SPLIT_PATTERN,
            "merges": [list(m) for m in self.merges],
            "special_tokens": list(self.special),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BPETokenizer":
        if data.get("type") != "bpe" or data.get("pattern") != SPLIT_PATTERN:
            raise ValueError("not a tokenizer saved by this version of mini-gpt")
        return cls([tuple(m) for m in data["merges"]], data["special_tokens"])

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict()))

    @classmethod
    def load(cls, path: Path) -> "BPETokenizer":
        return cls.from_dict(json.loads(path.read_text()))
