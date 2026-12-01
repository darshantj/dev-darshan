"""A trained size model, ready to use: text in, size out (Lesson 2.6).

Module 2 has one kind of model, "bow": Vocabulary → word counts → MLP.
The GPT joins it in Module 6 behind the same interface.
"""

from pathlib import Path

import pandas as pd
import torch

from effort_estimator.bow import Vocabulary, vectorize
from effort_estimator.buckets import BUCKET_LABELS
from effort_estimator.checkpoint import load_checkpoint
from effort_estimator.clean import build_text
from effort_estimator.mlp import MLP
from effort_estimator.prediction import Prediction
from effort_estimator.training import pick_device, predict_logits


def bucket_points(train: pd.DataFrame) -> dict[str, float]:
    """Median story points per bucket in train: what "M" means in points."""
    medians = train.groupby("bucket")["storypoint"].median()
    return {label: float(medians[label]) for label in BUCKET_LABELS if label in medians}


class Estimator:
    def __init__(
        self,
        model: MLP,
        vocab: Vocabulary,
        points: dict[str, float],
        device: torch.device,
        name: str = "bow",
    ):
        self.model = model.to(device).eval()
        self.vocab = vocab
        self.points = points
        self.device = device
        self.name = name

    def probabilities(self, texts: list[str]) -> torch.Tensor:
        """Cleaned texts → (N, 6) probabilities, on the CPU."""
        logits = predict_logits(self.model, (vectorize(texts, self.vocab).to(self.device),))
        return torch.softmax(logits, dim=-1).cpu()

    def predict(self, df: pd.DataFrame) -> list[str]:
        """Same interface as the baselines: a DataFrame with a cleaned `text` column → buckets."""
        probs = self.probabilities(df["text"].tolist())
        return [BUCKET_LABELS[i] for i in probs.argmax(dim=1).tolist()]

    def estimate(self, title: str, description: str | None = None) -> Prediction:
        """Raw issue text → a Prediction, cleaned exactly as the training data was."""
        probs = self.probabilities([build_text(title, description)])[0].tolist()
        best = max(range(len(probs)), key=probs.__getitem__)
        label = BUCKET_LABELS[best]
        return Prediction(
            bucket=label,
            points=self.points.get(label),
            confidence=probs[best],
            probabilities=dict(zip(BUCKET_LABELS, probs, strict=True)),
        )


def load_estimator(path: Path, device: str = "auto") -> Estimator:
    """Rebuild the model from a checkpoint written by scripts/train_bow.py."""
    payload = load_checkpoint(path, kind="bow")
    cfg = payload["model_config"]
    model = MLP(cfg["in_features"], cfg["hidden"], cfg["out_features"])
    model.load_state_dict(payload["state_dict"])
    vocab = Vocabulary.from_dict(payload["vocab"])
    name = payload.get("name", path.stem)
    return Estimator(model, vocab, payload["bucket_points"], pick_device(device), name)
