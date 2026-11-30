import pytest

torch = pytest.importorskip("torch")  # skips the file when torch isn't installed (as in CI)

from effort_estimator.buckets import BUCKET_LABELS, bucket_counts
from effort_estimator.labels import class_weights, encode_labels

# encode_labels


def test_encode_labels_docstring_example():
    assert encode_labels(["S", "XS", "L"]).tolist() == [1, 0, 3]


def test_encode_labels_follows_bucket_order():
    assert encode_labels(BUCKET_LABELS).tolist() == list(range(len(BUCKET_LABELS)))


def test_encode_labels_returns_long_tensor():
    encoded = encode_labels(["M", "XXL"])
    assert encoded.dtype == torch.long
    assert encoded.shape == (2,)


def test_encode_labels_empty_list():
    encoded = encode_labels([])
    assert encoded.dtype == torch.long
    assert encoded.shape == (0,)


@pytest.mark.parametrize("bad", ["XXXL", "s", "", " S"])
def test_encode_labels_unknown_label_raises(bad):
    with pytest.raises(ValueError, match="Unknown label"):
        encode_labels(["S", bad])


# class_weights


def test_class_weights_shape_and_dtype():
    weights = class_weights(dict.fromkeys(BUCKET_LABELS, 1))
    assert weights.dtype == torch.float32
    assert weights.shape == (len(BUCKET_LABELS),)


def test_class_weights_balanced_counts_are_all_one():
    weights = class_weights(dict.fromkeys(BUCKET_LABELS, 5))
    assert torch.allclose(weights, torch.ones(len(BUCKET_LABELS)))


def test_class_weights_rare_labels_weigh_more():
    # total = 4, num_classes = 6 → XS: 4 / (6 * 1), S: 4 / (6 * 3)
    weights = class_weights({"XS": 1, "S": 3})
    expected = torch.tensor([4 / 6, 4 / 18, 0.0, 0.0, 0.0, 0.0])
    assert torch.allclose(weights, expected)
    assert weights[0] > weights[1]


def test_class_weights_zero_and_missing_counts_get_zero():
    weights = class_weights({"XS": 2, "M": 0})
    xs, s, m = (BUCKET_LABELS.index(label) for label in ("XS", "S", "M"))
    assert weights[xs] > 0
    assert weights[s] == 0.0  # missing key
    assert weights[m] == 0.0  # explicit zero


def test_class_weights_all_zero_counts():
    weights = class_weights(dict.fromkeys(BUCKET_LABELS, 0))
    assert torch.equal(weights, torch.zeros(len(BUCKET_LABELS)))


def test_class_weights_empty_counts():
    assert torch.equal(class_weights({}), torch.zeros(len(BUCKET_LABELS)))


def test_class_weights_accepts_bucket_counts_output():
    counts = bucket_counts([0, 1, 3, 8, 21, None])
    weights = class_weights(counts)
    # total 5 → present buckets: XS(2), S(1), L(1), XXL(1); M and XL absent
    expected = torch.tensor([5 / 12, 5 / 6, 0.0, 5 / 6, 0.0, 5 / 6])
    assert torch.allclose(weights, expected)
