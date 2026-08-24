import threading
import time

import serial


def build_throttle_state(initial_pending: int = 0, initial_step: int = 100) -> dict:
    return {
        "pending": initial_pending,
        "step": initial_step,
        "last_sent": None,
        "last_send_time": 0.0,
        "hold_dir": 0,
        "next_hold_time": 0.0,
        "force_send": False,
        "gui_dirty": False,
    }


def throttle_worker(
    ser: serial.Serial,
    serial_write_lock: threading.Lock,
    throttle_state: dict,
    throttle_lock: threading.Lock,
    stop_event: threading.Event,
    throttle_min: int,
    throttle_max: int,
    throttle_send_interval: float,
    throttle_hold_interval: float,
):
    while not stop_event.is_set():
        now = time.time()
        send_value = None

        with throttle_lock:
            hold_dir = throttle_state["hold_dir"]
            step = throttle_state["step"]
            if hold_dir != 0 and now >= throttle_state["next_hold_time"]:
                steps = int((now - throttle_state["next_hold_time"]) / throttle_hold_interval) + 1
                throttle_state["next_hold_time"] += steps * throttle_hold_interval
                pending = throttle_state["pending"] + hold_dir * steps * step
                pending = max(throttle_min, min(throttle_max, pending))
                if pending != throttle_state["pending"]:
                    throttle_state["pending"] = pending
                    throttle_state["gui_dirty"] = True

            pending = throttle_state["pending"]
            last_sent = throttle_state["last_sent"]
            force_send = throttle_state["force_send"]
            can_send = force_send or (now - throttle_state["last_send_time"]) >= throttle_send_interval

            if pending != last_sent and can_send:
                send_value = pending
                throttle_state["last_sent"] = pending
                throttle_state["last_send_time"] = now
                throttle_state["force_send"] = False
            elif force_send and pending == last_sent:
                throttle_state["force_send"] = False

        if send_value is not None:
            command = f"THROTTLE,{send_value}\n"
            with serial_write_lock:
                ser.write(command.encode("utf-8"))

        time.sleep(0.01)
