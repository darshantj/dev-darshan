"""What the estimator returns. Kept free of torch, so the CLI's formatting runs anywhere."""

from dataclasses import dataclass


@dataclass
class Prediction:
    bucket: str
    points: float | None  # typical story points for that bucket, from train
    confidence: float  # the model's probability for that bucket
    probabilities: dict[str, float]  # every bucket, in BUCKET_LABELS order
