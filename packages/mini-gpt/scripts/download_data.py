"""Module 1: download TinyStories (pretraining) and Dolly 15k (chat) into data/raw/.

    uv run python scripts/download_data.py

About 1 GB in total. Files you already have are skipped.
"""

import argparse
from pathlib import Path

from mini_gpt.data import download


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--raw", type=Path, default=Path("data/raw"))
    args = p.parse_args()
    download(args.raw)
    print(f"done: {args.raw}/tinystories and {args.raw}/dolly")


if __name__ == "__main__":
    main()
