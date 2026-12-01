import pytest

from effort_estimator.buckets import BUCKET_LABELS
from effort_estimator.metrics import accuracy, confusion_matrix, macro_f1, within_one_accuracy

METRICS = [accuracy, macro_f1, within_one_accuracy]

# confusion_matrix


def test_confusion_matrix_known_answer():
    y_true = ["XS", "S", "S", "M"]
    y_pred = ["XS", "S", "M", "M"]
    # rows = true, columns = predicted, in BUCKET_LABELS order: XS, S, M, L, XL, XXL
    # XS→XS: 1, S→S: 1, S→M: 1, M→M: 1
    expected = [
        [1, 0, 0, 0, 0, 0],
        [0, 1, 1, 0, 0, 0],
        [0, 0, 1, 0, 0, 0],
        [0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0],
    ]
    matrix = confusion_matrix(y_true, y_pred)
    assert matrix == expected
    assert sum(map(sum, matrix)) == 4


def test_confusion_matrix_custom_labels():
    # labels = [a, b]: a→b once, b→b once
    assert confusion_matrix(["a", "b"], ["b", "b"], labels=["a", "b"]) == [[0, 1], [0, 1]]


# Perfect predictions


@pytest.mark.parametrize("metric", METRICS)
def test_perfect_predictions_score_one(metric):
    y = list(BUCKET_LABELS)  # one of each, so every class has precision = recall = 1
    assert metric(y, y) == 1.0


# "Always S": the majority-class baseline


def test_always_s_baseline():
    # 10 items, 3 of them truly S. The model says S every time.
    y_true = ["XS", "XS", "S", "S", "S", "M", "M", "L", "XL", "XXL"]
    y_pred = ["S"] * 10

    # accuracy = 3 correct / 10 = S's share
    assert accuracy(y_true, y_pred) == pytest.approx(0.3)

    # F1(S): precision = 3 / 10 (10 predicted S, 3 right), recall = 3 / 3 = 1
    #        F1 = 2 * 0.3 * 1 / (0.3 + 1) = 0.6 / 1.3 = 6 / 13
    # Every other class is never predicted: precision = recall = 0 → F1 = 0
    # macro-F1 = (6 / 13 + 0 * 5) / 6 = 1 / 13 ≈ 0.077
    assert macro_f1(y_true, y_pred) == pytest.approx((6 / 13) / 6)
    assert macro_f1(y_true, y_pred) == pytest.approx(1 / 13)


def test_macro_f1_mixed_example():
    # true:  XS XS S  S       pred:  XS S  S  XS
    # XS: TP = 1, predicted XS = 2 (column), truly XS = 2 (row) → P = 1/2, R = 1/2, F1 = 1/2
    # S:  TP = 1, predicted S  = 2,          truly S  = 2       → P = 1/2, R = 1/2, F1 = 1/2
    # M..XXL: never true, never predicted → F1 = 0
    # macro-F1 = (1/2 + 1/2 + 0 * 4) / 6 = 1/6
    assert macro_f1(["XS", "XS", "S", "S"], ["XS", "S", "S", "XS"]) == pytest.approx(1 / 6)


# within_one_accuracy


def test_within_one_neighbouring_bucket_counts():
    # XL is position 4, L is 3: |4 - 3| = 1 → counts
    assert within_one_accuracy(["XL"], ["L"]) == 1.0
    # XL → XXL is also one step
    assert within_one_accuracy(["XL"], ["XXL"]) == 1.0


def test_within_one_far_bucket_does_not_count():
    # XL is position 4, XS is 0: |4 - 0| = 4 → doesn't count
    assert within_one_accuracy(["XL"], ["XS"]) == 0.0


def test_within_one_mixed():
    # exact (0 steps), L for XL (1 step), M for XL (2 steps), XS for XL (4 steps) → 2 / 4
    y_true = ["S", "XL", "XL", "XL"]
    y_pred = ["S", "L", "M", "XS"]
    assert within_one_accuracy(y_true, y_pred) == pytest.approx(0.5)


# Bad input


@pytest.mark.parametrize("metric", METRICS + [confusion_matrix])
def test_different_lengths_raise(metric):
    with pytest.raises(ValueError):
        metric(["S", "M"], ["S"])


@pytest.mark.parametrize("metric", METRICS + [confusion_matrix])
def test_empty_inputs_raise(metric):
    with pytest.raises(ValueError):
        metric([], [])


@pytest.mark.parametrize("metric", [macro_f1, within_one_accuracy, confusion_matrix])
@pytest.mark.parametrize(("y_true", "y_pred"), [(["XXXL"], ["S"]), (["S"], ["XXXL"])])
def test_unknown_label_raises(metric, y_true, y_pred):
    with pytest.raises(ValueError, match="XXXL"):
        metric(y_true, y_pred)
