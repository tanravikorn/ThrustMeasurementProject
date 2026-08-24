import threading
import time

import serial
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
import pyqtgraph as pg

from .shared_data import SharedData


class TelemetryWindow(QMainWindow):
    def __init__(
        self,
        ser: serial.Serial,
        serial_write_lock: threading.Lock,
        data: SharedData,
        throttle_state: dict,
        throttle_lock: threading.Lock,
        throttle_min: int,
        throttle_max: int,
        throttle_step: int,
        throttle_hold_initial_delay: float,
        reader_stop_event: threading.Event,
        throttle_stop_event: threading.Event,
    ):
        super().__init__()
        self.ser = ser
        self.serial_write_lock = serial_write_lock
        self.data = data
        self.throttle_state = throttle_state
        self.throttle_lock = throttle_lock
        self.throttle_min = throttle_min
        self.throttle_max = throttle_max
        self.throttle_step = throttle_step
        self.throttle_hold_initial_delay = throttle_hold_initial_delay
        self.reader_stop_event = reader_stop_event
        self.throttle_stop_event = throttle_stop_event

        self.setWindowTitle("ESP32 Live Telemetry")
        self.resize(1300, 850)
        self._build_ui()

        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update_ui)
        self.update_timer.start(50)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        charts = QGridLayout()
        root.addLayout(charts, stretch=1)

        self.plot_current, self.curve_current = self._create_plot("Current vs Time", "A", "#1f77b4")
        self.plot_voltage, self.curve_voltage = self._create_plot("Voltage vs Time", "V", "#ff7f0e")
        self.plot_power, self.curve_power = self._create_plot("Power vs Time", "W", "#2ca02c")
        self.plot_thrust, self.curve_thrust = self._create_plot("Thrust vs Time", "Thrust", "#d62728")

        charts.addWidget(self.plot_current, 0, 0)
        charts.addWidget(self.plot_voltage, 0, 1)
        charts.addWidget(self.plot_power, 1, 0)
        charts.addWidget(self.plot_thrust, 1, 1)

        pid_row = QHBoxLayout()
        root.addLayout(pid_row)

        pid_row.addWidget(QLabel("Kp"))
        self.input_kp = QLineEdit("0.0")
        self.input_kp.setFixedWidth(90)
        pid_row.addWidget(self.input_kp)

        pid_row.addWidget(QLabel("Ki"))
        self.input_ki = QLineEdit("0.0")
        self.input_ki.setFixedWidth(90)
        pid_row.addWidget(self.input_ki)

        pid_row.addWidget(QLabel("Kd"))
        self.input_kd = QLineEdit("0.0")
        self.input_kd.setFixedWidth(90)
        pid_row.addWidget(self.input_kd)

        self.btn_send_pid = QPushButton("Send PID")
        self.btn_send_pid.clicked.connect(self.send_pid)
        pid_row.addWidget(self.btn_send_pid)
        pid_row.addStretch(1)

        control_row = QHBoxLayout()
        root.addLayout(control_row)

        self.btn_start = QPushButton("Start")
        self.btn_start.clicked.connect(self.send_start)
        control_row.addWidget(self.btn_start)

        self.btn_stop = QPushButton("Stop")
        self.btn_stop.clicked.connect(self.send_stop)
        control_row.addWidget(self.btn_stop)

        self.btn_set_zero = QPushButton("Zero")
        self.btn_set_zero.clicked.connect(self.send_set_zero)
        control_row.addWidget(self.btn_set_zero)

        self.btn_clear_graph = QPushButton("Clear Graph")
        self.btn_clear_graph.clicked.connect(self.clear_graph)
        control_row.addWidget(self.btn_clear_graph)

        self.btn_sweep = QPushButton("Sweep (0-3000)")
        self.btn_sweep.clicked.connect(self.start_auto_throttle)
        control_row.addWidget(self.btn_sweep)

        control_row.addStretch(1)

        throttle_row = QHBoxLayout()
        root.addLayout(throttle_row)

        throttle_row.addWidget(QLabel("Step:"))
        self.btn_step_5 = QPushButton("5")
        self.btn_step_5.setFixedWidth(40)
        self.btn_step_5.setCheckable(True)
        self.btn_step_5.clicked.connect(lambda: self.set_step(5))
        throttle_row.addWidget(self.btn_step_5)

        self.btn_step_20 = QPushButton("20")
        self.btn_step_20.setFixedWidth(40)
        self.btn_step_20.setCheckable(True)
        self.btn_step_20.clicked.connect(lambda: self.set_step(20))
        throttle_row.addWidget(self.btn_step_20)

        self.btn_step_100 = QPushButton("100")
        self.btn_step_100.setFixedWidth(40)
        self.btn_step_100.setCheckable(True)
        self.btn_step_100.clicked.connect(lambda: self.set_step(100))
        throttle_row.addWidget(self.btn_step_100)

        # Initialize button state
        self._update_step_buttons(self.throttle_step)

        throttle_row.addSpacing(20)

        self.btn_left = QPushButton("<")
        self.btn_left.setFixedWidth(60)
        self.btn_left.pressed.connect(lambda: self.start_hold(-1))
        self.btn_left.released.connect(self.stop_hold)
        throttle_row.addWidget(self.btn_left)

        self.throttle_value_label = QLabel("Throttle: 0")
        throttle_row.addWidget(self.throttle_value_label)

        self.btn_right = QPushButton(">")
        self.btn_right.setFixedWidth(60)
        self.btn_right.pressed.connect(lambda: self.start_hold(1))
        self.btn_right.released.connect(self.stop_hold)
        throttle_row.addWidget(self.btn_right)

        self.btn_reset = QPushButton("Reset")
        self.btn_reset.clicked.connect(self.reset_throttle)
        throttle_row.addWidget(self.btn_reset)
        throttle_row.addStretch(1)

        self.latest_label = QLabel("Latest: waiting for telemetry...")
        root.addWidget(self.latest_label)
        self.status_label = QLabel("")
        root.addWidget(self.status_label)

    def set_step(self, val: int):
        with self.throttle_lock:
            self.throttle_state["step"] = val
        self._update_step_buttons(val)
        self.status_label.setText(f"Throttle step set to {val}")

    def _update_step_buttons(self, current_step: int):
        self.btn_step_5.setChecked(current_step == 5)
        self.btn_step_20.setChecked(current_step == 20)
        self.btn_step_100.setChecked(current_step == 100)

    def _create_plot(self, title: str, y_label: str, color: str):
        plot = pg.PlotWidget()
        plot.setTitle(title)
        plot.setLabel("bottom", "Sample #")
        plot.setLabel("left", y_label)
        plot.showGrid(x=True, y=True, alpha=0.25)
        curve = plot.plot([], [], pen=pg.mkPen(color=color, width=2))
        return plot, curve

    def send_pid(self):
        try:
            kp = float(self.input_kp.text())
            ki = float(self.input_ki.text())
            kd = float(self.input_kd.text())
        except ValueError:
            self.status_label.setText("Invalid PID input. Please enter numeric values.")
            return

        command = f"PID,{kp},{ki},{kd}\n"
        self._send_command(command)

    def _send_command(self, command: str):
        with self.serial_write_lock:
            self.ser.write(command.encode("utf-8"))
        self.status_label.setText(f"Sent: {command.strip()}")

    def send_start(self):
        self._send_command("START\n")
        self.is_running = True

    def send_stop(self):
        self._send_command("STOP\n")
        self.is_running = False
        self.reset_throttle()

    def send_set_zero(self):
        self._send_command("SETZERO\n")

    def clear_graph(self):
        self.data.clear_samples()
        self.curve_current.setData([], [])
        self.curve_voltage.setData([], [])
        self.curve_power.setData([], [])
        self.curve_thrust.setData([], [])
        self.status_label.setText("Graph data cleared.")

    def start_hold(self, hold_dir: int):
        with self.throttle_lock:
            self.throttle_state["hold_dir"] = hold_dir
            step = self.throttle_state["step"]
            pending = self.throttle_state["pending"] + hold_dir * step
            pending = max(self.throttle_min, min(self.throttle_max, pending))
            if pending != self.throttle_state["pending"]:
                self.throttle_state["pending"] = pending
                self.throttle_state["gui_dirty"] = True
            self.throttle_state["force_send"] = True
            self.throttle_state["next_hold_time"] = time.time() + self.throttle_hold_initial_delay

    def stop_hold(self):
        with self.throttle_lock:
            if self.throttle_state["hold_dir"] != 0:
                self.throttle_state["hold_dir"] = 0
                self.throttle_state["force_send"] = True

    def reset_throttle(self):
        with self.throttle_lock:
            self.throttle_state["hold_dir"] = 0
            if self.throttle_state["pending"] != 0:
                self.throttle_state["pending"] = 0
                self.throttle_state["gui_dirty"] = True
            self.throttle_state["force_send"] = True

    def start_auto_throttle(self):
        if not self.is_running:
            self.status_label.setText("Error: Please click 'Start' before running the sweep.")
            return

        self.status_label.setText("Starting auto-throttle sweep...")
        threading.Thread(target=self._auto_throttle_worker, daemon=True).start()

    def _auto_throttle_worker(self):
        target = 3000
        step = 100
        delay = 0.2  # 200ms delay between steps
        
        # Reset to 0 first
        self.reset_throttle()
        time.sleep(1.0)

        current = 0
        while current < target:
            current += step
            if current > target:
                current = target
            
            with self.throttle_lock:
                self.throttle_state["pending"] = current
                self.throttle_state["gui_dirty"] = True
                self.throttle_state["force_send"] = True
            
            time.sleep(delay)
        
        self.status_label.setText(f"Auto-throttle sweep complete: {target}")

    def _set_plot_data(self, plot: pg.PlotWidget, curve, x, y, max_points: int):
        curve.setData(x, y)
        x_end = x[-1]
        x_start = max(0, x_end - (max_points - 1))
        plot.setXRange(x_start, x_end + 1, padding=0.0)
        y_min = min(y)
        y_max = max(y)
        if abs(y_max - y_min) < 1e-6:
            y_min -= 1.0
            y_max += 1.0
        pad = (y_max - y_min) * 0.1
        plot.setYRange(y_min - pad, y_max + pad, padding=0.0)

    def update_ui(self):
        with self.throttle_lock:
            pending = self.throttle_state["pending"]
            gui_dirty = self.throttle_state["gui_dirty"]
            if gui_dirty:
                self.throttle_state["gui_dirty"] = False
        if gui_dirty:
            self.throttle_value_label.setText(f"Throttle: {pending}")

        with self.data.lock:
            latest = dict(self.data.latest)
            y_thrust = list(self.data.thrust)
            avg_thrust_2s = 0.0
            if self.data.times:
                times = list(self.data.times)
                cutoff_time = times[-1] - 2.0
                start_idx = 0
                while start_idx < len(times) and times[start_idx] < cutoff_time:
                    start_idx += 1
                window = y_thrust[start_idx:]
                if window:
                    avg_thrust_2s = sum(window) / len(window)

            if len(self.data.times) >= 2:
                sample_count = self.data.sample_count
                max_points = self.data.max_points
                visible_points = len(self.data.times)
                x_start = sample_count - visible_points
                x = list(range(x_start, sample_count))
                y_current = list(self.data.current)
                y_voltage = list(self.data.voltage)
                y_power = list(self.data.power)
                self._set_plot_data(self.plot_current, self.curve_current, x, y_current, max_points)
                self._set_plot_data(self.plot_voltage, self.curve_voltage, x, y_voltage, max_points)
                self._set_plot_data(self.plot_power, self.curve_power, x, y_power, max_points)
                self._set_plot_data(self.plot_thrust, self.curve_thrust, x, y_thrust, max_points)

        self.latest_label.setText(
            "Latest  "
            f"Current: {latest['current']:.3f} A   "
            f"Voltage: {latest['voltage']:.3f} V   "
            f"Power: {latest['power']:.3f} W   "
            f"Thrust: {latest['thrust']:.3f} (EMA: {latest['thrust_ema']:.3f})   "
            f"Avg Thrust(2s): {avg_thrust_2s:.3f}   "
            f"RPM: {latest['rpm']} (EMA: {int(latest['rpm_ema'])})"
        )

    def closeEvent(self, event):
        self.update_timer.stop()
        self.reader_stop_event.set()
        self.throttle_stop_event.set()
        super().closeEvent(event)
