import pandas as pd
import pytest

from effort_estimator.baselines import MajorityBaseline, ProjectMajorityBaseline


def make_df(rows: list[tuple[str, str]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["project", "bucket"])


# Project A is mostly L, project B mostly XS. Overall: XS 4, L 3, S 1 → global majority XS.
TRAIN = make_df(
    [("A", "L"), ("A", "L"), ("A", "L"), ("A", "S")]
    + [("B", "XS"), ("B", "XS"), ("B", "XS"), ("B", "XS")]
)


def test_majority_predicts_the_most_common_bucket():
    preds = MajorityBaseline().fit(TRAIN).predict(make_df([("A", "M"), ("B", "M"), ("C", "M")]))
    assert preds == ["XS", "XS", "XS"]


def test_project_majority_predicts_per_project():
    preds = ProjectMajorityBaseline().fit(TRAIN).predict(make_df([("A", "M"), ("B", "M")]))
    assert preds == ["L", "XS"]


def test_project_majority_unseen_project_gets_global_majority():
    preds = ProjectMajorityBaseline().fit(TRAIN).predict(make_df([("C", "M")]))
    assert preds == ["XS"]


def test_fit_returns_self_so_calls_chain():
    model = MajorityBaseline()
    assert model.fit(TRAIN) is model
    model = ProjectMajorityBaseline()
    assert model.fit(TRAIN) is model


@pytest.mark.parametrize("rows", [[("A", "L"), ("A", "S")], [("A", "S"), ("A", "L")]])
def test_tie_goes_to_first_in_bucket_labels(rows):
    # S and L once each. S comes before L in BUCKET_LABELS, so S wins in either row order.
    train = make_df(rows)
    assert MajorityBaseline().fit(train).predict(train) == ["S", "S"]
    assert ProjectMajorityBaseline().fit(train).predict(train) == ["S", "S"]


def test_tie_in_one_project_with_a_different_global_majority():
    # A: XL 1, M 1 → tie, M comes first. Global: XXL 3 → XXL.
    train = make_df([("A", "XL"), ("A", "M")] + [("B", "XXL")] * 3)
    assert ProjectMajorityBaseline().fit(train).predict(make_df([("A", "S")])) == ["M"]


def test_predict_before_fit_raises():
    with pytest.raises(RuntimeError):
        MajorityBaseline().predict(TRAIN)
    with pytest.raises(RuntimeError):
        ProjectMajorityBaseline().predict(TRAIN)


@pytest.mark.parametrize("model", [MajorityBaseline, ProjectMajorityBaseline])
def test_bad_training_data_raises(model):
    with pytest.raises(ValueError):
        model().fit(make_df([]))
    with pytest.raises(ValueError):
        model().fit(make_df([("A", "XXXL")]))
