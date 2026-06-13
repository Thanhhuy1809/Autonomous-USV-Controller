# =============================================================
# CONFIG
# =============================================================

# ----- CAN Bus -----
CAN_CHANNEL   = "can0"
CAN_INTERFACE = "socketcan"
CAN_BITRATE   = 500000

# CAN IDs — Nhan tu ESP32
CAN_ID_LOCAL_GPS  = 0x101
CAN_ID_REMOTE_GPS = 0x102
CAN_ID_STATUS     = 0x103
CAN_ID_IMU        = 0x100

# CAN IDs — Gui toi ESP32
CAN_ID_MOTOR_CMD  = 0x201

# ----- MQTT -----
MQTT_BROKER     = "broker.emqx.io"
MQTT_PORT       = 1883
MQTT_CLIENT_ID  = "usv_pi_b5c_001"
TOPIC_TELEMETRY = "usv/boat1/telemetry"
TOPIC_STATUS    = "usv/boat1/status"
TOPIC_COMMAND   = "usv/boat1/command/#"

# ----- PID Parameters (Dành cho thuyền 20kg) -----
PID_KP = 2.0           
PID_KI = 0.03          
PID_KD = 1.2           

PID_INTEGRAL_MAX = 50.0  
PID_OUTPUT_MAX   = 180.0 

HEADING_DEADBAND = 3.0   

# ----- Distance -----
COAST_DISTANCE_M  = 5.0     
SLOWDOWN_DISTANCE = 20.0    

# ----- Heading Filter -----
HEADING_ALPHA     = 0.25    

# ----- Motor -----
MOTOR_PWM_MAX = 255
MOTOR_PWM_MIN = -255

# ----- Modes -----
MODE_STOP   = 0
MODE_AUTO   = 1
MODE_MANUAL = 2

# ----- Loop -----
LOOP_RATE_HZ     = 20
DEBUG_PRINT      = True
DEBUG_INTERVAL_S = 0.5
