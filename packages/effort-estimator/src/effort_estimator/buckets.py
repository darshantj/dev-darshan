import math

BUCKETS: list[tuple[float, str]] = [
    (1, "XS"),
    (3, "S"),
    (5, "M"),
    (8, "L"),
    (13, "XL"),
]
OVERFLOW_BUCKET = "XXL"
BUCKET_LABELS = [label for _, label in BUCKETS] + [OVERFLOW_BUCKET]


def points_to_bucket(points: float | None) -> str | None:
    """Map story points to a size label.
    0-1 -> XS,
    2-3 -> S,
    4-5 -> M,
    6-8 -> L,
    9-13 -> XL,
    14+ -> XXL,
    Negative or None -> None.
    Fractional points round up to the next bucket (e.g. 1.5 -> S).
    """
    if points is None or math.isnan(points) or points < 0:
        return None
    for upper, label in BUCKETS:
        if points <= upper:
            return label
    return OVERFLOW_BUCKET


def bucket_counts(points_list: list[float | None]) -> dict[str, int]:
    """Count how many tasks fall into each size bucket. Skipping None results."""
    counts = dict.fromkeys(BUCKET_LABELS, 0)
    for points in points_list:
        bucket = points_to_bucket(points)
        if bucket is not None:
            counts[bucket] += 1
    return counts
