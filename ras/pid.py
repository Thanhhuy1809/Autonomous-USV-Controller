import time

class PIDController:
    """PID Controller với chống windup và kẹp (clamp) đầu ra."""
    def __init__(self, Kp, Ki, Kd, integral_max=100.0, output_max=200.0):
        self.Kp = Kp
        self.Ki = Ki
        self.Kd = Kd
        self.integral_max = integral_max
        self.output_max = output_max
        self._integral = 0.0
        self._prev_error = 0.0
        self._prev_time = None

    def compute(self, error):
        now = time.time()
        if self._prev_time is None:
            self._prev_time = now
            self._prev_error = error
            return self._clamp(self.Kp * error)

        dt = now - self._prev_time
        if dt <= 0: dt = 0.001

        # P - Proportional (Lực bẻ lái tức thời)
        P = self.Kp * error

        # I - Integral (Bù gió dạt)
        self._integral += error * dt
        self._integral = max(-self.integral_max, min(self.integral_max, self._integral))
        I = self.Ki * self._integral

        # D - Derivative (Phanh hãm quán tính 30kg)
        derivative = (error - self._prev_error) / dt
        D = self.Kd * derivative

        self._prev_error = error
        self._prev_time = now

        return self._clamp(P + I + D)

    def _clamp(self, value):
        return max(-self.output_max, min(self.output_max, value))

    def reset(self):
        self._integral = 0.0
        self._prev_error = 0.0
        self._prev_time = None
