# Personal Budget Manager — Release 2 (pandas)

Command-line budget manager. Release 1 adds, lists, imports and backs up transactions.
Release 2 adds a pandas analysis of a transaction CSV file: data-quality checks,
summaries per currency, filters and CSV exports.

## Setup
Requires [uv](https://docs.astral.sh/uv/). From the project folder:

```
uv sync
```

## Data
Schema (six columns): `id, date, kind, category, amount, currency`. All sample transactions are fictional.

| File | Content |
|---|---|
| `data/transactions_valid.csv` | 22 valid transactions, October–December 2026, EUR and USD (USD has income only) |
| `data/transactions_invalid.csv` | 15 rows: 2 valid, 13 invalid (duplicate id, impossible date, wrong date format, text / negative / zero / `inf` amount, unknown category, unknown kind, bad and empty currency, empty id) |
| `data/transactions_empty.csv` | header row only (empty dataset) |

**CSV or JSON:** Release 1 saves transactions in `data/transactions.json`. Release 2 analyses
CSV files directly, using the same six columns as the Release 1 `import` command.
The JSON file is not read by the analysis commands.

## Commands (Release 2)
```
uv run budget-manager analyze data/transactions_valid.csv
uv run budget-manager analyze data/transactions_valid.csv --month 2026-10
uv run budget-manager filter data/transactions_valid.csv --month 2026-11 --category food
uv run budget-manager export data/transactions_valid.csv
uv run budget-manager export data/transactions_valid.csv --month 2026-10 --out results/october
uv run budget-manager analyze data/transactions_invalid.csv
```
`--month` (YYYY-MM) and `--category` are optional and can be used alone or together.

Release 1 commands still work: `add`, `list`, `summary`, `import`, `backup`
(`uv run budget-manager --help`). Changes in Release 2:
- `summary` now prints one line per currency instead of adding EUR and USD together
  (fix from the Release 1 feedback).
- `add` has `--currency` (default `EUR`), because currency is now a required field.

## Examples
```
$ uv run budget-manager analyze data/transactions_valid.csv
== Overview (per currency) ==
  currency  transactions  income  expenses  balance
0      EUR            19  4500.0    2638.5   1861.5
1      USD             3   650.0       0.0    650.0

== Monthly summary ==
  currency    month  income  expenses  balance
0      EUR  2026-10  1500.0     961.5    538.5
1      EUR  2026-11  1500.0     947.0    553.0
2      EUR  2026-12  1500.0     730.0    770.0
3      USD  2026-10   300.0       0.0    300.0
4      USD  2026-11   250.0       0.0    250.0
5      USD  2026-12   100.0       0.0    100.0

== Expense ranking and share ==
(denominator = total expenses of the same currency)
  currency       category  total_spent  denominator share_pct
0      EUR           rent       2100.0       2638.5     79.59
1      EUR           food        268.5       2638.5     10.18
2      EUR          study        200.0       2638.5      7.58
3      EUR      transport         55.0       2638.5      2.08
4      EUR          other         15.0       2638.5      0.57
5      USD  (no expenses)          0.0          0.0       N/A
```

```
$ uv run budget-manager filter data/transactions_valid.csv --month 2026-11 --category food
    line    id       date     kind category  amount currency
11    13  T212 2026-11-04  expense     food    52.0      EUR
13    15  T214 2026-11-13  expense     food    38.5      EUR
16    18  T217 2026-11-24  expense     food    41.5      EUR
3 transaction(s)
```

```
$ uv run budget-manager export data/transactions_valid.csv
Saved results/monthly_summary.csv
Saved results/category_ranking.csv
Saved results/invalid_rows.csv
```
The exported examples are in `results/`. Reports are never written over the input file.

```
$ uv run budget-manager analyze data/transactions_invalid.csv
13 invalid row(s) skipped (the file was not changed):
  line 3 (id 'T302'): duplicate id 'T302': all rows with this id are rejected
  line 4 (id 'T302'): duplicate id 'T302': all rows with this id are rejected
  line 5 (id 'T303'): date does not exist in the calendar, got '2026-02-30'
  ...
  line 15 (id ''): missing required field 'id'
```

```
$ uv run budget-manager import data/transactions_valid.csv
Imported 22 rows
$ uv run budget-manager summary
EUR: 19 transactions, income 4500.00, expenses 2638.50, balance 1861.50
USD: 3 transactions, income 650.00, expenses 0.00, balance 650.00
```

```
$ uv run budget-manager analyze data/nope.csv
error: file not found: 'data/nope.csv'. Check the file name and folder.

$ uv run budget-manager analyze data/transactions_empty.csv
error: 'data/transactions_empty.csv' has no transactions (only the header row)
```

## Validation rules
| Column | Rule |
|---|---|
| all six | must exist in the file (else the whole file is rejected) and must not be empty |
| `id` | not empty and unique; **if an id appears more than once, every row with that id is invalid** |
| `date` | `YYYY-MM-DD` and a real calendar date (`2026-02-30` is rejected) |
| `kind` | `income` or `expense` |
| `category` | one of `food, transport, rent, study, salary, other` |
| `amount` | a finite number greater than 0 (`abc`, `-5`, `0`, `inf` are rejected) |
| `currency` | a 3-letter code; an empty currency is rejected, not changed to EUR |

Invalid rows are listed with their line number and reason (on stderr) and left out of the
analysis. The original file is never changed.

Exit codes: `0` = success, `1` = invalid file, missing file, empty dataset or no matching rows
(message on stderr), `2` = wrong command usage (argparse).

## Tests
```
uv run python tests/test_budget.py
uv run python tests/test_analysis.py
```
Expected: `All tests passed` and `All analysis tests passed`.
`tests/test_analysis.py` has 8 tests: overview and monthly summary (normal), filter,
ranking and percentage, zero expenses gives N/A (boundary), invalid rows and duplicate ids,
missing column / missing file / empty dataset (invalid data), and export with read-back.

## Interpretation
- **Rent dominates spending.** Rent is 2100.00 of 2638.50 EUR expenses, a share of
  79.59 %. The next category, food, is only 10.18 %.
- **EUR balance is positive every month:** 538.50 EUR (October), 553.00 EUR (November)
  and 770.00 EUR (December), 1861.50 EUR in total.
- **Limitation:** the data are fictional and cover only three months, and December only
  contains transactions up to 5 December, so the December balance is not comparable with
  full months. USD and EUR cannot be compared without an exchange rate.

## Known limitations
- No currency conversion: every total and percentage is calculated per currency.
- The analysis reads CSV files; the Release 1 JSON file is not analysed.
- Categories are a fixed list.
- `--month` must be exactly `YYYY-MM`; another format matches no rows.
- `share_pct` is rounded to 2 decimals, so the shares can add up to 99.99 or 100.01.
- Running `export` again replaces the previous report files in the output folder
  (never the input file).

## Version assessed
Commit: `TO BE FILLED IN AT THE END`