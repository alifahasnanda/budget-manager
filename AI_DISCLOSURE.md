# AI Disclosure — Release 2

## 1. Tool and what it produced

I used **Claude (Anthropic)** as a step-by-step coding tutor. I wrote and typed the code in VS Code, using Claude to explain concepts, review my implementation, identify errors, and suggest corrections.

### Parts I implemented independently

I implemented the following parts myself, using concepts covered in the course slides and practical exercises:

- **`overview`, `monthly_summary`, and `category_ranking` in `analysis.py`:** I used Pandas operations similar to S15 E4, particularly `groupby()`, `agg()`, `sort_values()`, and `reset_index()`, to summarize and organize transaction data.

- **`filter_transactions` in `analysis.py`:** I applied boolean masking and `.loc`, following the approach covered in S14 E3, to filter transactions based on specific conditions.

- **`add --currency` in `cli.py`:** I followed the same approach as the `--kind` argument in Practice 1 to introduce an additional command-line option for specifying transaction currencies.

- **Sample CSV files:** I created my own sample transaction data for `transactions_valid.csv`, `transactions_invalid.csv`, and `transactions_empty.csv`. I also adjusted the expected values in the tests to match my sample data.

### Parts requiring AI assistance

I received AI assistance with more complex parts that were not directly covered in the course materials, particularly transaction loading and validation logic, separating valid and invalid records, handling finite numerical values, report exporting, and writing automated tests.

Some Python and pandas features I learned and used that were not directly covered in the course sessions include `math.isfinite`, `read_csv(dtype=str, keep_default_na=False)`, `pd.errors.EmptyDataError`, `duplicated(keep=False)`, `to_dict("records")`, `.unique()`, `.round(2)`, and `Path.resolve()`.

## 2. Why I used it and what I personally did

I used Claude to help me understand Python concepts and apply what I learned in class to my Practice 1 project.

I wrote and typed the implementation in VS Code and ran it in the terminal. When I encountered errors, I checked the error messages and used Claude to understand what went wrong and how to correct them.

I also made the following decisions myself:

- **Duplicate IDs:** Reject all rows containing the same transaction ID rather than keeping only the first occurrence.
- **Missing currency:** Reject transactions with an empty currency instead of automatically assigning EUR. EUR remains the default option for the CLI `add` command.
- **Currency separation:** Keep income, expenses, and balances separate for each currency.
- **Testing:** Include eight tests to cover normal cases, filtering, category ranking, boundary cases, invalid data, file errors, and export functionality.

Practice 2 also gave me the opportunity to address the feedback from Practice 1. I improved date validation to reject dates that do not exist in the calendar, added checks for non-finite amounts, and updated the summary calculations to keep different currencies separate. I also made an effort to implement more functionality independently using the concepts covered in class.

I also fixed the `SyntaxError` and `IndentationError` I encountered while updating the per-currency summary from Practice 1.

## 3. Two examples of AI output I checked

**Example 1: Empty currency (T312)**

- **Input:** Transaction T312 in `transactions_invalid.csv`, with an empty currency field.
- **Expected result:** The transaction should be rejected because currency is required.
- **Actual result before correction:** The transaction was accepted and could be interpreted incorrectly as EUR or NAN when reading the CSV.
- **Correction:** I updated the required fields to include `currency`, removed the automatic EUR default for CSV imports, and used `keep_default_na=False` when reading the CSV.
- **Actual result after correction:** The transaction was rejected with the message `missing required field 'currency'`.

**Example 2: Invalid calendar date (2026-02-30)**

- **Input:** A transaction containing the date `2026-02-30`.
- **Expected result:** The transaction should be rejected because February 30 does not exist.
- **Actual result before correction:** The previous validation only checked the date format and day range, so this date was accepted.
- **Correction:** I updated the date validation using `pd.to_datetime()` with the format `%Y-%m-%d` inside a `try/except` block.
- **Actual result after correction:** The transaction was rejected with the message `date does not exist in the calendar, got '2026-02-30'`.

In addition to these examples, I tested amount validation using non-finite values such as `NaN` and `Infinity`. I also checked that overview and monthly summary calculations kept EUR and USD totals separate.

## 4. Brief Explanation

### Monthly grouping

Monthly grouping uses the transaction date to organize records by year and month. It then calculates income and expenses for each month. I also keep the calculations separate for each currency so that EUR and USD are not combined in the same total.

### Category percentage

Category percentage shows how much each expense category represents out of all expenses. The total I divide by is the total expenses in the same currency, so EUR categories are compared only with EUR expenses and USD with USD. For example, if food expenses are €200 and total expenses are €1,000, food represents 20% of total expenses. If there are no expenses to calculate from, the percentage is shown as N/A.

### Invalid-row handling

When the application reads the transactions, it checks each row against the validation rules. Valid transactions are kept for analysis, while invalid transactions are separated and given a reason explaining why they were rejected. This allows the application to generate reports using valid data without silently ignoring incorrect records.