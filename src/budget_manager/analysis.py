"""pandas analysis: load a CSV file, check its quality and build reports."""
from pathlib import Path

import pandas as pd

from budget_manager.validation import validate_row

COLUMNS = ["id", "date", "kind", "category", "amount", "currency"]


class InvalidSchemaError(ValueError):
    """The CSV file does not have the six required columns."""


def load_transactions(path: str) -> pd.DataFrame:
    """Read a CSV file into a DataFrame. Every value is kept as text.

    Raises:
        FileNotFoundError: If the file does not exist.
        InvalidSchemaError: If one or more of the six columns is missing.
        ValueError: If the file has no transactions.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"file not found: '{path}'. Check the file name and folder.")
    try:
        data = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    except pd.errors.EmptyDataError as error:
        raise ValueError(f"'{path}' is empty: no header and no transactions") from error

    missing = [column for column in COLUMNS if column not in data.columns]
    if len(missing) > 0:
        raise InvalidSchemaError(
            f"missing column(s): {', '.join(missing)}. Expected: {', '.join(COLUMNS)}")

    if len(data) == 0:
        raise ValueError(f"'{path}' has no transactions (only the header row)")
    return data


def split_valid_invalid(data: pd.DataFrame) -> tuple:
    """Check every row and return (valid, invalid) as two DataFrames.

    valid has the six columns plus "line" (the line number in the CSV file).
    invalid has "line", "id" and "reason". The input DataFrame is not changed.
    Policy for duplicate ids: every row that shares an id is invalid,
    because the program cannot know which one is correct.
    """
    checked = data.copy()
    checked["duplicate_id"] = checked["id"].duplicated(keep=False) & (checked["id"] != "")

    valid = []
    invalid = []
    for line_no, row in enumerate(checked.to_dict("records"), start=2):
        if row["duplicate_id"]:
            invalid.append({"line": line_no, "id": row["id"],
                            "reason": f"duplicate id '{row['id']}': all rows with this id are rejected"})
            continue
        try:
            record = validate_row(row).to_dict()
        except ValueError as error:
            invalid.append({"line": line_no, "id": row["id"], "reason": str(error)})
            continue
        record["line"] = line_no
        valid.append(record)

    valid = pd.DataFrame(valid, columns=["line"] + COLUMNS)
    valid["date"] = pd.to_datetime(valid["date"], format="%Y-%m-%d")
    invalid = pd.DataFrame(invalid, columns=["line", "id", "reason"])
    return valid, invalid