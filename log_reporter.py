from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
LOGS_CSV = BASE_DIR / "logs.csv"
SUMMARY_MD = BASE_DIR / "summary.md"


def parse_timestamp(value: str) -> datetime:
    raw = value.strip()
    for date_format in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, date_format)
        except ValueError:
            continue
    raise ValueError(f"Could not parse timestamp: {value!r}")


def read_logs(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as csv_file:
        return list(csv.DictReader(csv_file))


def build_summary(rows: list[dict[str, str]]) -> str:
    requests_by_date: Counter[str] = Counter()
    response_times_by_endpoint: defaultdict[str, list[float]] = defaultdict(list)

    for row in rows:
        request_date = parse_timestamp(row["timestamp"]).date().isoformat()
        endpoint = row["endpoint"].strip()
        response_time = float(row["response_time_ms"])

        requests_by_date[request_date] += 1
        response_times_by_endpoint[endpoint].append(response_time)

    slowest = sorted(
        (
            (endpoint, sum(times) / len(times), len(times))
            for endpoint, times in response_times_by_endpoint.items()
        ),
        key=lambda item: item[1],
        reverse=True,
    )[:3]

    lines = [
        "# Log Summary",
        "",
        f"Source: {LOGS_CSV.name}",
        f"Total requests: {len(rows)}",
        "",
        "## Requests By Date",
        "",
        "| Date | Request Count |",
        "|---|---:|",
    ]

    for request_date in sorted(requests_by_date):
        lines.append(f"| {request_date} | {requests_by_date[request_date]} |")

    lines.extend(
        [
            "",
            "## Top 3 Slowest Endpoints",
            "",
            "| Endpoint | Average Response Time | Request Count |",
            "|---|---:|---:|",
        ]
    )

    for endpoint, average_time, request_count in slowest:
        lines.append(f"| {endpoint} | {average_time:.2f} ms | {request_count} |")

    return "\n".join(lines) + "\n"


def main() -> None:
    rows = read_logs(LOGS_CSV)
    SUMMARY_MD.write_text(build_summary(rows), encoding="utf-8")
    print(f"Wrote {SUMMARY_MD}")


if __name__ == "__main__":
    main()
