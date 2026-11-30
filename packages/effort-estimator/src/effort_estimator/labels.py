import torch

from effort_estimator.buckets import BUCKET_LABELS


def encode_labels(labels: list[str]) -> torch.Tensor:
    """["S", "XS", "L"] → tensor([1, 0, 3]), dtype torch.long. Unknown label → ValueError."""
    label_to_index = {label: i for i, label in enumerate(BUCKET_LABELS)}
    indices = []
    for label in labels:
        if label not in label_to_index:
            raise ValueError(f"Unknown label: {label}")
        indices.append(label_to_index[label])
    return torch.tensor(indices, dtype=torch.long)


def class_weights(counts: dict[str, int]) -> torch.Tensor:
    """One float32 weight per label, in BUCKET_LABELS order.
    weight = total / (num_classes * count), so rare sizes count more in the loss.
    A label with count 0 gets weight 0.0 (don't divide by zero).
    """
    total = sum(counts.values())
    num_classes = len(BUCKET_LABELS)
    weights = []
    for label in BUCKET_LABELS:
        count = counts.get(label, 0)
        if count == 0:
            weights.append(0.0)
        else:
            weight = total / (num_classes * count)
            weights.append(weight)
    return torch.tensor(weights, dtype=torch.float32)
