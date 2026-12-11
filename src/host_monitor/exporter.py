"""CSV export utilities for saving upper-computer telemetry history."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from host_monitor.monitor import SampleRecord

CSV_HEADERS = ["timestamp", "temperature_c", "voltage_v", "device_status", "alarms", "raw_hex"]


def export_records_to_csv(records: Iterable[SampleRecord], output_path: Path | str) -> int:
    """Export sample records to a UTF-8 CSV file and return the number of rows written."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with path.open("w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(CSV_HEADERS)
        for rec in records:
            writer.writerow(
                [
                    rec.timestamp,
                    f"{rec.reading.temperature_c:.2f}",
                    f"{rec.reading.voltage_v:.2f}",
                    rec.reading.device_status,
                    ";".join(rec.alarms),
                    rec.raw_hex,
                ]
            )
            count += 1
    return count
