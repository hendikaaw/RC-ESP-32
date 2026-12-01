#ifndef CONFIG_H
#define CONFIG_H

// =============================================================
//  KONFIGURASI PIN ESP32-WROOM-32D + DRIVER L298N + 2 SERVO CAPIT
//  Ubah angka GPIO di bawah ini jika ingin mengganti pin wiring.
// =============================================================

// Motor Kanan (L298N Channel A)
constexpr uint8_t ENABLE_RIGHT_MOTOR = 25;  // ENA (PWM)
constexpr uint8_t RIGHT_MOTOR_PIN1   = 26;  // IN1
constexpr uint8_t RIGHT_MOTOR_PIN2   = 27;  // IN2

// Motor Kiri (L298N Channel B)
constexpr uint8_t ENABLE_LEFT_MOTOR  = 32;  // ENB (PWM)
constexpr uint8_t LEFT_MOTOR_PIN1    = 33;  // IN3
constexpr uint8_t LEFT_MOTOR_PIN2    = 18;  // IN4

// 2 Servo Capit / Gripper (Gunakan catu daya 5V eksternal untuk kedua servo)
constexpr uint8_t GRIPPER_CLAW_PIN   = 19;  // Servo 1: Pencapit (Buka / Tutup)
constexpr uint8_t GRIPPER_ARM_PIN    = 21;  // Servo 2: Lengan Capit (Naik / Turun)

// =============================================================
//  KONFIGURASI SERVO CONTINUOUS ROTATION & BLUETOOTH LOW ENERGY (BLE)
// =============================================================
constexpr uint16_t CONTINUOUS_SERVO_NEUTRAL_US = 1500;
constexpr uint16_t CONTINUOUS_SERVO_MAX_OFFSET_US = 400;

constexpr const char* BT_DEVICE_NAME   = "ESP32_RC_CAR";
constexpr const char* BT_SERVICE_UUID  = "7e400001-b5a3-f393-e0a9-e50e24dcca9e";
constexpr const char* BT_COMMAND_UUID  = "7e400002-b5a3-f393-e0a9-e50e24dcca9e";
constexpr unsigned long FAILSAFE_TIMEOUT_MS = 500;  // Motor berhenti jika 500 ms tanpa sinyal
constexpr unsigned long LOOP_INTERVAL_MS    = 10;   // Loop ~100 Hz
constexpr unsigned long DEBUG_INTERVAL_MS   = 500;  // Interval log serial (ms)

#endif
