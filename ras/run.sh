#!/bin/bash

echo "=========================================================="
echo "    KHOI TAO HE THONG USV AUTONOMOUS CONTROLLER"
echo "=========================================================="

# 1. Khởi tạo giao diện CAN Bus
echo "=> Dang thiet lap CAN Bus (can0) o toc do 500kbps..."
sudo ip link set can0 down 2>/dev/null
sudo ip link set can0 up type can bitrate 500000

if [ $? -eq 0 ]; then
    echo "[OK] CAN Bus can0 da san sang."
else
    echo "[FAIL] Khong the khoi tao CAN Bus. Vui long kiem tra phan cung."
    exit 1
fi

# 2. Khởi chạy hệ thống điều hướng chính
echo "=> Dang khoi chay he thong dieu huong (main.py)..."
sudo python3 main.py
