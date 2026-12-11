"""Entry point for Sensor Host Monitor upper-computer application."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running `python main.py` directly without installing the package
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def run_headless(samples: int) -> int:
    """Run a quick non-GUI acquisition smoke test (useful in CI environments)."""
    from host_monitor.monitor import MonitorEngine
    from host_monitor.simulator import SimulatedMCU

    engine = MonitorEngine()
    mcu = SimulatedMCU(seed=123)
    for _ in range(samples):
        frame = mcu.next_frame()
        rec = engine.ingest_raw_frame(frame)
        if rec is None:
            print("Protocol error encountered", file=sys.stderr)
            return 1
        print(
            f"[{rec.timestamp}] T={rec.reading.temperature_c:.2f}C "
            f"V={rec.reading.voltage_v:.2f}V RX={rec.raw_hex}"
        )
    print(f"Summary: total={engine.total_frames}, avg_temp={engine.average_temperature:.2f}C")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sensor Host Monitor 上位机")
    parser.add_argument(
        "--headless",
        action="store_true",
        help="以无界面命令行模式运行采集冒烟测试（适合 CI 环境）",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=5,
        help="headless 模式采集帧数量 (默认: 5)",
    )
    args = parser.parse_args()

    if args.headless:
        return run_headless(args.samples)

    from host_monitor.gui import run_gui

    run_gui()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
