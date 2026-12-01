from pathlib import Path

import pytest

from effort_estimator.data import RAW_COLUMNS, load_raw_data

HEADER = "issuekey,title,description,storypoint,split_mark\n"


def write_csv(folder: Path, name: str, rows: list[str]) -> None:
    (folder / name).write_text(HEADER + "".join(row + "\n" for row in rows))


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    """Two tiny projects. beta.csv is written first, to show files are read in name order."""
    write_csv(tmp_path, "beta.csv", ["BETA-1,Fix login,Button does nothing,3,test"])
    write_csv(
        tmp_path,
        "alpha.csv",
        [
            "ALPHA-1,Add search,Search by title,5,train",
            "ALPHA-2,Update docs,Typo in README,1,valid",
        ],
    )
    return tmp_path


def test_rows_from_both_files_end_up_in_one_dataframe(raw_dir):
    df = load_raw_data(raw_dir)
    assert len(df) == 3
    assert df["issuekey"].tolist() == ["ALPHA-1", "ALPHA-2", "BETA-1"]  # sorted by file name
    assert df.index.tolist() == [0, 1, 2]  # one continuous index, not 0, 1, 0


def test_project_column_comes_from_file_name(raw_dir):
    df = load_raw_data(raw_dir)
    assert df["project"].tolist() == ["alpha", "alpha", "beta"]


def test_extra_columns_are_dropped(raw_dir):
    df = load_raw_data(raw_dir)
    assert "split_mark" not in df.columns
    assert list(df.columns) == [*RAW_COLUMNS, "project"]


def test_values_are_read_correctly(raw_dir):
    row = load_raw_data(raw_dir).iloc[2]
    assert row["title"] == "Fix login"
    assert row["description"] == "Button does nothing"
    assert row["storypoint"] == 3


def test_non_csv_files_are_ignored(raw_dir):
    (raw_dir / "notes.txt").write_text("not data")
    assert len(load_raw_data(raw_dir)) == 3


def test_empty_folder_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError, match="No CSV files"):
        load_raw_data(tmp_path)
