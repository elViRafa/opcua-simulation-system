import time
import math
import random

class EnginePhysics:
    """
    Physical simulation of an industrial diesel/gas engine driving a generator or pump.
    Models RPM acceleration dynamics, thermodynamic temperature buildup, hydro-dynamic oil pressure,
    vibration harmonics, and fault conditions.
    """
    def __init__(self):
        # Operational parameters
        self.is_running = False
        self.target_speed = 0.0      # Target RPM (0 - 3600)
        self.current_speed = 0.0     # Actual RPM
        self.temperature = 25.0      # Coolant temperature (°C)
        self.ambient_temp = 25.0     # Ambient temperature (°C)
        self.oil_pressure = 0.0      # Oil pressure (bar)
        self.vibration = 0.0         # Vibration RMS (mm/s)
        self.total_hours = 124.5     # Total runtime hours accumulated
        self.trip_counter = 0.0      # Seconds in current trip

        # Fault management (0: OK, 1: Overheat, 2: Low Oil Pressure, 3: High Vibration, 4: E-Stop)
        self.fault_code = 0
        self.fault_message = "Normal Operation"
        self.overheat_threshold = 105.0
        self.low_oil_threshold = 1.2
        self.high_vib_threshold = 12.0

        # Physical constants
        self.max_speed = 3600.0
        self.accel_rate = 600.0     # RPM per second acceleration
        self.decel_rate = 800.0     # RPM per second deceleration

    def start(self) -> tuple[bool, str]:
        if self.fault_code != 0:
            return False, f"Cannot start engine while fault active: {self.fault_message}"
        self.is_running = True
        if self.target_speed == 0.0:
            self.target_speed = 1800.0  # Standard nominal 1800 RPM (60 Hz generation)
        return True, "Engine start command accepted"

    def stop(self) -> tuple[bool, str]:
        self.is_running = False
        self.target_speed = 0.0
        return True, "Engine stop command accepted"

    def set_target_speed(self, speed: float) -> tuple[bool, str]:
        if speed < 0.0 or speed > self.max_speed:
            return False, f"Speed setpoint out of range (0 - {self.max_speed} RPM)"
        self.target_speed = float(speed)
        if self.target_speed > 0 and not self.is_running and self.fault_code == 0:
            self.is_running = True
        return True, f"Target speed updated to {self.target_speed:.1f} RPM"

    def reset_fault(self) -> tuple[bool, str]:
        self.fault_code = 0
        self.fault_message = "Normal Operation"
        if self.temperature > 85.0:
            self.temperature = 70.0  # Safe temperature reset upon acknowledgment
        return True, "Fault cleared and safety interlocks reset successfully"

    def inject_fault(self, fault_code: int) -> tuple[bool, str]:
        faults = {
            1: (1, "High Temperature Fault (Simulated Overheat)"),
            2: (2, "Low Oil Pressure Fault (Simulated Pump Failure)"),
            3: (3, "High Vibration Fault (Simulated Unbalance)"),
            4: (4, "Emergency Stop Tripped")
        }
        if fault_code in faults:
            self.fault_code, self.fault_message = faults[fault_code]
            self.stop()
            return True, f"Injected fault: {self.fault_message}"
        return False, "Invalid fault code"

    def step(self, dt: float = 0.5):
        """Advance physical simulation state by dt seconds."""
        # 1. RPM Dynamics
        if self.is_running and self.fault_code == 0:
            if self.current_speed < self.target_speed:
                self.current_speed = min(self.target_speed, self.current_speed + self.accel_rate * dt)
            elif self.current_speed > self.target_speed:
                self.current_speed = max(self.target_speed, self.current_speed - self.decel_rate * dt)
        else:
            self.current_speed = max(0.0, self.current_speed - self.decel_rate * dt)
            if self.current_speed == 0.0:
                self.is_running = False

        # Add small operational RPM noise (~0.2%)
        if self.current_speed > 50:
            noise = random.uniform(-0.003, 0.003) * self.current_speed
            effective_speed = max(0.0, self.current_speed + noise)
        else:
            effective_speed = self.current_speed

        speed_ratio = effective_speed / self.max_speed

        # 2. Temperature Dynamics
        # Heat generation scales with speed ratio; cooling dissipation scales with (Temp - Ambient)
        if self.is_running:
            heat_gen = 0.25 * (speed_ratio ** 1.5) * dt * 45.0
            if self.fault_code == 1:
                heat_gen += 2.5 * dt  # Overheat buildup while running
        else:
            heat_gen = 0.0  # Stopped engine produces no heat

        heat_loss = 0.04 * (self.temperature - self.ambient_temp) * dt
        self.temperature += (heat_gen - heat_loss)
        self.temperature = max(self.ambient_temp, min(140.0, self.temperature))

        # 3. Oil Pressure Dynamics
        # Oil pressure rises with speed, drops slightly with higher temperature (viscosity loss)
        if effective_speed > 100:
            base_pressure = 0.5 + 4.5 * (speed_ratio ** 0.8)
            temp_penalty = max(0.0, (self.temperature - 90.0) * 0.02)
            noise_press = random.uniform(-0.05, 0.05)
            self.oil_pressure = max(0.0, base_pressure - temp_penalty + noise_press)
            if self.fault_code == 2:
                self.oil_pressure = random.uniform(0.2, 0.8)  # Low pressure fault
        else:
            self.oil_pressure = max(0.0, self.oil_pressure - 2.0 * dt)

        # 4. Vibration Dynamics
        if effective_speed > 100:
            base_vib = 1.0 + 4.5 * (speed_ratio ** 2)
            vib_noise = random.uniform(-0.2, 0.2)
            self.vibration = max(0.0, base_vib + vib_noise)
            if self.fault_code == 3:
                self.vibration += 8.0 + random.uniform(-0.5, 0.5)
        else:
            self.vibration = max(0.0, self.vibration - 3.0 * dt)

        # 5. Hours & Trip accumulation
        if effective_speed > 300:
            self.trip_counter += dt
            self.total_hours += dt / 3600.0

        # 6. Automatic Fault Detection & Trip
        if self.fault_code == 0:
            if self.temperature >= self.overheat_threshold:
                self.fault_code = 1
                self.fault_message = f"HIGH TEMP ALARM: {self.temperature:.1f} °C (Threshold: {self.overheat_threshold} °C)"
                self.stop()
            elif effective_speed > 800 and self.oil_pressure < self.low_oil_threshold:
                self.fault_code = 2
                self.fault_message = f"LOW OIL PRESSURE ALARM: {self.oil_pressure:.2f} bar (Threshold: {self.low_oil_threshold} bar)"
                self.stop()
            elif self.vibration >= self.high_vib_threshold:
                self.fault_code = 3
                self.fault_message = f"HIGH VIBRATION ALARM: {self.vibration:.1f} mm/s (Threshold: {self.high_vib_threshold} mm/s)"
                self.stop()
