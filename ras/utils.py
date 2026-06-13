import math
from config import MOTOR_PWM_MAX, MOTOR_PWM_MIN

def haversine_distance(lat1, lon1, lat2, lon2):
    """Tinh khoang cach giua 2 diem GPS (met)."""
    R = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(d_lam/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def calculate_bearing(lat1, lon1, lat2, lon2):
    """Tinh goc bearing tu diem 1 toi diem 2 (0-360)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_lam = math.radians(lon2 - lon1)
    y = math.sin(d_lam) * math.cos(phi2)
    x = math.cos(phi1)*math.sin(phi2) - math.sin(phi1)*math.cos(phi2)*math.cos(d_lam)
    return (math.degrees(math.atan2(y, x)) + 360) % 360

def normalize_angle(angle):
    """Chuan hoa goc ve -180 den +180."""
    while angle > 180: angle -= 360
    while angle < -180: angle += 360
    return angle

def mix_motors(speed, turn):
    """
    Két hợp tốc độ tiến (speed) và lực rẽ PID (turn).
    Nếu turn > 0 (bẻ Phải): motor Trái giảm, motor Phải tăng (đã đảo ngược L/R)
    Nếu turn < 0 (bẻ Trái): motor Phải giảm, motor Trái tăng (đã đảo ngược L/R)
    """
    left_pwm  = speed - turn
    right_pwm = speed + turn
    
    left_pwm  = max(MOTOR_PWM_MIN, min(MOTOR_PWM_MAX, int(left_pwm)))
    right_pwm = max(MOTOR_PWM_MIN, min(MOTOR_PWM_MAX, int(right_pwm)))
    
    return left_pwm, right_pwm
