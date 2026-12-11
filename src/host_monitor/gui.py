"""Tkinter GUI for the Sensor Host Monitor upper-computer application."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from host_monitor.exporter import export_records_to_csv
from host_monitor.monitor import MonitorEngine
from host_monitor.simulator import SimulatedMCU


class SensorMonitorApp:
    """Desktop upper-computer UI displaying live sensor telemetry and HEX frames."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("工业传感器串口监控上位机 (CI Demo)")
        self.root.geometry("860x580")
        self.root.minsize(760, 520)

        self.engine = MonitorEngine()
        self.mcu = SimulatedMCU(seed=42)
        self.running = False
        self._after_id: str | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="数据源:").pack(side=tk.LEFT)
        self.port_var = tk.StringVar(value="SIM-MCU (模拟串口)")
        port_box = ttk.Combobox(
            top,
            textvariable=self.port_var,
            values=["SIM-MCU (模拟串口)", "COM3 (9600-8N1)", "COM4 (115200-8N1)"],
            state="readonly",
            width=22,
        )
        port_box.pack(side=tk.LEFT, padx=(6, 12))

        self.toggle_btn = ttk.Button(
            top, text="▶ 启动采集", command=self.toggle_acquisition
        )
        self.toggle_btn.pack(side=tk.LEFT, padx=4)

        self.overheat_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            top,
            text="注入超温故障 (>60°C)",
            variable=self.overheat_var,
            command=self._sync_faults,
        ).pack(side=tk.LEFT, padx=(16, 6))

        self.bad_crc_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            top,
            text="注入 CRC 错误",
            variable=self.bad_crc_var,
            command=self._sync_faults,
        ).pack(side=tk.LEFT, padx=6)

        self._build_toolbar_extra(top)

        # Telemetry KPI cards
        cards = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        cards.pack(fill=tk.X)

        self.temp_var = tk.StringVar(value="--.- °C")
        self.volt_var = tk.StringVar(value="--.- V")
        self.stats_var = tk.StringVar(value="正常帧: 0 | 校验错误: 0 | 峰值: --.- °C")
        self.alarm_var = tk.StringVar(value="系统待机")

        self._create_card(cards, "实时温度", self.temp_var).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 6)
        )
        self._create_card(cards, "供电电压", self.volt_var).pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=6
        )

        status_frame = ttk.LabelFrame(cards, text="报警状态", padding=10)
        status_frame.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(6, 0))
        self.alarm_label = tk.Label(
            status_frame,
            textvariable=self.alarm_var,
            font=("Microsoft YaHei UI", 14, "bold"),
            fg="#1f6feb",
        )
        self.alarm_label.pack()

        # Real-time waveform canvas
        chart_frame = ttk.LabelFrame(self.root, text="温度实时趋势曲线 (阈值: 60°C)", padding=8)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 8))
        self.canvas = tk.Canvas(chart_frame, bg="#0d1117", height=180, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Stats bar
        ttk.Label(self.root, textvariable=self.stats_var, padding=(12, 0)).pack(anchor=tk.W)

        # HEX frame log
        log_frame = ttk.LabelFrame(self.root, text="串口帧收发监控 (HEX + 解析结果)", padding=8)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 10))
        self.log_box = scrolledtext.ScrolledText(
            log_frame, height=8, font=("Consolas", 9), state=tk.DISABLED
        )
        self.log_box.pack(fill=tk.BOTH, expand=True)

    def _build_toolbar_extra(self, parent: ttk.Frame) -> None:
        """Add CSV export button to the toolbar."""
        ttk.Button(parent, text="导出 CSV", command=self._export_csv).pack(
            side=tk.RIGHT, padx=4
        )

    def _export_csv(self) -> None:
        if not self.engine.history:
            messagebox.showinfo("提示", "当前没有可导出的采集数据，请先启动采集。")
            return
        file_path = filedialog.asksaveasfilename(
            title="导出传感器历史数据",
            defaultextension=".csv",
            filetypes=[("CSV 文件", "*.csv")],
            initialfile="sensor_telemetry.csv",
        )
        if not file_path:
            return
        count = export_records_to_csv(self.engine.history, file_path)
        messagebox.showinfo("导出成功", f"已导出 {count} 条采集记录到:\n{file_path}")

    def _create_card(
        self, parent: ttk.Frame, title: str, var: tk.StringVar
    ) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text=title, padding=10)
        ttk.Label(frame, textvariable=var, font=("Consolas", 18, "bold")).pack()
        return frame

    def _sync_faults(self) -> None:
        self.mcu.inject_overheat = self.overheat_var.get()
        self.mcu.inject_bad_crc = self.bad_crc_var.get()

    def toggle_acquisition(self) -> None:
        if self.running:
            self.running = False
            if self._after_id is not None:
                self.root.after_cancel(self._after_id)
                self._after_id = None
            self.toggle_btn.config(text="▶ 启动采集")
            self.alarm_var.set("已停止")
            self.alarm_label.config(fg="#6e7781")
        else:
            self.running = True
            self.toggle_btn.config(text="⏹ 停止采集")
            self._poll_once()

    def _poll_once(self) -> None:
        if not self.running:
            return
        raw = self.mcu.next_frame()
        record = self.engine.ingest_raw_frame(raw)

        if record is None:
            raw_hex = " ".join(f"{b:02X}" for b in raw)
            self._append_log(f"[CRC ERROR] RX: {raw_hex}")
            self.alarm_var.set("通信校验异常")
            self.alarm_label.config(fg="#d29922")
        else:
            r = record.reading
            self.temp_var.set(f"{r.temperature_c:5.2f} °C")
            self.volt_var.set(f"{r.voltage_v:5.2f} V")
            if record.alarms:
                self.alarm_var.set("告警: " + ", ".join(record.alarms))
                self.alarm_label.config(fg="#cf222e")
            else:
                self.alarm_var.set("运行正常")
                self.alarm_label.config(fg="#1a7f37")

            self._append_log(
                f"[{record.timestamp}] RX: {record.raw_hex}  =>  "
                f"T={r.temperature_c:.2f}°C, V={r.voltage_v:.2f}V"
            )
            self._redraw_chart()

        max_t = self.engine.max_temperature
        max_str = f"{max_t:.2f}" if max_t is not None else "--.-"
        self.stats_var.set(
            f"正常帧: {self.engine.total_frames} | "
            f"校验错误: {self.engine.error_frames} | "
            f"峰值温度: {max_str} °C"
        )
        self._after_id = self.root.after(400, self._poll_once)

    def _append_log(self, line: str) -> None:
        self.log_box.config(state=tk.NORMAL)
        self.log_box.insert(tk.END, line + "\n")
        self.log_box.see(tk.END)
        self.log_box.config(state=tk.DISABLED)

    def _redraw_chart(self) -> None:
        self.canvas.delete("all")
        width = max(self.canvas.winfo_width(), 400)
        height = max(self.canvas.winfo_height(), 140)
        pad = 20

        min_y, max_y = 10.0, 85.0

        def map_y(temp: float) -> float:
            clamped = max(min_y, min(max_y, temp))
            ratio = (clamped - min_y) / (max_y - min_y)
            return height - pad - ratio * (height - 2 * pad)

        # Draw threshold line at 60°C
        thresh_y = map_y(self.engine.thresholds.max_temp_c)
        self.canvas.create_line(
            pad, thresh_y, width - pad, thresh_y, fill="#f85149", dash=(4, 4)
        )
        self.canvas.create_text(
            width - pad - 4,
            thresh_y - 8,
            text=f"{self.engine.thresholds.max_temp_c:.0f}°C 告警线",
            fill="#f85149",
            anchor=tk.E,
            font=("Microsoft YaHei UI", 8),
        )

        points = list(self.engine.history)[-60:]
        if len(points) < 2:
            return

        step_x = (width - 2 * pad) / max(len(points) - 1, 1)
        coords: list[float] = []
        for idx, rec in enumerate(points):
            coords.append(pad + idx * step_x)
            coords.append(map_y(rec.reading.temperature_c))

        self.canvas.create_line(*coords, fill="#58a6ff", width=2, smooth=False)


def run_gui() -> None:
    """Launch the Tkinter upper-computer application."""
    root = tk.Tk()
    SensorMonitorApp(root)
    root.mainloop()
