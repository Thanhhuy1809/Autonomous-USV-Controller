import struct
import time
import can
import state
from config import (
    CAN_ID_LOCAL_GPS, CAN_ID_REMOTE_GPS, CAN_ID_STATUS,
    CAN_ID_IMU, CAN_ID_MOTOR_CMD, HEADING_ALPHA
)

def parse_can_message(msg):
    with state.data_lock:
        if msg.arbitration_id == CAN_ID_LOCAL_GPS and msg.dlc >= 8:
            lat_raw = struct.unpack_from('<i', msg.data, 0)[0]
            lon_raw = struct.unpack_from('<i', msg.data, 4)[0]
            if lat_raw != 0 or lon_raw != 0:
                state.data["lat"] = lat_raw / 1_000_000.0
                state.data["lon"] = lon_raw / 1_000_000.0

        elif msg.arbitration_id == CAN_ID_REMOTE_GPS and msg.dlc >= 8:
            lat_raw = struct.unpack_from('<i', msg.data, 0)[0]
            lon_raw = struct.unpack_from('<i', msg.data, 4)[0]
            if lat_raw != 0 or lon_raw != 0:
                state.data["bracelet_lat"] = lat_raw / 1_000_000.0
                state.data["bracelet_lon"] = lon_raw / 1_000_000.0

        elif msg.arbitration_id == CAN_ID_STATUS and msg.dlc >= 6:
            dist_cm = struct.unpack_from('<I', msg.data, 0)[0]
            state.data["distance"] = round(dist_cm / 100.0, 2)
            state.data["gps_ok"] = (msg.data[4] == 1)
            state.data["lora_ok"] = (msg.data[5] == 1)

        elif msg.arbitration_id == CAN_ID_IMU and msg.dlc >= 8:
            heading = struct.unpack_from('<h', msg.data, 0)[0] / 100.0
            roll    = struct.unpack_from('<h', msg.data, 2)[0] / 100.0
            pitch   = struct.unpack_from('<h', msg.data, 4)[0] / 100.0
            state.data["heading"] = round(heading, 2)
            state.data["roll"]    = round(roll, 2)
            state.data["pitch"]   = round(pitch, 2)
            state.data["imu_sys_cal"] = msg.data[6]
            state.data["imu_mag_cal"] = msg.data[7]
            state.data["imu_ok"] = True

            if not state.data["heading_init"]:
                state.data["heading_filtered"] = heading
                state.data["heading_init"] = True
            else:
                diff = heading - state.data["heading_filtered"]
                while diff > 180: diff -= 360
                while diff < -180: diff += 360
                state.data["heading_filtered"] = (state.data["heading_filtered"] + HEADING_ALPHA * diff) % 360

        elif msg.arbitration_id == 0x104 and msg.dlc >= 4:
            left_fb  = struct.unpack_from('<h', msg.data, 0)[0]
            right_fb = struct.unpack_from('<h', msg.data, 2)[0]
            state.data["left_percent"]  = max(0, min(100, int((left_fb - 1000) / 10.0)))
            state.data["right_percent"] = max(0, min(100, int((right_fb - 1000) / 10.0)))


def can_reader_thread():
    print("📡 [CAN-RX] Dang lang nghe CAN bus...")
    frame_count = 0
    last_report = time.time()

    while True:
        try:
            if state.bus is not None:
                message = state.bus.recv(timeout=1.0)
                if message is not None:
                    parse_can_message(message)
                    frame_count += 1

            now = time.time()
            if now - last_report >= 5.0:
                if frame_count > 0:
                    print(f"📊 [CAN-RX] {frame_count} frames trong 5s")
                else:
                    print("⚠️  [CAN-RX] KHONG NHAN DUOC FRAME NAO!")
                frame_count = 0
                last_report = now
        except Exception as e:
            print(f"❌ [CAN-RX] Loi: {e}")


def send_motor_command(left_pwm, right_pwm, mode):
    if state.bus is None:
        return
    cmd_data = struct.pack('<hhB', int(left_pwm), int(right_pwm), int(mode))
    msg = can.Message(
        arbitration_id=CAN_ID_MOTOR_CMD,
        data=cmd_data,
        is_extended_id=False,
    )
    try:
        state.bus.send(msg, timeout=0.01)
    except can.CanError:
        pass
