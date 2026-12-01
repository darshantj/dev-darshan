import pandas as pd
import pytest

from effort_estimator.split import issue_number, split_by_project, split_within_project


def make_df(sizes: dict[str, int]) -> pd.DataFrame:
    """Issues numbered 1..n per project, shuffled so the input order is not time order."""
    rows = [
        {"issuekey": f"{project}-{i}", "project": project, "text": f"{project} task {i}"}
        for project, n in sizes.items()
        for i in range(1, n + 1)
    ]
    return pd.DataFrame(rows).sample(frac=1, random_state=0).reset_index(drop=True)


SIZES = {"MESOS": 23, "XD": 10, "APSTUD": 7}


def test_issue_number_sorts_numerically():
    keys = pd.Series(["A-10", "A-9", "MESOS-1234"])
    nums = issue_number(keys)
    assert nums.tolist() == [10, 9, 1234]
    assert keys[nums.sort_values().index].tolist() == ["A-9", "A-10", "MESOS-1234"]


@pytest.mark.parametrize("bad", ["MESOS", "MESOS-", "MESOS-12a"])
def test_issue_number_rejects_keys_without_number(bad):
    with pytest.raises(ValueError):
        issue_number(pd.Series(["A-1", bad]))


def test_within_keeps_time_order():
    splits = split_within_project(make_df(SIZES))
    for project in SIZES:
        nums = {
            name: issue_number(part.loc[part["project"] == project, "issuekey"])
            for name, part in splits.items()
        }
        assert nums["train"].max() < nums["val"].min() < nums["test"].min()
        assert nums["val"].max() < nums["test"].min()


def test_within_loses_and_doubles_nothing():
    df = make_df(SIZES)
    splits = split_within_project(df)
    assert sum(len(part) for part in splits.values()) == len(df)
    keys = [set(part["issuekey"]) for part in splits.values()]
    assert not (keys[0] & keys[1]) and not (keys[0] & keys[2]) and not (keys[1] & keys[2])


def test_within_puts_every_project_in_every_split():
    splits = split_within_project(make_df(SIZES))
    for part in splits.values():
        assert set(part["project"]) == set(SIZES)
    counts = {name: (part["project"] == "XD").sum() for name, part in splits.items()}
    assert counts == {"train": 6, "val": 2, "test": 2}


def test_within_keeps_columns():
    df = make_df(SIZES)
    for part in split_within_project(df).values():
        assert list(part.columns) == list(df.columns)


def test_cross_projects_do_not_overlap():
    splits = split_by_project(make_df(SIZES), val_projects=["XD"], test_projects=["APSTUD"])
    projects = {name: set(part["project"]) for name, part in splits.items()}
    assert projects == {"train": {"MESOS"}, "val": {"XD"}, "test": {"APSTUD"}}


@pytest.mark.parametrize(
    ("val", "test"),
    [
        pytest.param(["XD"], ["XD"], id="in-both-lists"),
        pytest.param(["XD", "XD"], ["APSTUD"], id="twice-in-one-list"),
        pytest.param(["XDD"], ["APSTUD"], id="misspelled"),
    ],
)
def test_cross_rejects_bad_project_lists(val, test):
    with pytest.raises(ValueError):
        split_by_project(make_df(SIZES), val_projects=val, test_projects=test)


@pytest.mark.parametrize(
    "split",
    [
        pytest.param(lambda df: split_within_project(df), id="within"),
        pytest.param(lambda df: split_by_project(df, ["XD"], ["APSTUD"]), id="cross"),
    ],
)
def test_splits_are_deterministic(split):
    df = make_df(SIZES)
    first, second = split(df), split(df)
    for name in ("train", "val", "test"):
        pd.testing.assert_frame_equal(first[name], second[name])
