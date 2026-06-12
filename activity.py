from __future__ import annotations

import csv
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
ORDERS_CSV = BASE_DIR / "orders.csv"
ORDERS_V2_CSV = BASE_DIR / "orders_v2.csv"
CLEAN_ORDERS_CSV = BASE_DIR / "clean_orders.csv"
REPORT_MD = BASE_DIR / "report.md"


DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%b %d, %Y",
    "%b %d, %Y",
    "%B %d, %Y",
)


def parse_order_date(value: str) -> str:
    raw = value.strip()
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(raw, date_format).strftime("%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError(f"Could not parse order date: {value!r}")


def normalize_name(value: str) -> str:
    return " ".join(value.split()).title()


def parse_amount(value: str) -> Decimal:
    match = re.search(r"[0-9][0-9,]*(?:\.[0-9]+)?", value)
    if not match:
        raise ValueError(f"Could not parse amount: {value!r}")
    return Decimal(match.group(0).replace(",", "")).quantize(Decimal("0.01"))


def format_indian_rupees(value: Decimal) -> str:
    whole, fractional = f"{value:.2f}".split(".")
    if len(whole) <= 3:
        return f"Rs. {whole}.{fractional}"

    last_three = whole[-3:]
    prefix = whole[:-3]
    groups = []
    while len(prefix) > 2:
        groups.insert(0, prefix[-2:])
        prefix = prefix[:-2]
    if prefix:
        groups.insert(0, prefix)

    return f"Rs. {','.join(groups + [last_three])}.{fractional}"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as csv_file:
        return list(csv.DictReader(csv_file))


def write_clean_orders(rows: list[dict[str, str]]) -> None:
    fieldnames = ["order_id", "order_date", "customer_name", "email", "item", "order_value"]
    with CLEAN_ORDERS_CSV.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)


def escape_markdown_cell(value: str) -> str:
    return value.replace("|", r"\|").replace("\r", " ").replace("\n", " ")


def write_report(rows: list[dict[str, str]], total: Decimal) -> None:
    lines = [
        "# Orders Report",
        "",
        "Source table: clean_orders.csv",
        f"Rows: {len(rows)}",
        f"Total order value: {format_indian_rupees(total)}",
        "",
        "| order_id | order_date | customer_name | email | item | order_value |",
        "|---|---|---|---|---|---:|",
    ]

    for row in rows:
        lines.append(
            "| "
            + " | ".join(
                escape_markdown_cell(row[column])
                for column in ("order_id", "order_date", "customer_name", "email", "item", "order_value")
            )
            + " |"
        )

    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_clean_orders() -> tuple[list[dict[str, str]], Decimal]:
    email_by_order_id = {
        row["order_id"].strip(): row["email"].strip()
        for row in read_csv(ORDERS_V2_CSV)
    }

    clean_rows = []
    total = Decimal("0.00")

    for row in read_csv(ORDERS_CSV):
        order_id = row["order_id"].strip()
        if order_id not in email_by_order_id:
            raise ValueError(f"Missing email for order_id: {order_id}")

        amount = parse_amount(row["amount"])
        total += amount
        clean_rows.append(
            {
                "order_id": order_id,
                "order_date": parse_order_date(row["order_date"]),
                "customer_name": normalize_name(row["customer_name"]),
                "email": email_by_order_id[order_id],
                "item": row["item"].strip(),
                "order_value": format_indian_rupees(amount),
            }
        )

    return clean_rows, total.quantize(Decimal("0.01"))


def main() -> None:
    clean_rows, total = build_clean_orders()
    write_clean_orders(clean_rows)
    write_report(clean_rows, total)
    print(f"Wrote {CLEAN_ORDERS_CSV}")
    print(f"Wrote {REPORT_MD}")
    print(f"Rows: {len(clean_rows)}")
    print(f"Total order value: {format_indian_rupees(total)}")


if __name__ == "__main__":
    main()
