"""Command-line interface: read the command, call the other modules, print results."""
import argparse
import sys

from budget_manager import analysis, services, storage
from budget_manager.validation import validate_row

DATA_FILE = "data/transactions.json"


def build_parser() -> argparse.ArgumentParser:
    """Define the commands: add, list, summary, import, backup."""
    parser = argparse.ArgumentParser(prog="budget")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a transaction")
    add.add_argument("date", help="YYYY-MM-DD, e.g. 2026-09-04")
    add.add_argument("amount", help="a number greater than 0, e.g. 18.5")
    add.add_argument("--category", default="other", help="e.g. food, rent, salary")
    add.add_argument("--kind", default="expense", help="expense or income")
    add.add_argument("--currency", default="EUR", help="3-letter code, e.g. EUR")

    show = commands.add_parser("list", help="list transactions")
    show.add_argument("--month", help="only this month, YYYY-MM")

    commands.add_parser("summary", help="show totals and balance")

    imp = commands.add_parser("import", help="import a CSV file")
    imp.add_argument("csv_path")

    backup = commands.add_parser("backup", help="save a copy of all transactions")
    backup.add_argument("destination")

    analyze = commands.add_parser("analyze", help="pandas reports for a CSV file")
    analyze.add_argument("csv_path")
    analyze.add_argument("--month", help="only this year-month, YYYY-MM")
    analyze.add_argument("--category", help="only this category, e.g. food")

    show_filter = commands.add_parser("filter", help="show valid transactions of a month and/or category")
    show_filter.add_argument("csv_path")
    show_filter.add_argument("--month", help="only this year-month, YYYY-MM")
    show_filter.add_argument("--category", help="only this category, e.g. food")

    export = commands.add_parser("export", help="save the reports of a CSV file as CSV files")
    export.add_argument("csv_path")
    export.add_argument("--month", help="only this year-month, YYYY-MM")
    export.add_argument("--category", help="only this category, e.g. food")
    export.add_argument("--out", default="results", help="folder for the report files")
    return parser


def load_valid_rows(csv_path: str):
    """Load a CSV file, print the invalid rows to stderr and return the valid rows."""
    valid, invalid = analysis.split_valid_invalid(analysis.load_transactions(csv_path))
    if len(invalid) > 0:
        print(f"{len(invalid)} invalid row(s) skipped (the file was not changed):", file=sys.stderr)
        for line, tx_id, reason in zip(invalid["line"], invalid["id"], invalid["reason"]):
            print(f"  line {line} (id '{tx_id}'): {reason}", file=sys.stderr)
    return valid, invalid


def main() -> int:
    """Run one command. Return 0 on success, 1 on error."""
    args = build_parser().parse_args()
    try:
        transactions = storage.load(DATA_FILE)

        if args.command == "add":
            tx = validate_row({"id": services.next_id(transactions), "date": args.date,
                               "kind": args.kind, "category": args.category,
                               "amount": args.amount,
                               "currency": args.currency})
            services.add_transaction(transactions, tx)
            storage.save(DATA_FILE, transactions)
            print(f"Added {tx.id}: {tx.kind} {tx.amount:.2f} {tx.currency} ({tx.category})")

        elif args.command == "list":
            rows = transactions
            if args.month:
                rows = services.filter_by_month(transactions, args.month)
            if len(rows) == 0:
                print("No transactions yet.")
            for tx in rows:
                print(f"{tx.id} | {tx.date} | {tx.kind} | {tx.category} | {tx.amount:.2f} {tx.currency}")

        elif args.command == "summary":
            if len(transactions) == 0:
                print("No transactions yet.")
            currencies = []
            for tx in transactions:
                if tx.currency not in currencies:
                    currencies.append(tx.currency)
            for currency in sorted(currencies):
                same_currency = [tx for tx in transactions if tx.currency == currency]
                s = services.summarize(same_currency)
                print(f"{currency}: {s['count']} transactions, income {s['income']:.2f}, "
                      f"expenses {s['expenses']:.2f}, balance {s['balance']:.2f}")

        elif args.command == "import":
            new, errors = storage.load_csv(args.csv_path)
            for tx in new:
                services.add_transaction(transactions, tx)
            storage.save(DATA_FILE, transactions)
            print(f"Imported {len(new)} rows")
            for err in errors:
                print(err, file=sys.stderr)
            if len(errors) > 0:
                return 1

        elif args.command == "backup":
            storage.backup(transactions, args.destination)
            print(f"Backup saved to {args.destination}")

        elif args.command in ("analyze", "filter", "export"):
            valid, invalid = load_valid_rows(args.csv_path)
            view = analysis.filter_transactions(valid, args.month, args.category)
            if len(view) == 0:
                print("No valid transactions match this file and filter.")
                return 1

            if args.command == "filter":
                print(view)
                print(f"{len(view)} transaction(s)")

            elif args.command == "analyze":
                print("== Overview (per currency) ==")
                print(analysis.overview(view))
                print("\n== Monthly summary ==")
                print(analysis.monthly_summary(view))
                print("\n== Expense ranking and share ==")
                print("(denominator = total expenses of the same currency)")
                print(analysis.category_percentage(view))

            elif args.command == "export":
                reports = {"monthly_summary": analysis.monthly_summary(view),
                           "category_ranking": analysis.category_percentage(view),
                           "invalid_rows": invalid}
                for path in storage.export_reports(reports, args.out, args.csv_path):
                    print(f"Saved {path}")

    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except FileExistsError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())