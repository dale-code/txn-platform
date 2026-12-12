"""Parse, dedupe, totals and report logic. No AWS or web code here."""
import csv
import io
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

FIELDS = ("transaction_id", "customer_id", "amount", "date")
AMOUNT = re.compile(r"-?\d{1,9}(\.\d{1,2})?")  # negative = refund


@dataclass(frozen=True)
class Transaction:
    transaction_id: str
    customer_id: str
    amount: Decimal
    date: date


def parse_csv(text: str) -> list[Transaction]:
    """Return all rows, or raise ValueError on the first bad one."""
    reader = csv.DictReader(io.StringIO(text, newline=""))
    missing = set(FIELDS) - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"missing columns: {', '.join(sorted(missing))}")

    rows = []
    for row in reader:
        line = reader.line_num
        values = {f: (row[f] or "").strip() for f in FIELDS}
        if not all(values.values()):
            raise ValueError(f"line {line}: empty value")
        if not AMOUNT.fullmatch(values["amount"]):
            raise ValueError(f"line {line}: invalid amount")
        try:
            day = date.fromisoformat(values["date"])
        except ValueError:
            raise ValueError(f"line {line}: invalid date") from None
        rows.append(Transaction(values["transaction_id"], values["customer_id"],
                                Decimal(values["amount"]), day))
    return rows


def dedupe(rows: Iterable[Transaction]) -> list[Transaction]:
    """Keep the first occurrence of each transaction_id."""
    seen: dict[str, Transaction] = {}
    for row in rows:
        seen.setdefault(row.transaction_id, row)
    return list(seen.values())


def totals(rows: Iterable[Transaction]) -> dict[str, Decimal]:
    result: dict[str, Decimal] = {}
    for row in rows:
        result[row.customer_id] = result.get(row.customer_id, Decimal(0)) + row.amount
    return result


def report_csv(rows: Iterable[Transaction]) -> str:
    """Customers ordered by total spend, highest first."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["customer_id", "total"])
    for customer, total in sorted(totals(rows).items(), key=lambda i: (-i[1], i[0])):
        writer.writerow([customer, f"{total:.2f}"])
    return out.getvalue()
