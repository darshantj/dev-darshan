"""Module 1: look at the data before doing anything with it (video 7:52–9:28).

    uv run python scripts/explore_data.py

Prints how big each dataset is, what a typical example looks like, and how many different
characters appear: the number the video calls vocab_size, which Module 2 improves on.
"""

import argparse
import statistics
from collections import Counter
from pathlib import Path

from mini_gpt.data import iter_stories, load_dolly, split_records, tinystories_files


def describe_lengths(lengths: list[int]) -> str:
    q = statistics.quantiles(lengths, n=10)
    return (
        f"median {statistics.median(lengths):,.0f} · 90% under {q[-1]:,.0f} · max {max(lengths):,}"
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raw", type=Path, default=Path("data/raw"))
    args = p.parse_args()

    print("=== TinyStories ===")
    for split in ("train", "validation"):
        lengths, chars = [], Counter()
        for story in iter_stories(tinystories_files(args.raw, split)):
            lengths.append(len(story))
            if split == "validation":
                chars.update(story)
        print(f"{split:>10}: {len(lengths):,} stories, {sum(lengths) / 1e6:,.0f} M characters")
        print(f"{'':>10}  characters per story: {describe_lengths(lengths)}")
    rare = [c for c, n in chars.items() if n < 10]
    print(f"distinct characters (validation): {len(chars)}, of which {len(rare)} appear < 10 times")
    print("most common:", "".join(c for c, _ in chars.most_common(60)).replace("\n", "⏎"))
    print("\nfirst story:\n" + next(iter_stories(tinystories_files(args.raw, "validation"))))

    print("\n=== Dolly 15k ===")
    records = load_dolly(args.raw)
    train, val = split_records(records)
    print(f"{len(records):,} prompt/response pairs → {len(train):,} train, {len(val):,} val")
    for category, n in Counter(r["category"] for r in records).most_common():
        print(f"  {category:<24}{n:>6,}")
    print(f"prompt characters:   {describe_lengths([len(r['prompt']) for r in records])}")
    print(f"response characters: {describe_lengths([len(r['response']) for r in records])}")
    example = min(train, key=lambda r: abs(len(r["response"]) - 200))
    print(
        f"\nexample ({example['category']}):\nUSER: {example['prompt']}\nASSISTANT: {example['response']}"
    )


if __name__ == "__main__":
    main()
