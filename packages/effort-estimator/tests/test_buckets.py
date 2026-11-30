import pytest

from effort_estimator.buckets import bucket_counts, points_to_bucket


@pytest.mark.parametrize(
    ("points", "expected"),
    [
        (None, None),
        (-1, None),
        (float("nan"), None),
        (0, "XS"),
        (1, "XS"),
        (1.5, "S"),
        (2, "S"),
        (3, "S"),
        (4, "M"),
        (5, "M"),
        (6, "L"),
        (8, "L"),
        (8.5, "XL"),
        (9, "XL"),
        (13, "XL"),
        (14, "XXL"),
        (15, "XXL"),
    ],
)
def test_points_to_bucket(points, expected):
    assert points_to_bucket(points) == expected


def test_bucket_counts_empty():
    assert bucket_counts([]) == {"XS": 0, "S": 0, "M": 0, "L": 0, "XL": 0, "XXL": 0}


def test_bucket_counts_skips_none_and_negative():
    assert bucket_counts([None, -2, 0, 1, 3, 8, 13, 21, 40]) == {
        "XS": 2,
        "S": 1,
        "M": 0,
        "L": 1,
        "XL": 1,
        "XXL": 2,
    }
