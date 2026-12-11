"""Tests for the pandas analysis (Release 2). Run with: uv run python tests/test_analysis.py"""
from pathlib import Path

import pandas as pd

from budget_manager import analysis, storage

VALID_FILE = "data/transactions_valid.csv"
INVALID_FILE = "data/transactions_invalid.csv"
TMP = Path("tests/tmp")
TMP.mkdir(exist_ok=True)

valid, invalid = analysis.split_valid_invalid(analysis.load_transactions(VALID_FILE))

# Test 1 (normal summary): totals per currency match the values calculated by hand
summary = analysis.overview(valid)
eur = summary.loc[summary["currency"] == "EUR"]
assert eur["transactions"].tolist() == [19]
assert eur["income"].tolist() == [4500.0]
assert eur["expenses"].tolist() == [2638.5]
assert eur["balance"].tolist() == [1861.5]
assert summary["currency"].tolist() == ["EUR", "USD"]  # currencies are never added together
print("Test 1 passed: overview per currency")

# Test 2 (normal summary): monthly summary uses year-month and keeps currencies apart
monthly = analysis.monthly_summary(valid)
assert monthly["month"].tolist() == ["2026-10", "2026-11", "2026-12"] * 2
october_eur = monthly.loc[(monthly["currency"] == "EUR") & (monthly["month"] == "2026-10")]
assert october_eur["expenses"].tolist() == [961.5]
assert october_eur["balance"].tolist() == [538.5]
print("Test 2 passed: monthly summary")

# Test 3 (filter): month and category together
food_december = analysis.filter_transactions(valid, month="2026-12", category="food")
assert food_december["id"].tolist() == ["T221"]
assert len(analysis.filter_transactions(valid, month="2026-10")) == 9
assert analysis.filter_transactions(valid, category="food")["amount"].sum() == 268.5
print("Test 3 passed: filter by month and/or category")

# Test 4 (ranking + percentage): highest first, denominator = expenses of the same currency
ranking = analysis.category_percentage(valid)
eur_rows = ranking.loc[ranking["currency"] == "EUR"]
assert eur_rows["category"].tolist() == ["rent", "food", "study", "transport", "other"]
assert eur_rows["denominator"].tolist() == [2638.5] * 5
assert eur_rows["share_pct"].tolist()[0] == 79.59
print("Test 4 passed: ranking and percentage")

# Test 5 (boundary): a currency with zero expenses shows N/A, no division by zero
usd_rows = ranking.loc[ranking["currency"] == "USD"]
assert usd_rows["share_pct"].tolist() == ["N/A"]
assert usd_rows["denominator"].tolist() == [0.0]
print("Test 5 passed: zero expenses gives N/A")

# Test 6 (invalid data): every bad row is reported with a reason; the duplicate id rejects both rows
bad_valid, bad_invalid = analysis.split_valid_invalid(analysis.load_transactions(INVALID_FILE))
assert bad_valid["id"].tolist() == ["T301", "T313"]
assert len(bad_invalid) == 13
assert bad_invalid.loc[bad_invalid["id"] == "T302", "line"].tolist() == [3, 4]
reasons = dict(zip(bad_invalid["line"], bad_invalid["reason"]))
assert "does not exist in the calendar" in reasons[5]
assert "finite number" in reasons[10]
assert "missing required field 'currency'" in reasons[14]
print("Test 6 passed: invalid rows and duplicate ids")

# Test 7 (invalid data): missing column, missing file and empty dataset give clear errors
no_currency = TMP / "no_currency.csv"
no_currency.write_text("id,date,kind,category,amount\nT1,2026-10-01,income,salary,5\n", encoding="utf-8")
try:
    analysis.load_transactions(no_currency)
    assert False, "a missing column should raise InvalidSchemaError"
except analysis.InvalidSchemaError as e:
    assert "missing column(s): currency" in str(e)
try:
    analysis.load_transactions("data/does_not_exist.csv")
    assert False, "a missing file should raise FileNotFoundError"
except FileNotFoundError as e:
    assert "file not found" in str(e)
try:
    analysis.load_transactions("data/transactions_empty.csv")
    assert False, "an empty dataset should raise ValueError"
except ValueError as e:
    assert "has no transactions" in str(e)
print("Test 7 passed: missing column, missing file, empty dataset")

# Test 8 (export/read-back): the exported CSV reads back as the same table; the source is untouched
before = Path(VALID_FILE).read_text(encoding="utf-8")
paths = storage.export_reports({"monthly_summary": monthly, "category_ranking": ranking},
                               TMP, VALID_FILE)
reloaded = pd.read_csv(paths[0])
pd.testing.assert_frame_equal(monthly, reloaded)
assert pd.read_csv(paths[1]).columns.tolist() == ["currency", "category", "total_spent",
                                                  "denominator", "share_pct"]
assert Path(VALID_FILE).read_text(encoding="utf-8") == before
try:
    storage.export_reports({"transactions_valid": monthly}, "data", VALID_FILE)
    assert False, "export must refuse to overwrite the original file"
except ValueError as e:
    assert "refusing to overwrite" in str(e)
print("Test 8 passed: export and read-back")

print("All analysis tests passed")