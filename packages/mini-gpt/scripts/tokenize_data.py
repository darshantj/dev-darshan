"""Module 2: turn every story into token IDs (video 9:28–14:27, "encode the whole dataset").

    uv run python scripts/tokenize_data.py                       # all of TinyStories
    uv run python scripts/tokenize_data.py --max-stories 300000  # quicker, smaller

Needs data/processed/tokenizer.json (scripts/train_tokenizer.py). Writes train.bin, val.bin
and meta.json next to it: one long stream of uint16 token IDs per split.
"""

import argparse
import json
import time
from itertools import islice
from pathlib import Path

from mini_gpt.bpe import BPETokenizer
from mini_gpt.data import encode_stories, iter_stories, tinystories_files


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raw", type=Path, default=Path("data/raw"))
    p.add_argument("--processed", type=Path, default=Path("data/processed"))
    p.add_argument("--max-stories", type=int, help="cap on train stories (default: all)")
    args = p.parse_args()

    tok = BPETokenizer.load(args.processed / "tokenizer.json")
    started = time.perf_counter()
    tokens = {}
    for split, source, limit in [("train", "train", args.max_stories), ("val", "validation", None)]:
        print(f"encoding {split}…")
        stories = iter_stories(tinystories_files(args.raw, source))
        ids = encode_stories(tok, islice(stories, limit) if limit else stories, log=print)
        ids.tofile(args.processed / f"{split}.bin")
        tokens[split] = len(ids)
        print(f"  {split}.bin: {len(ids):,} tokens ({ids.nbytes / 1e6:,.0f} MB)")

    meta = {"vocab_size": tok.vocab_size, "tokens": tokens, "max_stories": args.max_stories}
    (args.processed / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"done in {time.perf_counter() - started:.0f}s")


if __name__ == "__main__":
    main()
