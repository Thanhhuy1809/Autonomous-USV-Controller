import json
import state
from config import MODE_STOP, MODE_AUTO, MODE_MANUAL, TOPIC_COMMAND

def handle_command(topic, payload):
    try:
        if topic.endswith("mode"):
            mode_str = payload.decode().strip().upper()
            print(f"📥 [MQTT] Mode: {mode_str}")
            with state.data_lock:
                if mode_str in ("0", "STOP"):
                    state.data["user_mode"] = MODE_STOP
                elif mode_str in ("1", "AUTO"):
                    state.data["user_mode"] = MODE_AUTO
                elif mode_str in ("2", "MANUAL"):
                    state.data["user_mode"] = MODE_MANUAL

        elif topic.endswith("speed"):
            spd = max(0, min(255, int(payload.decode().strip())))
            with state.data_lock:
                state.data["auto_speed"] = spd
            print(f"🏎️  [MQTT] Speed = {spd}/255")

        elif topic.endswith("mission"):
            mission_data = json.loads(payload.decode())
            mission = mission_data.get("mission", [])
            with state.data_lock:
                state.data["mission_waypoints"] = mission
                state.data["current_wp_idx"] = 0
                if len(mission) > 0:
                    state.data["web_lat"] = mission[0].get("lat")
                    state.data["web_lon"] = mission[0].get("lng")
                    state.data["target_source"] = "WEB"
                    print(f"📍 [MQTT] Nhận danh sách {len(mission)} điểm đến từ Web!")
                else:
                    state.data["target_source"] = "BRACELET"
                    print("📍 [MQTT] Xoa điểm Web, tro ve bam theo Vong tay!")

    except Exception as e:
        print(f"❌ [MQTT] Error: {e}")

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ [MQTT] Connected!")
        client.subscribe(TOPIC_COMMAND)
    else:
        print(f"❌ [MQTT] Connect failed: {rc}")

def on_disconnect(client, userdata, rc):
    print("⚠️  [MQTT] Disconnected!")

def on_message(client, userdata, msg):
    handle_command(msg.topic, msg.payload)
