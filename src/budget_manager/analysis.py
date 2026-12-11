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


def add_report_columns(valid: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with derived columns: income, expenses and month (YYYY-MM)."""
    data = valid.copy()
    data["income"] = data["amount"] * (data["kind"] == "income").astype(int)
    data["expenses"] = data["amount"] * (data["kind"] == "expense").astype(int)
    data["month"] = data["date"].dt.to_period("M").astype(str)
    return data


def overview(valid: pd.DataFrame) -> pd.DataFrame:
    """One row per currency: number of transactions, income, expenses and balance."""
    data = add_report_columns(valid)
    summary = data.groupby("currency", as_index=False).agg(
        transactions=("id", "size"), income=("income", "sum"), expenses=("expenses", "sum"))
    summary["balance"] = summary["income"] - summary["expenses"]
    return summary


def monthly_summary(valid: pd.DataFrame) -> pd.DataFrame:
    """One row per currency and year-month: income, expenses and balance."""
    data = add_report_columns(valid)
    summary = data.groupby(["currency", "month"], as_index=False).agg(
        income=("income", "sum"), expenses=("expenses", "sum"))
    summary["balance"] = summary["income"] - summary["expenses"]
    return summary.sort_values(["currency", "month"]).reset_index(drop=True)


def category_ranking(valid: pd.DataFrame) -> pd.DataFrame:
    """Total spending per currency and category, highest first within each currency."""
    expenses = valid.loc[valid["kind"] == "expense"]
    ranking = (expenses.groupby(["currency", "category"], as_index=False)
               .agg(total_spent=("amount", "sum"))
               .sort_values(["currency", "total_spent", "category"], ascending=[True, False, True])
               .reset_index(drop=True))
    return ranking


def category_percentage(valid: pd.DataFrame) -> pd.DataFrame:
    """Each category's share of the total expenses of ITS OWN currency.

    Denominator: total expenses in that currency (of the transactions given).
    A currency with zero expenses gets one row with share_pct "N/A".
    """
    ranking = category_ranking(valid)
    ranking["denominator"] = ranking.groupby("currency")["total_spent"].transform("sum")
    ranking["share_pct"] = (100 * ranking["total_spent"] / ranking["denominator"]).round(2)

    no_expenses = []
    for currency in sorted(valid["currency"].unique()):
        if currency not in ranking["currency"].tolist():
            no_expenses.append({"currency": currency, "category": "(no expenses)",
                                "total_spent": 0.0, "denominator": 0.0, "share_pct": "N/A"})
    if len(no_expenses) > 0:
        ranking = pd.concat([ranking, pd.DataFrame(no_expenses)], ignore_index=True)
    return ranking


def filter_transactions(valid: pd.DataFrame, month: str = None, category: str = None) -> pd.DataFrame:
    """Keep only the rows of one year-month (YYYY-MM) and/or one category."""
    result = valid.copy()
    if month is not None:
        result = result.loc[result["date"].dt.to_period("M").astype(str) == month]
    if category is not None:
        result = result.loc[result["category"] == category]
    return result