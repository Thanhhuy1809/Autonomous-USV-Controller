# Autonomous USV Controller

Hệ thống mã nguồn mở điều khiển chuyên nghiệp cho Thuyền Tự Hành (Unmanned Surface Vehicle - USV). Dự án được thiết kế theo kiến trúc phân tán (Distributed Architecture) kết hợp giữa hệ điều hành thời gian thực (RTOS) trên ESP32 và sức mạnh xử lý điều hướng trên Raspberry Pi.

## Kiến Trúc Hệ Thống

Dự án được chia thành 3 thành phần chính:

1. **`ras/` (Raspberry Pi - Advanced Navigation & Telemetry)**
   - Đảm nhiệm thuật toán điều hướng PID phức tạp cho thuyền (tối ưu cho thuyền 20kg - 30kg).
   - Giao tiếp với ESP32 qua giao thức CAN Bus chuẩn công nghiệp để đảm bảo độ trễ thấp và chống nhiễu.
   - Giao tiếp với Web Dashboard qua MQTT để truyền nhận Telemetry (vị trí, trạng thái) và nhận lệnh Mission (Waypoint).

2. **`esp_dong_co/` (ESP32 Motor Controller)**
   - Nhận lệnh tốc độ và góc lái từ Raspberry Pi qua CAN Bus.
   - Điều khiển băm xung (PWM) trực tiếp cho 2 động cơ độc lập.

3. **`esp_gps/` (ESP32 GPS & LoRa Telemetry)**
   - Hệ thống dự phòng và định vị cục bộ/từ xa.
   - Giao tiếp qua LoRa để truyền tọa độ giữa thuyền và trạm điều khiển (hoặc vòng tay đeo người dùng).

## Hướng Dẫn Sử Dụng

### 1. Chạy mã nguồn trên Raspberry Pi
Thay vì phải nhớ nhiều lệnh khởi tạo CAN Bus và chạy script thủ công, bạn chỉ cần chạy **duy nhất 1 câu lệnh**:

```bash
cd ras
chmod +x run.sh
./run.sh
```

*(Script này sẽ tự động `up` mạng `can0` với bitrate `500000` và khởi chạy hệ thống điều hướng `main.py`)*

### 2. Cấu trúc chuẩn ESP-IDF (Dành cho RTOS)
Mã nguồn ESP32 ban đầu được viết trên nền Arduino IDE. Để chuẩn hóa chuyên nghiệp, mã nguồn đã được tổ chức lại theo chuẩn ESP-IDF Framework trong thư mục `esp_idf_projects/`. Bạn có thể dùng `idf.py build` và `idf.py flash` để nạp code.

---
*Dự án được duy trì và phát triển bởi Thanhhuy1809.*