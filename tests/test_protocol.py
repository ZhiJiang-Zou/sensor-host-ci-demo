"""Unit tests for binary frame encoding, decoding, and CRC16 validation."""

from __future__ import annotations

import unittest

from host_monitor.protocol import (
    CMD_SENSOR_DATA,
    ProtocolError,
    crc16_modbus,
    decode_frame,
    decode_sensor_data,
    encode_frame,
    encode_sensor_data,
)


class TestProtocol(unittest.TestCase):
    def test_crc16_modbus_standard_vector(self) -> None:
        # Standard Modbus CRC-16 check value for ASCII "123456789" is 0x4B37
        self.assertEqual(crc16_modbus(b"123456789"), 0x4B37)

    def test_sensor_roundtrip(self) -> None:
        raw = encode_sensor_data(temperature_c=26.35, voltage_v=24.12, device_status=0)
        frame = decode_frame(raw)
        self.assertEqual(frame.cmd, CMD_SENSOR_DATA)

        reading = decode_sensor_data(frame.payload)
        self.assertAlmostEqual(reading.temperature_c, 26.35, places=2)
        self.assertAlmostEqual(reading.voltage_v, 24.12, places=2)
        self.assertEqual(reading.device_status, 0)

    def test_negative_temperature_roundtrip(self) -> None:
        raw = encode_sensor_data(temperature_c=-12.75, voltage_v=12.00, device_status=2)
        reading = decode_sensor_data(decode_frame(raw).payload)
        self.assertAlmostEqual(reading.temperature_c, -12.75, places=2)
        self.assertAlmostEqual(reading.voltage_v, 12.00, places=2)
        self.assertEqual(reading.device_status, 2)

    def test_corrupted_crc_raises_error(self) -> None:
        raw = bytearray(encode_sensor_data(25.0, 24.0))
        raw[-1] ^= 0x01
        with self.assertRaises(ProtocolError):
            decode_frame(bytes(raw))

    def test_invalid_header_raises_error(self) -> None:
        raw = bytearray(encode_frame(CMD_SENSOR_DATA, b"\x00" * 5))
        raw[0] = 0x00
        with self.assertRaises(ProtocolError):
            decode_frame(bytes(raw))

    def test_truncated_frame_raises_error(self) -> None:
        raw = encode_sensor_data(25.0, 24.0)
        with self.assertRaises(ProtocolError):
            decode_frame(raw[:-2])


if __name__ == "__main__":
    unittest.main()
