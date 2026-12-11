"""Unit tests for the MonitorEngine and SimulatedMCU."""

from __future__ import annotations

import unittest

from host_monitor.monitor import AlarmThresholds, MonitorEngine
from host_monitor.protocol import encode_sensor_data
from host_monitor.simulator import SimulatedMCU


class TestMonitorEngine(unittest.TestCase):
    def test_normal_reading_has_no_alarm(self) -> None:
        engine = MonitorEngine()
        raw = encode_sensor_data(temperature_c=30.0, voltage_v=24.0)
        rec = engine.ingest_raw_frame(raw, timestamp="12:00:00")
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertEqual(rec.alarms, ())
        self.assertEqual(engine.total_frames, 1)
        self.assertEqual(engine.error_frames, 0)

    def test_over_temperature_and_voltage_alarms(self) -> None:
        engine = MonitorEngine(
            thresholds=AlarmThresholds(max_temp_c=50.0, min_voltage_v=20.0, max_voltage_v=26.0)
        )
        raw = encode_sensor_data(temperature_c=65.5, voltage_v=19.2)
        rec = engine.ingest_raw_frame(raw, timestamp="12:00:01")
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertIn("OVER_TEMP", rec.alarms)
        self.assertIn("LOW_VOLTAGE", rec.alarms)

    def test_bad_crc_frame_increments_error_counter(self) -> None:
        engine = MonitorEngine()
        mcu = SimulatedMCU(seed=7)
        mcu.inject_bad_crc = True
        rec = engine.ingest_raw_frame(mcu.next_frame())
        self.assertIsNone(rec)
        self.assertEqual(engine.total_frames, 0)
        self.assertEqual(engine.error_frames, 1)

    def test_statistics_average_and_max(self) -> None:
        engine = MonitorEngine()
        engine.ingest_raw_frame(encode_sensor_data(20.0, 24.0))
        engine.ingest_raw_frame(encode_sensor_data(40.0, 24.0))
        self.assertAlmostEqual(engine.average_temperature or 0.0, 30.0, places=2)
        self.assertAlmostEqual(engine.max_temperature or 0.0, 40.0, places=2)


if __name__ == "__main__":
    unittest.main()
