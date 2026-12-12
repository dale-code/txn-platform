"""CronJob entrypoint: python -m app.jobs.report"""
from datetime import UTC, datetime

from app.core import storage
from app.core.transactions import report_csv


def main() -> None:
    key = f"reports/customers-{datetime.now(UTC):%Y-%m-%d}.csv"
    storage.put(key, report_csv(storage.load_transactions()))
    print(f"wrote {key}")


if __name__ == "__main__":
    main()
