import threading
import time

import serial

from .shared_data import SharedData


def serial_reader(ser: serial.Serial, data: SharedData, stop_event: threading.Event):
    while not stop_event.is_set():
        try:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line:
                continue

            if line.startswith("DATA,"):
                parts = line.split(",")
                if len(parts) != 6:
                    continue
                current = float(parts[1])
                voltage = float(parts[2])
                thrust = float(parts[3])
                power = float(parts[4])
                rpm = int(float(parts[5]))
                data.add_sample(current, voltage, thrust, power, rpm)
            elif line.startswith("ACK,") or line.startswith("ERR,"):
                print(line)
        except Exception as exc:
            print(f"Serial read error: {exc}")
            time.sleep(0.2)
