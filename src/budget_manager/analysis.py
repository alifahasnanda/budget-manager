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