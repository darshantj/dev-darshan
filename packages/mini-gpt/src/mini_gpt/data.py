"""Module 1: the two datasets.

Pretraining: TinyStories (roneneldan/TinyStories, CDLA-Sharing-1.0), short stories in simple
English, made for training small models.
Chat: databricks-dolly-15k (CC BY-SA 3.0), ~15,000 human-written instruction → response pairs.
"""

import json
import random
from collections.abc import Iterator
from pathlib import Path

TINYSTORIES_REPO = "roneneldan/TinyStories"
DOLLY_REPO = "databricks/databricks-dolly-15k"
DOLLY_FILE = "databricks-dolly-15k.jsonl"


def download(raw_dir: Path) -> None:
    """Download both datasets from the Hugging Face Hub into raw_dir (skips files it has)."""
    from huggingface_hub import hf_hub_download, snapshot_download

    snapshot_download(
        TINYSTORIES_REPO,
        repo_type="dataset",
        allow_patterns=["data/*.parquet"],
        local_dir=raw_dir / "tinystories",
    )
    hf_hub_download(DOLLY_REPO, DOLLY_FILE, repo_type="dataset", local_dir=raw_dir / "dolly")


def tinystories_files(raw_dir: Path, split: str) -> list[Path]:
    """The parquet files for split ("train" or "validation"), in a fixed order."""
    files = sorted((raw_dir / "tinystories" / "data").glob(f"{split}-*.parquet"))
    if not files:
        raise FileNotFoundError(f"no {split} parquet files under {raw_dir}; run download first")
    return files


def iter_stories(files: list[Path], limit: int | None = None) -> Iterator[str]:
    """Each story's text, stripped, skipping empty ones. Reads one file at a time, so the
    whole dataset never has to fit in memory."""
    import pyarrow.parquet as pq

    count = 0
    for path in files:
        for text in pq.read_table(path, columns=["text"]).column("text").to_pylist():
            if text and text.strip():
                yield text.strip()
                count += 1
                if limit is not None and count >= limit:
                    return


def load_dolly(raw_dir: Path) -> list[dict]:
    """Dolly records as {"prompt", "response", "category"}.

    Some records come with a reference text ("context"), for example a Wikipedia paragraph
    to summarise. It goes into the prompt after the instruction, the way a user would paste
    it into a chat.
    """
    records = []
    with (raw_dir / "dolly" / DOLLY_FILE).open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            prompt = row["instruction"].strip()
            if (row.get("context") or "").strip():
                prompt += "\n\n" + row["context"].strip()
            response = row["response"].strip()
            if prompt and response:
                records.append(
                    {"prompt": prompt, "response": response, "category": row["category"]}
                )
    return records


def split_records(records: list, val_fraction: float = 0.05, seed: int = 1337):
    """Shuffle once with a fixed seed, then hold out val_fraction → (train, val).
    The same split every run, so scores are comparable between runs."""
    if not 0 < val_fraction < 1:
        raise ValueError("val_fraction must be between 0 and 1")
    shuffled = records[:]
    random.Random(seed).shuffle(shuffled)
    n_val = max(1, int(len(shuffled) * val_fraction))
    return shuffled[n_val:], shuffled[:n_val]


def encode_stories(tok, stories, log=None):
    """Module 2: all stories as one stream of token IDs, each followed by <|endoftext|>, as a
    uint16 numpy array (2 bytes per token: IDs must be below 65,536)."""
    import numpy as np

    from mini_gpt.bpe import END_OF_TEXT

    if tok.vocab_size > 2**16:
        raise ValueError("vocab_size must fit in uint16 (at most 65,536)")
    eot = tok.special[END_OF_TEXT]
    ids: list[int] = []
    for n, story in enumerate(stories, 1):
        ids.extend(tok.encode_ordinary(story))
        ids.append(eot)
        if log and n % 200_000 == 0:
            log(f"  {n:,} stories, {len(ids):,} tokens")
    return np.array(ids, dtype=np.uint16)
