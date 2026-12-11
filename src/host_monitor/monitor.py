"""Core monitoring engine: frame ingestion, alarm evaluation, and statistics."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime

from host_monitor.protocol import (
    CMD_SENSOR_DATA,
    ProtocolError,
    SensorReading,
    decode_frame,
    decode_sensor_data,
)


@dataclass
class AlarmThresholds:
    """Configurable alarm thresholds for temperature and supply voltage."""

    max_temp_c: float = 60.0
    min_voltage_v: float = 21.0
    max_voltage_v: float = 26.5


@dataclass(frozen=True)
class SampleRecord:
    """Single timestamped telemetry sample stored by the monitor."""

    timestamp: str
    reading: SensorReading
    alarms: tuple[str, ...]
    raw_hex: str


class MonitorEngine:
    """Stateful upper-computer data processor."""

    def __init__(
        self,
        thresholds: AlarmThresholds | None = None,
        history_size: int = 200,
    ) -> None:
        self.thresholds = thresholds or AlarmThresholds()
        self.history: deque[SampleRecord] = deque(maxlen=history_size)
        self.total_frames: int = 0
        self.error_frames: int = 0

    def evaluate_alarms(self, reading: SensorReading) -> tuple[str, ...]:
        """Return active alarm codes for a reading."""
        alarms: list[str] = []
        if reading.temperature_c > self.thresholds.max_temp_c:
            alarms.append("OVER_TEMP")
        if reading.voltage_v < self.thresholds.min_voltage_v:
            alarms.append("LOW_VOLTAGE")
        elif reading.voltage_v > self.thresholds.max_voltage_v:
            alarms.append("HIGH_VOLTAGE")
        return tuple(alarms)

    def ingest_raw_frame(
        self, raw: bytes, timestamp: str | None = None
    ) -> SampleRecord | None:
        """Decode and record a raw frame. Returns None on protocol errors."""
        try:
            frame = decode_frame(raw)
            if frame.cmd != CMD_SENSOR_DATA:
                return None
            reading = decode_sensor_data(frame.payload)
        except ProtocolError:
            self.error_frames += 1
            return None

        self.total_frames += 1
        alarms = self.evaluate_alarms(reading)
        ts = timestamp or datetime.now().strftime("%H:%M:%S")
        record = SampleRecord(
            timestamp=ts,
            reading=reading,
            alarms=alarms,
            raw_hex=" ".join(f"{b:02X}" for b in raw),
        )
        self.history.append(record)
        return record

    @property
    def average_temperature(self) -> float | None:
        """Average temperature across stored history."""
        if not self.history:
            return None
        return sum(r.reading.temperature_c for r in self.history) / len(self.history)

    @property
    def max_temperature(self) -> float | None:
        """Maximum temperature across stored history."""
        if not self.history:
            return None
        return max(r.reading.temperature_c for r in self.history)
