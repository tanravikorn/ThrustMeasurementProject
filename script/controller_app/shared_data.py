import threading
import time
from collections import deque


class SharedData:
    def __init__(self, max_points: int = 1500, alpha_thrust: float = 0.1, alpha_rpm: float = 0.1):
        self.lock = threading.Lock()
        self.max_points = max_points
        self.start_time = time.time()
        self.times = deque(maxlen=max_points)
        self.current = deque(maxlen=max_points)
        self.voltage = deque(maxlen=max_points)
        self.thrust = deque(maxlen=max_points)
        self.power = deque(maxlen=max_points)
        self.sample_count = 0
        self.alpha_thrust = alpha_thrust
        self.alpha_rpm = alpha_rpm
        self.latest = {
            "current": 0.0,
            "voltage": 0.0,
            "thrust": 0.0,
            "power": 0.0,
            "rpm": 0,
            "thrust_ema": 0.0,
            "rpm_ema": 0.0,
        }

    def add_sample(self, current: float, voltage: float, thrust: float, power: float, rpm: int):
        now = time.time() - self.start_time
        with self.lock:
            if self.sample_count == 0:
                thrust_ema = thrust
                rpm_ema = float(rpm)
            else:
                thrust_ema = self.alpha_thrust * thrust + (1 - self.alpha_thrust) * self.latest["thrust_ema"]
                rpm_ema = self.alpha_rpm * rpm + (1 - self.alpha_rpm) * self.latest["rpm_ema"]

            self.sample_count += 1
            self.times.append(now)
            self.current.append(current)
            self.voltage.append(voltage)
            self.thrust.append(thrust)
            self.power.append(power)
            self.latest["current"] = current
            self.latest["voltage"] = voltage
            self.latest["thrust"] = thrust
            self.latest["power"] = power
            self.latest["rpm"] = rpm
            self.latest["thrust_ema"] = thrust_ema
            self.latest["rpm_ema"] = rpm_ema

    def clear_samples(self):
        with self.lock:
            self.start_time = time.time()
            self.sample_count = 0
            self.times.clear()
            self.current.clear()
            self.voltage.clear()
            self.thrust.clear()
            self.power.clear()
            self.latest["current"] = 0.0
            self.latest["voltage"] = 0.0
            self.latest["thrust"] = 0.0
            self.latest["power"] = 0.0
            self.latest["rpm"] = 0
            self.latest["thrust_ema"] = 0.0
            self.latest["rpm_ema"] = 0.0
