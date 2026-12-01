from pathlib import Path

import pandas as pd

RAW_COLUMNS = ["issuekey", "title", "description", "storypoint"]


def load_raw_data(path: Path) -> pd.DataFrame:
    """Read every *.csv in path into one DataFrame.

    - Keep RAW_COLUMNS, plus a `project` column taken from the file name
      ("mesos.csv" → "mesos").
    - Raise FileNotFoundError if the folder has no CSV files.
    - Sort the files by name, so the row order is the same on every machine.
    """
    csv_files = sorted(path.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {path}")

    dataframes = []
    for csv_file in csv_files:
        project_name = csv_file.stem  # Get the file name without extension
        df = pd.read_csv(csv_file, usecols=RAW_COLUMNS)
        df["project"] = project_name
        dataframes.append(df)

    combined_df = pd.concat(dataframes, ignore_index=True)
    return combined_df
