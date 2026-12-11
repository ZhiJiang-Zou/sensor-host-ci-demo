"""Simulated MCU data source for running the upper-computer without physical hardware."""

from __future__ import annotations

import math
import random

from host_monitor.protocol import encode_sensor_data


class SimulatedMCU:
    """Generates periodic telemetry frames mimicking a serial-connected sensor board."""

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self._tick = 0
        self.inject_overheat = False
        self.inject_bad_crc = False

    def next_frame(self) -> bytes:
        """Return the next raw binary frame from the simulated device."""
        self._tick += 1
        base_temp = 68.5 if self.inject_overheat else 27.5
        wave = math.sin(self._tick * 0.35) * 2.2
        noise = self._rng.uniform(-0.35, 0.35)
        temperature_c = round(base_temp + wave + noise, 2)

        voltage_v = round(24.0 + self._rng.uniform(-0.25, 0.25), 2)
        status = 1 if self.inject_overheat else 0

        frame = encode_sensor_data(temperature_c, voltage_v, status)
        if self.inject_bad_crc:
            # Flip last byte to simulate line noise / CRC corruption
            corrupted = bytearray(frame)
            corrupted[-1] ^= 0xFF
            return bytes(corrupted)
        return frame
