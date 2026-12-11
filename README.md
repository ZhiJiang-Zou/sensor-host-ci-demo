# 工业传感器串口监控上位机 (GitHub CI & PR 实战演示)

这是一个专门用于直观理解 **GitHub Actions CI** 以及 **分支 -> 提 PR -> 自动检查 -> 合入 `main`** 完整流程的 Python 上位机演示项目。

## 功能概览
- **通信协议层** (`src/host_monitor/protocol.py`)：标准帧头 (`0xAA 0x55`) + 命令字 + 长度 + 负载 + **CRC16-Modbus 校验**。
- **模拟下位机** (`src/host_monitor/simulator.py`)：无需真实硬件，模拟 MCU 周期上报温度/电压帧，并支持一键注入超温故障和 CRC 校验错误。
- **监控引擎** (`src/host_monitor/monitor.py`)：解析数据帧、实时统计峰值/均值、超限告警判定。
- **桌面 GUI** (`src/host_monitor/gui.py`)：基于 Python 内置 `Tkinter`，展示实时数字仪表、温度波形趋势、告警状态与 HEX 报文日志。

## 本地运行

```bash
# 启动图形界面上位机
python main.py

# 无界面冒烟测试（CI 中也会自动执行）
python main.py --headless --samples 5

# 本地运行单元测试
# PowerShell:
$env:PYTHONPATH="src"; python -m unittest discover -s tests -v
```

## CI 流水线说明 (`.github/workflows/ci.yml`)

每次 **向 `main` 推送代码** 或 **向 `main` 提 Pull Request**，GitHub 会自动并行/串行运行 3 个任务：

1. **`lint`（代码规范检查）**：在 Linux 上运行 `ruff check .`，检查语法与风格问题。
2. **`test`（双平台单元测试）**：同时在 **Linux** 和 **Windows** 上运行 `pytest -v` 和命令行冒烟测试。
3. **`build`（打包产物）**：前两个任务全部绿灯通过后，在 Windows 上自动用 `PyInstaller` 打包出 `SensorHostMonitor.exe`，并作为 Artifact 上传，可在 Actions 页面直接下载运行。

## 分支提 PR 合入 `main` 的完整流程

1. 从 `main` 切出功能分支（本项目已预置 `feat/csv-export` 分支，新增数据导出 CSV 功能及对应单元测试）。
2. 将功能分支推送到 GitHub：
   ```bash
   git push -u origin feat/csv-export
   ```
3. 打开 GitHub 仓库页面，点击 **Compare & pull request**，将 `feat/csv-export` 合并到 `main`。
4. 观察 PR 页面底部：GitHub Actions 会自动触发 CI，依次执行 `lint` -> `test` -> `build`。
5. 全部显示 **绿色对勾 ✅** 后，点击 **Merge pull request** 合入 `main`。
6. 合入完成后，`main` 分支会再次自动触发一次 CI，并在 Actions 页面生成最新版本的 `SensorHostMonitor.exe` 产物。
