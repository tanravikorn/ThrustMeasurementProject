# Script (Python Serial Monitor + Controller)

Python desktop app for monitoring ESP32 telemetry and sending throttle commands over serial.

## Requirements
- Python 3.9+
- Packages: `pyserial`, `PyQt5`, `pyqtgraph`

Install dependencies:

```powershell
python -m pip install pyserial PyQt5 pyqtgraph
```

## Run
From this folder (`script`):

```powershell
python esp32_serial_monitor.py --port COM3 --baud 115200
```

Replace `COM3` with your board port.

Mock/simulation mode:

```powershell
python esp32_serial_monitor.py --mock
```

## Main Files
- `esp32_serial_monitor.py` app entry point
- `controller_app\app.py` startup + threading
- `controller_app\ui.py` PyQt UI
- `controller_app\serial_io.py` serial reader
- `controller_app\throttle.py` throttle worker/state
- `controller_app\shared_data.py` telemetry buffer model
