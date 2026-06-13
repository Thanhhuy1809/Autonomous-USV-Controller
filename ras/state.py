import threading
from config import MODE_STOP

# =============================================================
# SHARED DATA
# =============================================================

data = {
    # GPS
    "lat": None, "lon": None,
    "bracelet_lat": None, "bracelet_lon": None,
    "web_lat": None, "web_lon": None,
    "mission_waypoints": [],
    "current_wp_idx": 0,
    "target_source": "BRACELET", # "BRACELET" hoac "WEB"
    "distance": None,
    "gps_ok": False, "lora_ok": False,

    # IMU
    "heading": 0.0,
    "heading_filtered": 0.0,
    "heading_init": False,
    "roll": 0.0, "pitch": 0.0,
    "imu_sys_cal": 0, "imu_mag_cal": 0,
    "imu_ok": False,

    # Navigation output
    "bearing": 0.0, "error": 0.0,
    "speed": 0, "left_pwm": 0, "right_pwm": 0,
    "left_percent": 0, "right_percent": 0,
    "nav_mode": MODE_STOP,
    "user_mode": MODE_STOP,
    "auto_speed": 150,
    "turn_val": 0.0, # Giá trị lực rẽ của PID
}

data_lock = threading.Lock()
bus = None
