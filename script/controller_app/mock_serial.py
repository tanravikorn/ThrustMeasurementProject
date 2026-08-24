import random
import time
import threading

class MockSerial:
    def __init__(self, port, baud, timeout=0.1):
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self.is_open = True
        self.running = False
        self.throttle = 0
        self.start_time = time.time()
        
        # Internal buffer for reading
        self._read_buffer = []
        self._lock = threading.Lock()
        
        # Simulation state
        self._data_thread = threading.Thread(target=self._generate_data, daemon=True)
        self._data_thread.start()

    def _generate_data(self):
        while self.is_open:
            if self.running:
                # Simulate some physics
                # Voltage drops slightly as throttle increases
                voltage = 12.0 - (self.throttle / 4095.0) * 1.5 + random.uniform(-0.05, 0.05)
                # Current increases with throttle
                current = (self.throttle / 4095.0) * 30.0 + random.uniform(-0.2, 0.2)
                # Power = V * I
                power = voltage * current
                # Thrust increases with throttle (quadratic-ish)
                thrust = ((self.throttle / 4095.0) ** 1.5) * 1000.0 + random.uniform(-5, 5)
                # RPM increases with throttle
                rpm = int((self.throttle / 4095.0) * 15000 + random.uniform(-50, 50))

                line = f"DATA,{current:.2f},{voltage:.2f},{thrust:.2f},{power:.2f},{rpm}\n"
                with self._lock:
                    self._read_buffer.append(line)
            
            time.sleep(0.1) # 10Hz telemetry

    def readline(self):
        time.sleep(self.timeout)
        with self._lock:
            if self._read_buffer:
                return self._read_buffer.pop(0).encode('utf-8')
        return b""

    def write(self, data):
        command = data.decode('utf-8').strip()
        print(f"[Mock Serial] Received: {command}")
        
        if command == "START":
            self.running = True
            with self._lock:
                self._read_buffer.append("ACK,STARTED\n")
        elif command == "STOP":
            self.running = False
            self.throttle = 0
            with self._lock:
                self._read_buffer.append("ACK,STOPPED\n")
        elif command.startswith("THROTTLE,"):
            try:
                self.throttle = int(command.split(",")[1])
            except:
                pass
        elif command.startswith("PID,"):
             with self._lock:
                self._read_buffer.append("ACK,PID_UPDATED\n")
        elif command == "SETZERO":
             with self._lock:
                self._read_buffer.append("ACK,ZEROED\n")

    def reset_input_buffer(self):
        with self._lock:
            self._read_buffer.clear()

    def close(self):
        self.is_open = False
