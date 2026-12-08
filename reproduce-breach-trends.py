#!/usr/bin/env python3
"""Print aggregate counts from the pinned UMD workbook; never export records."""

import argparse
from datetime import date, datetime
import hashlib
from pathlib import Path
import sqlite3

from openpyxl import load_workbook

SHA256 = "1b2a83a0ec88d4421eef5836f32f3c51470adaf037823a58165082f32c18ba04"
SQL = """
WITH study_windows AS (
  SELECT 'Jan–Oct' AS window, orig, event_date, event_type
  FROM umd_events
  WHERE orig IN (0, 1)
    AND (
      (event_date >= '2025-01-01' AND event_date < '2025-11-01')
      OR (event_date >= '2026-01-01' AND event_date < '2026-11-01')
    )
),
sensitivity_windows AS (
  SELECT * FROM study_windows
  UNION ALL
  SELECT 'Jan–Oct excluding Jun and Jul', orig, event_date, event_type
  FROM study_windows
  WHERE substr(event_date, 6, 2) NOT IN ('06', '07')
),
streams AS (
  SELECT window, substr(event_date, 1, 4) AS year,
         CASE orig WHEN 1 THEN 'Original method' ELSE 'GDELT' END AS stream,
         event_type
  FROM sensitivity_windows
  UNION ALL
  SELECT window, substr(event_date, 1, 4), 'Pooled', event_type
  FROM sensitivity_windows
)
SELECT window, year, stream,
       count(*) AS total_records,
       sum(CASE WHEN event_type = 'Disruptive' THEN 1 ELSE 0 END)
         AS disruptive_only,
       sum(CASE WHEN event_type IN ('Disruptive', 'Mixed') THEN 1 ELSE 0 END)
         AS disruptive_or_mixed
FROM streams
GROUP BY window, year, stream
ORDER BY window, year, stream;
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256()
    with args.workbook.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != SHA256:
        parser.error("Workbook does not match the pinned edition (SHA-256).")

    book = load_workbook(args.workbook, read_only=True, data_only=True)
    conn = sqlite3.connect(":memory:")
    try:
        rows = book["Cyber Events Database"].values
        header = next(rows)
        cols = [header.index(name) for name in ("event_date", "original_method", "event_type")]
        conn.execute("CREATE TABLE umd_events(event_date TEXT, orig INTEGER, event_type TEXT)")

        def selected():
            for row in rows:
                event_date, orig, kind = (row[index] for index in cols)
                if isinstance(event_date, datetime):
                    event_date = event_date.date()
                if not isinstance(event_date, date):
                    raise ValueError("Unexpected event-date format")
                yield event_date.isoformat(), orig, kind

        conn.executemany("INSERT INTO umd_events VALUES (?, ?, ?)", selected())
        baseline = {}
        print("Window | Year | Stream | Total | Disruptive | Disruptive + mixed | Disruptive %")
        for window, year, stream, total, count, inclusive in conn.execute(SQL):
            print(f"{window} | {year} | {stream} | {total} | {count} | {inclusive} | {100 * count / total:.1f}")
            if window == "Jan–Oct":
                baseline[year, stream] = (total, count)
        names = ("Original method", "GDELT")
        total25 = baseline["2025", "Pooled"][0]
        fixed26 = sum(
            baseline["2025", stream][0] / total25
            * baseline["2026", stream][1] / baseline["2026", stream][0]
            for stream in names
        )
        print(f"2026 disruptive share using fixed 2025 stream weights: {fixed26:.1%}")
    finally:
        book.close()
        conn.close()


if __name__ == "__main__":
    main()
