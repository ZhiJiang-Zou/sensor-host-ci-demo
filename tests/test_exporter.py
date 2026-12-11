"""Unit tests for CSV telemetry exporter."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from host_monitor.exporter import CSV_HEADERS, export_records_to_csv
from host_monitor.monitor import MonitorEngine
from host_monitor.protocol import encode_sensor_data


class TestExporter(unittest.TestCase):
    def test_export_records_writes_header_and_rows(self) -> None:
        engine = MonitorEngine()
        engine.ingest_raw_frame(encode_sensor_data(28.40, 24.05), timestamp="10:00:01")
        engine.ingest_raw_frame(encode_sensor_data(66.80, 23.90), timestamp="10:00:02")

        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "telemetry.csv"
            written = export_records_to_csv(engine.history, out)
            self.assertEqual(written, 2)

            with out.open("r", encoding="utf-8-sig", newline="") as fp:
                rows = list(csv.reader(fp))

            self.assertEqual(rows[0], CSV_HEADERS)
            self.assertEqual(rows[1][0], "10:00:01")
            self.assertEqual(rows[1][1], "28.40")
            self.assertEqual(rows[1][4], "")
            self.assertEqual(rows[2][0], "10:00:02")
            self.assertEqual(rows[2][4], "OVER_TEMP")

    def test_export_empty_records_writes_header_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "empty.csv"
            written = export_records_to_csv([], out)
            self.assertEqual(written, 0)

            with out.open("r", encoding="utf-8-sig", newline="") as fp:
                rows = list(csv.reader(fp))
            self.assertEqual(rows, [CSV_HEADERS])


if __name__ == "__main__":
    unittest.main()
