"""Binary frame protocol with CRC16-Modbus checksum for MCU <-> PC communication.

Frame format:
    +--------+--------+-----+-----+-----------+---------+
    | 0xAA   | 0x55   | CMD | LEN | PAYLOAD   | CRC16   |
    | 1 byte | 1 byte | 1B  | 1B  | LEN bytes | 2B (LE) |
    +--------+--------+-----+-----+-----------+---------+
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

FRAME_HEADER = b"\xAA\x55"
CMD_SENSOR_DATA = 0x01
CMD_HEARTBEAT = 0x02


class ProtocolError(ValueError):
    """Raised when a received binary frame is malformed or fails CRC check."""


@dataclass(frozen=True)
class Frame:
    """Decoded communication frame."""

    cmd: int
    payload: bytes


@dataclass(frozen=True)
class SensorReading:
    """Parsed telemetry reading from a lower-computer sensor node."""

    temperature_c: float
    voltage_v: float
    device_status: int


def crc16_modbus(data: bytes) -> int:
    """Calculate standard CRC-16/MODBUS checksum."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def encode_frame(cmd: int, payload: bytes) -> bytes:
    """Pack command and payload into a framed byte sequence with CRC16."""
    if not (0 <= cmd <= 0xFF):
        raise ProtocolError(f"Invalid command byte: {cmd}")
    if len(payload) > 255:
        raise ProtocolError(f"Payload too long: {len(payload)} bytes")

    body = bytes([cmd, len(payload)]) + payload
    crc = crc16_modbus(body)
    return FRAME_HEADER + body + struct.pack("<H", crc)


def decode_frame(raw: bytes) -> Frame:
    """Validate header, length, and CRC16, returning a decoded Frame."""
    if len(raw) < 6:
        raise ProtocolError(f"Frame too short: {len(raw)} bytes")
    if raw[:2] != FRAME_HEADER:
        raise ProtocolError(f"Invalid frame header: {raw[:2].hex()}")

    cmd = raw[2]
    payload_len = raw[3]
    expected_total = 4 + payload_len + 2
    if len(raw) != expected_total:
        raise ProtocolError(
            f"Frame length mismatch: expected {expected_total}, got {len(raw)}"
        )

    body = raw[2 : 4 + payload_len]
    received_crc = struct.unpack("<H", raw[-2:])[0]
    computed_crc = crc16_modbus(body)
    if received_crc != computed_crc:
        raise ProtocolError(
            f"CRC mismatch: expected 0x{computed_crc:04X}, got 0x{received_crc:04X}"
        )

    payload = raw[4 : 4 + payload_len]
    return Frame(cmd=cmd, payload=payload)


def encode_sensor_data(
    temperature_c: float, voltage_v: float, device_status: int = 0
) -> bytes:
    """Encode sensor telemetry into a full binary frame."""
    temp_raw = int(round(temperature_c * 100))
    volt_raw = int(round(voltage_v * 100))
    if not (-32768 <= temp_raw <= 32767):
        raise ProtocolError(f"Temperature out of range: {temperature_c}")
    if not (0 <= volt_raw <= 65535):
        raise ProtocolError(f"Voltage out of range: {voltage_v}")
    if not (0 <= device_status <= 255):
        raise ProtocolError(f"Device status out of range: {device_status}")

    payload = struct.pack("<hHB", temp_raw, volt_raw, device_status)
    return encode_frame(CMD_SENSOR_DATA, payload)


def decode_sensor_data(payload: bytes) -> SensorReading:
    """Decode the 5-byte payload of CMD_SENSOR_DATA into a SensorReading."""
    if len(payload) != 5:
        raise ProtocolError(f"Sensor payload must be 5 bytes, got {len(payload)}")
    temp_raw, volt_raw, status = struct.unpack("<hHB", payload)
    return SensorReading(
        temperature_c=temp_raw / 100.0,
        voltage_v=volt_raw / 100.0,
        device_status=status,
    )
