import pandas as pd

SPLITS = ("train", "val", "test")

# Fractions like 1 - 0.2 - 0.2 come out as 0.6000000000000001 or 0.5999999999999999 depending
# on the values, so int(n * frac) could land one short. This nudge keeps the cut on the
# number you'd expect from the decimal fractions.
_EPS = 1e-9


def issue_number(issuekey: pd.Series) -> pd.Series:
    """ "MESOS-1234" → 1234 (int). Raise ValueError if any key has no trailing number."""
    numbers = issuekey.str.extract(r"-(\d+)$")[0]
    bad = numbers.isna()
    if bad.any():
        examples = issuekey[bad].head(3).tolist()
        raise ValueError(f"{int(bad.sum())} issue key(s) have no trailing number, e.g. {examples}")
    return numbers.astype(int)


def split_within_project(df, val_frac=0.2, test_frac=0.2) -> dict[str, pd.DataFrame]:
    """Per project, sorted by issue_number: oldest → train, then val, newest → test.
    Returns {"train": ..., "val": ..., "test": ...}."""
    if val_frac < 0 or test_frac < 0 or val_frac + test_frac >= 1:
        raise ValueError(
            f"need val_frac, test_frac >= 0 and a sum below 1, got {val_frac}, {test_frac}"
        )

    df = df.assign(num=issue_number(df["issuekey"]))
    pieces: dict[str, list[pd.DataFrame]] = {name: [] for name in SPLITS}
    # groupby sorts project names, and the stable sort keeps ties in input order, so the
    # result is the same on every call.
    for _, group in df.groupby("project", sort=True):
        group = group.sort_values("num", kind="stable")
        n = len(group)
        train_end = int(n * (1 - val_frac - test_frac) + _EPS)
        val_end = int(n * (1 - test_frac) + _EPS)
        pieces["train"].append(group.iloc[:train_end])
        pieces["val"].append(group.iloc[train_end:val_end])
        pieces["test"].append(group.iloc[val_end:])

    empty = df.iloc[:0]
    return {
        name: pd.concat(parts or [empty]).drop(columns="num").reset_index(drop=True)
        for name, parts in pieces.items()
    }


def split_by_project(df, val_projects, test_projects) -> dict[str, pd.DataFrame]:
    """Whole projects per split. Raise ValueError if a project is listed twice
    or doesn't exist in df."""
    val_projects, test_projects = list(val_projects), list(test_projects)
    listed = val_projects + test_projects
    twice = sorted({p for p in listed if listed.count(p) > 1})
    if twice:
        raise ValueError(f"projects listed more than once: {twice}")
    known = set(df["project"])
    unknown = sorted(set(listed) - known)
    if unknown:
        raise ValueError(f"projects not in the data: {unknown}")

    in_val = df["project"].isin(val_projects)
    in_test = df["project"].isin(test_projects)
    masks = {"train": ~(in_val | in_test), "val": in_val, "test": in_test}
    return {name: df[mask].reset_index(drop=True) for name, mask in masks.items()}
