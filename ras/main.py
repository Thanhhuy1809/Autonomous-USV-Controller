#!/usr/bin/env python3
import json
import threading
import time
import can
import paho.mqtt.client as mqtt

import state
from config import (
    CAN_CHANNEL, CAN_INTERFACE, CAN_BITRATE,
    MQTT_BROKER, MQTT_PORT, MQTT_CLIENT_ID,
    TOPIC_STATUS, TOPIC_TELEMETRY,
    MODE_STOP, MODE_AUTO, MODE_MANUAL
)
from can_handler import can_reader_thread, send_motor_command
from nav_thread import navigation_thread
import mqtt_handler

if __name__ == "__main__":
    print("=" * 60)
    print("  🚤 USV — ADVANCED PID NAVIGATION")
    print("  Tuned for: 20kg Boat")
    print("=" * 60)

    try:
        state.bus = can.interface.Bus(channel=CAN_CHANNEL, interface=CAN_INTERFACE)
        print(f"✅ [CAN] Connected: {CAN_CHANNEL}")
    except Exception as e:
        print(f"❌ [CAN] Error: {e}")
        print(f"   Run: sudo ip link set {CAN_CHANNEL} up type can bitrate {CAN_BITRATE}")
        exit(1)

    threading.Thread(target=can_reader_thread, daemon=True).start()
    threading.Thread(target=navigation_thread, daemon=True).start()

    mqtt_client = mqtt.Client(client_id=MQTT_CLIENT_ID)
    mqtt_client.on_connect = mqtt_handler.on_connect
    mqtt_client.on_disconnect = mqtt_handler.on_disconnect
    mqtt_client.on_message = mqtt_handler.on_message

    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_start()
    except Exception as e:
        print(f"❌ [MQTT] Error: {e}")
        exit(1)

    print("\n🏁 READY!\n")

    try:
        while True:
            with state.data_lock:
                d = dict(state.data)

            mode_names = {MODE_STOP: "STOP", MODE_AUTO: "AUTO", MODE_MANUAL: "MANUAL"}

            status_msg = {
                "online": True,
                "gps_ok": d["gps_ok"],
                "lora_ok": d["lora_ok"],
                "imu_ok": d["imu_ok"],
                "imu_cal": f"S{d['imu_sys_cal']}M{d['imu_mag_cal']}",
                "nav_mode": mode_names.get(d["nav_mode"], "STOP"),
                "heading": d["heading"],
                "left_motor": d["left_percent"],
                "right_motor": d["right_percent"],
                "timestamp": int(time.time()),
            }
            mqtt_client.publish(TOPIC_STATUS, json.dumps(status_msg))

            if d["lat"] is not None and d["lon"] is not None:
                telemetry = {
                    "lat": d["lat"], "lon": d["lon"],
                    "heading": d["heading"],
                    "bearing": d["bearing"],
                    "error": d["error"],
                    "distance": d.get("distance"),
                    "speed": d["speed"],
                    "left_pwm": d["left_pwm"],
                    "right_pwm": d["right_pwm"],
                    "left_motor": d["left_percent"],
                    "right_motor": d["right_percent"],
                    "nav_mode": mode_names.get(d["nav_mode"], "STOP"),
                }
                with state.data_lock:
                    if d["target_source"] == "WEB" and len(d["mission_waypoints"]) > d["current_wp_idx"]:
                        t_lat = d["mission_waypoints"][d["current_wp_idx"]]["lat"]
                        t_lon = d["mission_waypoints"][d["current_wp_idx"]]["lng"]
                    else:
                        t_lat = d["bracelet_lat"]
                        t_lon = d["bracelet_lon"]
                
                if t_lat is not None:
                    telemetry["remote_lat"] = t_lat
                    telemetry["remote_lon"] = t_lon

                mqtt_client.publish(TOPIC_TELEMETRY, json.dumps(telemetry))

                print(
                    f"📡 [MQTT] Lat={d['lat']:.6f} Lon={d['lon']:.6f} | "
                    f"Head={d['heading']:.1f}° | "
                    f"Bear={d['bearing']:.1f}° | "
                    f"Err={d['error']:+.1f}° | "
                    f"Dist={d.get('distance', 0)}m | "
                    f"L={d['left_pwm']:+d} R={d['right_pwm']:+d} | "
                    f"GPS:{'OK' if d['gps_ok'] else 'NO'} "
                    f"LoRa:{'OK' if d['lora_ok'] else 'NO'} "
                    f"IMU:{'OK' if d['imu_ok'] else 'NO'}"
                )
            else:
                print("⏳ [MQTT] Cho GPS...")

            time.sleep(1)

    except KeyboardInterrupt:
        print("\n🛑 DUNG...")
        send_motor_command(0, 0, MODE_STOP)
        time.sleep(0.1)
        send_motor_command(0, 0, MODE_STOP)
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
        if state.bus:
            state.bus.shutdown()
        print("✅ Thoat an toan.")
