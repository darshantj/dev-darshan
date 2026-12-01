"""Scores for size predictions. Plain Python, no torch, so the tests run in CI."""

from collections.abc import Sequence

from effort_estimator.buckets import BUCKET_LABELS


def _check(y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str]) -> dict[str, int]:
    """Validate the inputs and return label → position. Silent bad input is how metrics lie."""
    if len(y_true) != len(y_pred):
        raise ValueError(f"y_true has {len(y_true)} items but y_pred has {len(y_pred)}")
    if len(y_true) == 0:
        raise ValueError("cannot score empty inputs")
    index = {label: i for i, label in enumerate(labels)}
    if len(index) != len(labels):
        raise ValueError(f"labels must be unique, got {list(labels)}")
    unknown = sorted((set(y_true) | set(y_pred)) - index.keys())
    if unknown:
        raise ValueError(f"unknown labels {unknown}, expected one of {list(labels)}")
    return index


def confusion_matrix(
    y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str] = BUCKET_LABELS
) -> list[list[int]]:
    """matrix[i][j] = number of items with true label labels[i], predicted labels[j]."""
    index = _check(y_true, y_pred, labels)
    matrix = [[0] * len(labels) for _ in labels]
    for true, pred in zip(y_true, y_pred, strict=True):
        matrix[index[true]][index[pred]] += 1
    return matrix


def accuracy(y_true: Sequence[str], y_pred: Sequence[str]) -> float:
    """Share of predictions that match exactly."""
    labels = sorted(set(y_true) | set(y_pred))  # any label set works; this only checks lengths
    _check(y_true, y_pred, labels)
    return sum(t == p for t, p in zip(y_true, y_pred, strict=True)) / len(y_true)


def macro_f1(
    y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str] = BUCKET_LABELS
) -> float:
    """Average F1 over all labels. A class with precision + recall == 0 has F1 = 0."""
    matrix = confusion_matrix(y_true, y_pred, labels)
    f1s = []
    for i in range(len(labels)):
        true_positive = matrix[i][i]
        predicted_as = sum(row[i] for row in matrix)  # column sum
        truly = sum(matrix[i])  # row sum
        precision = true_positive / predicted_as if predicted_as else 0.0
        recall = true_positive / truly if truly else 0.0
        if precision + recall == 0:
            f1s.append(0.0)
        else:
            f1s.append(2 * precision * recall / (precision + recall))
    return sum(f1s) / len(f1s)


def within_one_accuracy(
    y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str] = BUCKET_LABELS
) -> float:
    """Share of predictions at most one bucket away from the truth (by position in labels)."""
    index = _check(y_true, y_pred, labels)
    close = sum(abs(index[t] - index[p]) <= 1 for t, p in zip(y_true, y_pred, strict=True))
    return close / len(y_true)
