import csv
import io
from typing import Iterable

DANGEROUS_CSV_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_csv_value(value: object) -> str:
    text = str(value)
    if text and text[0] in DANGEROUS_CSV_PREFIXES:
        return f"'{text}"
    return text


def generate_finops_csv(rows: Iterable[dict]) -> str:
    output = io.StringIO()
    fieldnames = [
        "date",
        "provider",
        "account_name",
        "service_category",
        "region",
        "cost_usd",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: _sanitize_csv_value(row.get(k, "")) for k in fieldnames})
    return output.getvalue()
