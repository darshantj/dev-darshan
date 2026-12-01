"""Baselines a real model has to beat. Same fit / predict interface as scikit-learn."""

import pandas as pd

from effort_estimator.buckets import BUCKET_LABELS


def _majority(buckets: pd.Series) -> str:
    """Most common bucket. Ties go to the one that comes first in BUCKET_LABELS, so the
    answer doesn't depend on row order (value_counts breaks ties by order of appearance)."""
    if buckets.empty:
        raise ValueError("cannot take the majority of no buckets")
    counts = buckets.value_counts()
    unknown = sorted(set(counts.index) - set(BUCKET_LABELS))
    if unknown:
        raise ValueError(f"unknown buckets {unknown}, expected one of {BUCKET_LABELS}")
    return max(BUCKET_LABELS, key=lambda label: (counts.get(label, 0), -BUCKET_LABELS.index(label)))


class MajorityBaseline:
    """Always predicts the most common bucket in train."""

    def __init__(self) -> None:
        self.majority: str | None = None

    def fit(self, train: pd.DataFrame) -> "MajorityBaseline":
        self.majority = _majority(train["bucket"])
        return self

    def predict(self, df: pd.DataFrame) -> list[str]:
        if self.majority is None:
            raise RuntimeError("call fit() before predict()")
        return [self.majority] * len(df)


class ProjectMajorityBaseline:
    """Predicts each project's most common bucket; an unseen project gets the global one."""

    def __init__(self) -> None:
        self.global_majority: str | None = None
        self.by_project: dict[str, str] = {}

    def fit(self, train: pd.DataFrame) -> "ProjectMajorityBaseline":
        self.global_majority = _majority(train["bucket"])
        self.by_project = {
            project: _majority(group) for project, group in train.groupby("project")["bucket"]
        }
        return self

    def predict(self, df: pd.DataFrame) -> list[str]:
        if self.global_majority is None:
            raise RuntimeError("call fit() before predict()")
        return [self.by_project.get(project, self.global_majority) for project in df["project"]]
