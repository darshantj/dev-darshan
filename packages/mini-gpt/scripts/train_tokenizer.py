"""Module 2: train the BPE tokenizer on TinyStories, and compare it with characters.

    uv run python scripts/train_tokenizer.py
    uv run python scripts/train_tokenizer.py --vocab-size 8192 --sample-mb 50

Learns from the train split only. Writes data/processed/tokenizer.json.
"""

import argparse
import statistics
import time
from pathlib import Path

from mini_gpt.bpe import BPETokenizer
from mini_gpt.data import iter_stories, tinystories_files


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raw", type=Path, default=Path("data/raw"))
    p.add_argument("--out", type=Path, default=Path("data/processed/tokenizer.json"))
    p.add_argument("--vocab-size", type=int, default=4096)
    p.add_argument("--sample-mb", type=float, default=20, help="train text used to learn merges")
    args = p.parse_args()

    sample, size = [], 0
    for story in iter_stories(tinystories_files(args.raw, "train")):
        sample.append(story)
        size += len(story)
        if size >= args.sample_mb * 1e6:
            break
    print(
        f"training BPE (vocab {args.vocab_size:,}) on {len(sample):,} stories, {size / 1e6:.1f} MB…"
    )
    started = time.perf_counter()
    tok = BPETokenizer.train("\n".join(sample), args.vocab_size, log=print)
    print(
        f"trained in {time.perf_counter() - started:.0f}s: {len(tok.merges):,} merges, "
        f"{len(tok.special)} special tokens"
    )
    tok.save(args.out)

    first = [tok.vocab[256 + i].decode("utf-8", "replace") for i in range(20)]
    last = [
        tok.vocab[256 + i].decode("utf-8", "replace")
        for i in range(len(tok.merges) - 10, len(tok.merges))
    ]
    print("first merges:", " | ".join(repr(t) for t in first))
    print("last merges: ", " | ".join(repr(t) for t in last))

    # Characters vs BPE, measured on validation stories the tokenizer never saw.
    val = list(iter_stories(tinystories_files(args.raw, "validation"), limit=2000))
    chars = sum(len(s) for s in val)
    tokens = [len(tok.encode_ordinary(s)) for s in val]
    print(f"\non {len(val):,} validation stories:")
    print(f"  characters (the video's approach): {chars:,} tokens, vocab {len(set(''.join(val)))}")
    print(f"  BPE:                               {sum(tokens):,} tokens, vocab {tok.vocab_size:,}")
    print(
        f"  → {chars / sum(tokens):.2f} characters per token; a median story is "
        f"{statistics.median(tokens):.0f} tokens instead of {statistics.median(map(len, val)):.0f}"
    )

    example = val[0][:120]
    pieces = [tok.decode([i]) for i in tok.encode_ordinary(example)]
    print(f"\nexample: {example!r}\n→ {len(pieces)} tokens: " + "|".join(pieces))
    print(f"\nsaved {args.out}")


if __name__ == "__main__":
    main()
