"""Raw CSVs → model-ready splits.

load_raw_data → prepare → split (within and cross) → {out}/{within,cross}/{train,val,test}.parquet,
plus {out}/manifest.json recording the settings and row counts that produced them.

    uv run python scripts/prepare_data.py
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from effort_estimator.buckets import BUCKET_LABELS
from effort_estimator.clean import MAX_POINTS, prepare
from effort_estimator.data import load_raw_data
from effort_estimator.split import SPLITS, split_by_project, split_within_project

VAL_FRAC = 0.2
TEST_FRAC = 0.2

# Held-out projects for the cross split, about 9% of issues each. Each side mixes scales:
# usergrid and duracloud have low medians, moodle has the highest, so the shift is visible.
VAL_PROJECTS = ["mesos", "usergrid"]
TEST_PROJECTS = ["moodle", "duracloud", "jirasoftware"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw", type=Path, default=Path("data/raw"), help="folder of *.csv")
    parser.add_argument("--out", type=Path, default=Path("data/processed"), help="output folder")
    parser.add_argument("--val-projects", nargs="+", default=VAL_PROJECTS)
    parser.add_argument("--test-projects", nargs="+", default=TEST_PROJECTS)
    return parser.parse_args()


def bucket_shares(df: pd.DataFrame) -> pd.Series:
    return df["bucket"].value_counts(normalize=True).reindex(BUCKET_LABELS, fill_value=0.0)


def summary_table(splits: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per split: row count, then the share of each bucket in %."""
    shares = pd.DataFrame({name: bucket_shares(part) * 100 for name, part in splits.items()}).T
    shares.insert(0, "rows", [len(part) for part in splits.values()])
    return shares.round(1)


def main() -> None:
    args = parse_args()

    raw = load_raw_data(args.raw)
    df = prepare(raw)
    strategies = {
        "within": split_within_project(df, val_frac=VAL_FRAC, test_frac=TEST_FRAC),
        "cross": split_by_project(df, args.val_projects, args.test_projects),
    }

    for strategy, splits in strategies.items():
        folder = args.out / strategy
        folder.mkdir(parents=True, exist_ok=True)
        for name in SPLITS:
            splits[name].to_parquet(folder / f"{name}.parquet", index=False)

    manifest = {
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "raw_dir": str(args.raw),
        "raw_rows": len(raw),
        "prepared_rows": len(df),
        "settings": {
            "max_points": MAX_POINTS,
            "within": {"val_frac": VAL_FRAC, "test_frac": TEST_FRAC},
            "cross": {
                "val_projects": args.val_projects,
                "test_projects": args.test_projects,
                "train_projects": sorted(strategies["cross"]["train"]["project"].unique()),
            },
        },
        "rows": {
            strategy: {name: len(splits[name]) for name in SPLITS}
            for strategy, splits in strategies.items()
        },
    }
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"{len(raw)} raw rows → {len(df)} after prepare → {args.out}/")
    for strategy, splits in strategies.items():
        print(f"\n{strategy}: rows and bucket shares (%)")
        print(summary_table(splits).to_string())


if __name__ == "__main__":
    main()
