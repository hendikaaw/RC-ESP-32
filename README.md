# Robot RC ESP32 + Capit (Gamepad & Bluetooth)

Proyek robot mobil RC berbasis **ESP32-WROOM-32D** dengan **capit (servo gripper)** yang dikendalikan secara nirkabel dari PC/Laptop menggunakan **Gamepad** melalui **Bluetooth Low Energy (BLE)**. Dilengkapi juga dengan **Gamepad Tester GUI** untuk memverifikasi tombol dan analog stick sebelum mengemudikan robot.

---

## 📁 Struktur Folder

```text
Robot RC/
├── platformio.ini               # Konfigurasi PlatformIO & library ESP32Servo
├── include/
│   ├── Config.h                 # ⭐ Pusat pengaturan pin GPIO, servo, & Bluetooth
│   ├── BTReceiver.h             # Penerima & parser paket Bluetooth
│   ├── ContinuousServo.h        # Driver servo continuous rotation
│   └── MotorDriver.h            # Driver motor L298N (dengan PWM cache)
├── src/
│   ├── main.cpp                 # Loop utama non-blocking (~100 Hz)
│   ├── BTReceiver.cpp
│   ├── ContinuousServo.cpp
│   └── MotorDriver.cpp
├── python_controller/
│   ├── config.py                # ⭐ Pusat pengaturan port BT, mapping tombol, & kecepatan
│   ├── main.py                  # Program utama pengirim perintah gamepad -> ESP32
│   ├── gamepad_reader.py        # Pembaca analog & tombol gamepad (arcade drive + capit)
│   ├── bt_comm.py               # Komunikasi BLE (auto-reconnect & heartbeat)
│   ├── gamepad_tester.py        # GUI 2D untuk cek tombol, axis, trigger, & D-Pad
│   └── requirements.txt         # Dependensi Python (pygame, bleak)
└── README.md
```

---

## 🔌 Wiring Default & Cara Mengganti Pin

Seluruh definisi pin ESP32 berada terpusat di file **`include/Config.h`**.

### Pinout Default (ESP32-WROOM-32D + Driver Motor 4-Pin + Servo)

| Komponen | Input driver | GPIO ESP32 | Variabel di `include/Config.h` |
| :--- | :--- | :---: | :--- |
| **Motor Kanan** | IN1 | `25` | `RIGHT_MOTOR_PIN1` |
| **Motor Kanan** | IN2 | `26` | `RIGHT_MOTOR_PIN2` |
| **Motor Kiri** | IN3 | `32` | `LEFT_MOTOR_PIN1` |
| **Motor Kiri** | IN4 | `33` | `LEFT_MOTOR_PIN2` |
| **Servo Capit** | Signal | `19` | `GRIPPER_CLAW_PIN` |
| **Servo Arm** | Signal | `21` | `GRIPPER_ARM_PIN` |

> **Penting:** GPIO 34/35/36/39 adalah *input-only* di ESP32 — jangan dipakai untuk motor (motor di pin itu tidak akan pernah bergerak). Driver motor hanya memakai empat GPIO (IN1–IN4). Untuk L298N, biarkan jumper ENA/ENB terpasang agar enable selalu aktif; kecepatan PWM dikirim melalui pin IN. Hindari GPIO6–11 pada WROOM-32D karena dipakai flash internal. Catu motor dan servo dari suplai yang memadai, terpisah dari suplai ESP32; satukan semua GND. ESP32 yang restart saat motor/servo bergerak biasanya mengalami tegangan turun atau gangguan dari beban.

### Cara Mengganti Pin
1. Buka file `include/Config.h`.
2. Ubah angka GPIO pada konstanta yang diinginkan, misalnya memindah pin servo ke GPIO `25`:
   ```cpp
   constexpr uint8_t GRIPPER_CLAW_PIN = 13;
   ```
3. Servo continuous-rotation 360 dikendalikan sebagai motor: tahan D-Pad untuk bergerak dan lepaskan untuk berhenti. Mulai dengan tekanan singkat. Atur pulsa netral (umumnya `1500` mikrodetik) di `include/Config.h` jika servo masih berputar saat berhenti. Nama Bluetooth juga dapat diubah di file tersebut:
   ```cpp
   constexpr uint16_t CONTINUOUS_SERVO_NEUTRAL_US = 1500;
   constexpr const char* BT_DEVICE_NAME  = "ESP32_RC_CAR";
   ```
4. Upload ulang firmware ke ESP32 menggunakan PlatformIO (`pio run -t upload`).

---

## 🎮 Kontrol Gamepad & Cara Menggantinya

Seluruh pengaturan kontrol gamepad berada terpusat di file **`python_controller/config.py`**.

### Kontrol Default

| Input Gamepad | Fungsi | Variabel di `python_controller/config.py` |
| :--- | :--- | :--- |
| **Analog Kiri X** (`Axis 0`) | Belok kiri / kanan | `AXIS_STEERING = 0` |
| **Analog Kiri Y** (`Axis 1`) | Maju / mundur | `AXIS_THROTTLE = 1` |
| **Tombol A / Cross** (`B0`) | Rem darurat (stop instan) | `BRAKE_BUTTON = 0` |
| **D-Pad Kiri / Kanan** | Gerakkan servo claw; lepas untuk berhenti | `INVERT_DPAD_CLAW` |
| **D-Pad Atas / Bawah** | Gerakkan servo arm; lepas untuk berhenti | `INVERT_DPAD_ARM` |

### Cara Mengganti Mapping Tombol atau Analog
1. Jalankan **Gamepad Tester** terlebih dahulu untuk melihat nomor tombol (`B0`, `B1`, dst.) dan nomor `AXIS` pada stik Anda:
   ```bash
   cd "/home/hendika/Documents/program/Robot RC"
   source .venv/bin/activate
   python3 python_controller/gamepad_tester.py
   ```
   *(Atau jalankan `python3 python_controller/main.py --test`)*
2. Tekan tombol atau gerakkan analog yang ingin Anda gunakan, lalu catat indeks `B...` atau `AXIS ...` yang menyala.
3. Buka `python_controller/config.py` dan ubah nilainya, misalnya:
   ```python
   # Contoh: memindah rem ke tombol B1 (Circle / B) & membatasi kecepatan 75%
   BRAKE_BUTTON = 1
   MAX_SPEED_SCALE = 0.75
   SERVO_MOVE_SPEED = 60

   # Contoh: jika arah maju/mundur atau belok terbalik
   INVERT_THROTTLE = True
   INVERT_STEERING = False
   ```

---

## 🚀 Cara Menjalankan

### 1. Upload Firmware ke ESP32
Buka folder proyek di **VS Code + PlatformIO**, atau jalankan lewat terminal:
```bash
pio run -t upload
```

### 2. Sambungkan ke BLE ESP32 (`ESP32_RC_CAR`)

#### Di Linux:
1. Pastikan adapter Bluetooth aktif dan izin akses BLE tersedia.
2. Jalankan controller; program akan mencari dan menyambungkan ke `ESP32_RC_CAR`.

#### Di Windows:
1. Pastikan Bluetooth aktif.
2. Jalankan controller; program akan mencari dan menyambungkan ke `ESP32_RC_CAR` tanpa COM port.

### 3. Jalankan Controller Python
```bash
cd "/home/hendika/Documents/program/Robot RC"
source .venv/bin/activate
python3 -m pip install -r python_controller/requirements.txt

# Sambung ke nama BLE default di config.py
python3 python_controller/main.py

# Atau tentukan nama perangkat BLE:
python3 python_controller/main.py ESP32_RC_CAR
```

---

## 📡 Protokol Komunikasi BLE

Python Controller mengirim empat nilai signed 16-bit little-endian melalui characteristic BLE pada kecepatan `20 Hz` (dan *heartbeat* setiap `200 ms`):

```text
left_speed, right_speed, claw_speed, arm_speed
```
- `left_speed` / `right_speed`: `-255` s.d. `255`
- `claw_speed` / `arm_speed`: `-100` s.d. `100`; `0` menghentikan servo continuous rotation.
- Payload berukuran 8 byte; service dan characteristic UUID diatur di `include/Config.h` dan `python_controller/config.py`.
- Firmware menghentikan motor dan servo jika Bluetooth terputus atau paket tidak diterima selama `500 ms`.
