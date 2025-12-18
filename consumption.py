"""Command-line utility for managing personal consumption records.

This tool stores purchase records in a JSON file, supports filtering by
multiple dimensions, and generates analysis reports such as category and
monthly summaries.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, asdict
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

DATA_PATH = Path("data/consumption_records.json")
DATE_FMT = "%Y-%m-%d"


@dataclass
class Record:
    """A single consumption record."""

    date: date
    item: str
    category: str
    amount: float
    payment_method: Optional[str] = None
    note: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Record":
        return cls(
            date=_parse_date(data["date"]),
            item=data["item"],
            category=data["category"],
            amount=float(data["amount"]),
            payment_method=data.get("payment_method"),
            note=data.get("note"),
        )

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["date"] = self.date.strftime(DATE_FMT)
        return payload


class RecordStore:
    """Persistence layer for loading and saving records."""

    def __init__(self, path: Path = DATA_PATH):
        self.path = path

    def load(self) -> List[Record]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [Record.from_dict(entry) for entry in data]

    def save(self, records: Sequence[Record]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [record.to_dict() for record in records]
        self.path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def add(self, record: Record) -> None:
        records = self.load()
        records.append(record)
        records.sort(key=lambda r: r.date)
        self.save(records)


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, DATE_FMT).date()
    except ValueError as exc:  # pragma: no cover - defensive path
        raise argparse.ArgumentTypeError(f"Invalid date '{value}'. Expected YYYY-MM-DD.") from exc


def _filter_records(records: Iterable[Record], args: argparse.Namespace) -> List[Record]:
    result: List[Record] = []
    for record in records:
        if args.category and record.category.lower() != args.category.lower():
            continue
        if args.item and record.item.lower() != args.item.lower():
            continue
        if args.payment_method and (record.payment_method or "").lower() != args.payment_method.lower():
            continue
        if args.start and record.date < args.start:
            continue
        if args.end and record.date > args.end:
            continue
        if args.min_amount is not None and record.amount < args.min_amount:
            continue
        if args.max_amount is not None and record.amount > args.max_amount:
            continue
        result.append(record)
    return result


def _format_table(records: Sequence[Record]) -> str:
    if not records:
        return "(no records)"

    headers = ["Date", "Item", "Category", "Amount", "Payment", "Note"]
    rows = [
        [
            record.date.strftime(DATE_FMT),
            record.item,
            record.category,
            f"{record.amount:,.2f}",
            record.payment_method or "—",
            record.note or "",
        ]
        for record in records
    ]

    widths = [max(len(str(cell)) for cell in column) for column in zip(headers, *rows)]

    def render_row(row: Sequence[str]) -> str:
        return " | ".join(cell.ljust(width) for cell, width in zip(row, widths))

    lines = [render_row(headers), render_row(["-" * width for width in widths])]
    lines.extend(render_row(row) for row in rows)
    return "\n".join(lines)


def _format_report(records: Sequence[Record]) -> str:
    if not records:
        return "No data to report. Add records first."

    total = sum(r.amount for r in records)
    by_category: dict[str, float] = {}
    by_month: dict[str, float] = {}

    for record in records:
        by_category[record.category] = by_category.get(record.category, 0) + record.amount
        month_key = record.date.strftime("%Y-%m")
        by_month[month_key] = by_month.get(month_key, 0) + record.amount

    lines = [
        "Consumption analysis report",
        "==========================",
        f"Total records: {len(records)}",
        f"Total spent:   {total:,.2f}",
        "",
        "Spend by category:",
    ]
    for category, amount in sorted(by_category.items(), key=lambda item: item[1], reverse=True):
        lines.append(f"  - {category}: {amount:,.2f}")

    lines.append("\nSpend by month:")
    for month, amount in sorted(by_month.items()):
        lines.append(f"  - {month}: {amount:,.2f}")

    highest = max(records, key=lambda r: r.amount)
    lines.extend(
        [
            "",
            "Largest purchase:",
            f"  {highest.date.strftime(DATE_FMT)} | {highest.item} | {highest.category} | {highest.amount:,.2f}",
        ]
    )

    return "\n".join(lines)


def add_command(args: argparse.Namespace) -> None:
    store = RecordStore(path=args.path)
    record = Record(
        date=args.date or date.today(),
        item=args.item,
        category=args.category,
        amount=args.amount,
        payment_method=args.payment_method,
        note=args.note,
    )
    store.add(record)
    print("Record added:")
    print(_format_table([record]))


def list_command(args: argparse.Namespace) -> None:
    store = RecordStore(path=args.path)
    records = store.load()
    print(_format_table(records))


def filter_command(args: argparse.Namespace) -> None:
    store = RecordStore(path=args.path)
    records = _filter_records(store.load(), args)
    print(_format_table(records))


def report_command(args: argparse.Namespace) -> None:
    store = RecordStore(path=args.path)
    records = _filter_records(store.load(), args)
    print(_format_report(records))


def init_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Personal consumption record manager")
    parser.add_argument(
        "--path",
        type=Path,
        default=DATA_PATH,
        help="Path to the JSON data file (default: data/consumption_records.json)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new consumption record")
    add_parser.add_argument("item", help="Item or service name")
    add_parser.add_argument("category", help="Category label, e.g. groceries")
    add_parser.add_argument("amount", type=float, help="Amount spent")
    add_parser.add_argument("--date", type=_parse_date, help="Date of the purchase (YYYY-MM-DD)")
    add_parser.add_argument("--payment-method", help="Payment method such as cash, card, or wallet")
    add_parser.add_argument("--note", help="Optional note")
    add_parser.set_defaults(func=add_command)

    list_parser = subparsers.add_parser("list", help="List all records")
    list_parser.set_defaults(func=list_command)

    filter_parser = subparsers.add_parser("filter", help="Filter records by criteria")
    filter_parser.add_argument("--category", help="Filter by category")
    filter_parser.add_argument("--item", help="Filter by exact item")
    filter_parser.add_argument("--payment-method", help="Filter by payment method")
    filter_parser.add_argument("--start", type=_parse_date, help="Start date (inclusive)")
    filter_parser.add_argument("--end", type=_parse_date, help="End date (inclusive)")
    filter_parser.add_argument("--min-amount", type=float, help="Minimum amount")
    filter_parser.add_argument("--max-amount", type=float, help="Maximum amount")
    filter_parser.set_defaults(func=filter_command)

    report_parser = subparsers.add_parser("report", help="Generate analysis report")
    report_parser.add_argument("--category", help="Limit report to a category")
    report_parser.add_argument("--item", help="Limit report to an item")
    report_parser.add_argument("--payment-method", help="Limit report to a payment method")
    report_parser.add_argument("--start", type=_parse_date, help="Start date (inclusive)")
    report_parser.add_argument("--end", type=_parse_date, help="End date (inclusive)")
    report_parser.add_argument("--min-amount", type=float, help="Minimum amount")
    report_parser.add_argument("--max-amount", type=float, help="Maximum amount")
    report_parser.set_defaults(func=report_command)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = init_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
