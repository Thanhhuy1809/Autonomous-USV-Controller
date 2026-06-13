import time
import state
from pid import PIDController
from utils import haversine_distance, calculate_bearing, normalize_angle, mix_motors
from can_handler import send_motor_command
from config import (
    PID_KP, PID_KI, PID_KD, PID_INTEGRAL_MAX, PID_OUTPUT_MAX,
    LOOP_RATE_HZ, MODE_MANUAL, MODE_STOP, MODE_AUTO,
    COAST_DISTANCE_M, SLOWDOWN_DISTANCE, HEADING_DEADBAND,
    DEBUG_PRINT, DEBUG_INTERVAL_S
)

def navigation_thread():
    pid = PIDController(
        Kp=PID_KP, Ki=PID_KI, Kd=PID_KD,
        integral_max=PID_INTEGRAL_MAX,
        output_max=PID_OUTPUT_MAX
    )
    
    loop_period = 1.0 / LOOP_RATE_HZ
    last_debug = 0.0

    print(f"🧭 [NAV] Advanced PID Navigation started @ {LOOP_RATE_HZ}Hz")
    print(f"🧭 [NAV] PID: Kp={PID_KP}, Ki={PID_KI}, Kd={PID_KD} (Tuned for 30kg boat)")
    print(f"🧭 [NAV] Coast distance: {COAST_DISTANCE_M}m")

    while True:
        loop_start = time.time()

        with state.data_lock:
            user_mode   = state.data["user_mode"]
            lat         = state.data["lat"]
            lon         = state.data["lon"]
            target_src  = state.data["target_source"]
            if target_src == "WEB" and len(state.data["mission_waypoints"]) > 0:
                wp_idx = state.data["current_wp_idx"]
                if wp_idx < len(state.data["mission_waypoints"]):
                    target_lat = state.data["mission_waypoints"][wp_idx]["lat"]
                    target_lon = state.data["mission_waypoints"][wp_idx]["lng"]
                else:
                    target_lat = state.data["web_lat"]
                    target_lon = state.data["web_lon"]
            else:
                target_lat = state.data["bracelet_lat"]
                target_lon = state.data["bracelet_lon"]
            heading     = state.data["heading_filtered"]
            gps_ok      = state.data["gps_ok"]
            imu_ok      = state.data["imu_ok"] and state.data["heading_init"]
            web_speed   = state.data["auto_speed"]

        has_local  = lat is not None and lon is not None
        has_remote = target_lat is not None and target_lon is not None

        distance = 0.0
        bearing = 0.0
        error = 0.0
        if has_local and has_remote:
            distance = haversine_distance(lat, lon, target_lat, target_lon)
            bearing = calculate_bearing(lat, lon, target_lat, target_lon)
            error   = normalize_angle(bearing - heading)
            with state.data_lock:
                state.data["distance"] = round(distance, 2)
                state.data["bearing"] = round(bearing, 1)
                state.data["error"] = round(error, 1)

        if user_mode == MODE_MANUAL:
            pid.reset()
            send_motor_command(0, 0, MODE_MANUAL)
            with state.data_lock:
                state.data["nav_mode"] = MODE_MANUAL
                state.data["speed"] = 0; state.data["left_pwm"] = 0; state.data["right_pwm"] = 0
                state.data["turn_val"] = 0.0
            if DEBUG_PRINT and (time.time() - last_debug) >= DEBUG_INTERVAL_S:
                last_debug = time.time()
                print(f"🧭 [NAV] MANUAL (RC) | Head={heading:.1f}° | Dist={distance:.1f}m | Err={error:+.1f}°")
            elapsed = time.time() - loop_start
            if elapsed < loop_period: time.sleep(loop_period - elapsed)
            continue

        if user_mode == MODE_STOP:
            pid.reset()
            send_motor_command(0, 0, MODE_STOP)
            with state.data_lock:
                state.data["nav_mode"] = MODE_STOP
                state.data["speed"] = 0; state.data["left_pwm"] = 0; state.data["right_pwm"] = 0
                state.data["turn_val"] = 0.0
            if DEBUG_PRINT and (time.time() - last_debug) >= DEBUG_INTERVAL_S:
                last_debug = time.time()
                print(f"🧭 [NAV] STOP | Head={heading:.1f}° | Dist={distance:.1f}m | Err={error:+.1f}°")
            elapsed = time.time() - loop_start
            if elapsed < loop_period: time.sleep(loop_period - elapsed)
            continue

        nav_ready  = has_local and has_remote and imu_ok

        if not nav_ready:
            pid.reset()
            send_motor_command(0, 0, MODE_STOP)
            with state.data_lock:
                state.data["nav_mode"] = MODE_STOP
                state.data["speed"] = 0; state.data["left_pwm"] = 0; state.data["right_pwm"] = 0
                state.data["turn_val"] = 0.0
            if DEBUG_PRINT and (time.time() - last_debug) >= DEBUG_INTERVAL_S:
                last_debug = time.time()
                missing = []
                if not has_local:  missing.append("NO_GPS")
                if not has_remote: missing.append("NO_VICTIM")
                if not imu_ok:     missing.append("NO_IMU")
                print(f"⏳ [NAV] WAITING | {' + '.join(missing)} | Head={heading:.1f}°")
            elapsed = time.time() - loop_start
            if elapsed < loop_period: time.sleep(loop_period - elapsed)
            continue

        if distance < COAST_DISTANCE_M:
            is_last_wp = True
            with state.data_lock:
                if target_src == "WEB" and state.data["current_wp_idx"] < len(state.data["mission_waypoints"]) - 1:
                    is_last_wp = False
                    state.data["current_wp_idx"] += 1
                    print(f"✅ Đã đến Waypoint {state.data['current_wp_idx']}. Chuyển hướng tới điểm tiếp theo!")
                    
            if is_last_wp:
                left_pwm, right_pwm = 0, 0
                nav_mode = MODE_STOP
                turn_val = 0.0
                speed = 0
                pid.reset()
            else:
                speed = web_speed
                pid.reset()
                turn_val = 0.0
                nav_mode = MODE_AUTO
                left_pwm, right_pwm = mix_motors(speed, turn_val)
        else:
            is_last_wp = True
            with state.data_lock:
                if target_src == "WEB" and state.data["current_wp_idx"] < len(state.data["mission_waypoints"]) - 1:
                    is_last_wp = False
            
            if is_last_wp and distance < SLOWDOWN_DISTANCE:
                ratio = (distance - COAST_DISTANCE_M) / (SLOWDOWN_DISTANCE - COAST_DISTANCE_M)
                speed = max(60, int(web_speed * ratio))
            else:
                speed = web_speed

            if abs(error) < HEADING_DEADBAND:
                turn_val = 0.0
                pid.reset()
            else:
                turn_val = pid.compute(error)

            left_pwm, right_pwm = mix_motors(speed, turn_val)
            nav_mode = MODE_AUTO

        send_motor_command(left_pwm, right_pwm, nav_mode)

        with state.data_lock:
            state.data["speed"]     = speed
            state.data["left_pwm"]  = left_pwm
            state.data["right_pwm"] = right_pwm
            state.data["nav_mode"]  = nav_mode
            state.data["turn_val"]  = turn_val

        if DEBUG_PRINT and (time.time() - last_debug) >= DEBUG_INTERVAL_S:
            last_debug = time.time()
            dir_arrow = "→" if turn_val > 0 else ("←" if turn_val < 0 else "↑")
            print(
                f"🧭 [NAV] PID | "
                f"Dist={distance:5.1f}m | "
                f"Err={error:+6.1f}° | "
                f"Turn={turn_val:+6.1f} {dir_arrow} | "
                f"Spd={speed:3d} | "
                f"L={left_pwm:+4d} R={right_pwm:+4d}"
            )

        elapsed = time.time() - loop_start
        if elapsed < loop_period:
            time.sleep(loop_period - elapsed)
