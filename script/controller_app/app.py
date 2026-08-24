import argparse
import sys
import threading
import time

import serial

try:
    from PyQt5.QtWidgets import QApplication
except ImportError as exc:
    raise SystemExit(
        "Missing GUI dependencies. Install with: pip install pyqtgraph PyQt5 pyserial"
    ) from exc

from .serial_io import serial_reader
from .shared_data import SharedData
from .throttle import build_throttle_state, throttle_worker
from .ui import TelemetryWindow
from .mock_serial import MockSerial


def main():
    parser = argparse.ArgumentParser(description="ESP32 serial monitor + PID sender")
    parser.add_argument("--port", help="Serial port, e.g. COM3")
    parser.add_argument("--baud", type=int, default=115200, help="Baud rate")
    parser.add_argument("--mock", action="store_true", help="Use mock serial for demo/testing")
    args = parser.parse_args()

    if args.mock:
        print("Running in MOCK mode (Simulation)")
        ser = MockSerial(args.port or "MOCK", args.baud)
    else:
        if not args.port:
            parser.error("--port is required unless --mock is used")
        ser = serial.Serial(args.port, args.baud, timeout=0.2)
    
    time.sleep(2.0)
    ser.reset_input_buffer()

    data = SharedData(max_points=1500)
    serial_write_lock = threading.Lock()

    reader_stop_event = threading.Event()
    throttle_stop_event = threading.Event()

    reader_thread = threading.Thread(target=serial_reader, args=(ser, data, reader_stop_event), daemon=True)
    reader_thread.start()

    throttle_min = 0
    throttle_max = 4095
    throttle_step = 100
    throttle_send_interval = 0.05
    throttle_hold_initial_delay = 0.30
    throttle_hold_interval = 0.05
    throttle_lock = threading.Lock()
    throttle_state = build_throttle_state(initial_pending=0, initial_step=throttle_step)

    throttle_thread = threading.Thread(
        target=throttle_worker,
        args=(
            ser,
            serial_write_lock,
            throttle_state,
            throttle_lock,
            throttle_stop_event,
            throttle_min,
            throttle_max,
            throttle_send_interval,
            throttle_hold_interval,
        ),
        daemon=True,
    )
    throttle_thread.start()

    app = QApplication(sys.argv)
    window = TelemetryWindow(
        ser=ser,
        serial_write_lock=serial_write_lock,
        data=data,
        throttle_state=throttle_state,
        throttle_lock=throttle_lock,
        throttle_min=throttle_min,
        throttle_max=throttle_max,
        throttle_step=throttle_step,
        throttle_hold_initial_delay=throttle_hold_initial_delay,
        reader_stop_event=reader_stop_event,
        throttle_stop_event=throttle_stop_event,
    )
    window.show()

    exit_code = app.exec()

    reader_stop_event.set()
    throttle_stop_event.set()
    reader_thread.join(timeout=1.0)
    throttle_thread.join(timeout=1.0)
    ser.close()
    return exit_code
