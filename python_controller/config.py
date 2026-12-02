"""
Konfigurasi terpusat untuk controller Python, gamepad tester, dan simulator.
"""

# =============================================================
# KONEKSI BLUETOOTH LOW ENERGY (BLE)
# =============================================================
BT_DEVICE_NAME = "ESP32_RC_CAR"
BT_SERVICE_UUID = "7e400001-b5a3-f393-e0a9-e50e24dcca9e"
BT_COMMAND_UUID = "7e400002-b5a3-f393-e0a9-e50e24dcca9e"
SEND_INTERVAL_SEC = 0.05   # 20 Hz (50 ms)
HEARTBEAT_SEC = 0.20       # Kirim ulang maks tiap 200 ms agar failsafe ESP32 aman
MAX_RECONNECT_ATTEMPTS = 10

# =============================================================
#  KONTROL GAMEPAD (Gunakan gamepad_tester.py untuk cek nomor B0..B10 & Axis)
# =============================================================
AXIS_STEERING = 0          # Stick Kiri X (Belok kiri/kanan)
AXIS_THROTTLE = 1          # Stick Kiri Y (Maju/mundur)
INVERT_STEERING = False    # Ubah True jika belok kiri/kanan terbalik
INVERT_THROTTLE = True     # Default True karena sumbu Y stick ke atas bernilai negatif

DEADZONE = 0.12            # Abaikan gerakan stick di bawah 12%
MAX_SPEED_SCALE = 1.0      # Skala kecepatan 0.1..1.0 (misal 0.7 untuk maks 70%)

# Mapping Tombol & D-Pad
BRAKE_BUTTON = 0           # B0 (A / Cross) -> Rem darurat
# Kontrol servo continuous rotation: tahan D-Pad untuk bergerak, lepas untuk berhenti.
#   D-Pad Atas / Bawah -> Lengan capit
#   D-Pad Kiri / Kanan -> Pencapit
INVERT_DPAD_CLAW = False   # False: Kiri=Buka, Kanan=Tutup | True: dibalik
INVERT_DPAD_ARM = False    # False: Atas=Naik, Bawah=Turun | True: dibalik
SERVO_MOVE_SPEED = 60      # Kecepatan -100..100; 0 = berhenti
