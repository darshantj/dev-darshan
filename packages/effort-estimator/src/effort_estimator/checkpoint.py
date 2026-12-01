"""Saving and loading trained models.

A checkpoint is one .pt file holding everything needed to use the model again:
the weights, the settings to rebuild the model, and the tokenizer or vocabulary.

It's loaded with weights_only=True. A .pt file is a pickle, and an ordinary pickle can run
code when loaded; weights_only only accepts tensors and plain data (dicts, lists, str,
numbers), so a checkpoint from somewhere else can't run anything.
"""

from pathlib import Path

import torch

FORMAT_VERSION = 1


def save_checkpoint(path: Path, kind: str, state_dict: dict, **data) -> None:
    """Write {format, kind, state_dict, **data}. data must be plain Python values."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"format": FORMAT_VERSION, "kind": kind, "state_dict": state_dict, **data}
    torch.save(payload, path)


def load_checkpoint(path: Path, kind: str | None = None, map_location="cpu") -> dict:
    """Read a checkpoint. With kind set, raise ValueError if the file holds something else."""
    payload = torch.load(path, map_location=map_location, weights_only=True)
    if payload.get("format") != FORMAT_VERSION:
        raise ValueError(f"{path}: unsupported checkpoint format {payload.get('format')!r}")
    if kind is not None and payload["kind"] != kind:
        raise ValueError(f"{path}: expected a {kind!r} checkpoint, found {payload['kind']!r}")
    return payload
