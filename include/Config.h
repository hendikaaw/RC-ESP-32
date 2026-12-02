#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// =============================================================
//  KONFIGURASI PIN ESP32-WROOM-32D + DRIVER MOTOR 4-PIN + 2 SERVO
//  (Pastikan jumper ENA & ENB pada L298N tetap terpasang,
//   atau gunakan driver 4-pin seperti MX1508 / L9110S)
// =============================================================

// PENTING: GPIO 34, 35, 36, 39 pada ESP32 adalah INPUT-ONLY (tidak bisa output / PWM).
// Jangan dipakai untuk driver motor. Hindari juga GPIO 6-11 (flash) dan strapping pin
// (0, 2, 5, 12, 15) untuk output motor.

// Motor Kanan (Channel A - 2 Pin)
constexpr uint8_t RIGHT_MOTOR_PIN1   = 25;  // IN1 (PWM)
constexpr uint8_t RIGHT_MOTOR_PIN2   = 26;  // IN2 (PWM)

// Motor Kiri (Channel B - 2 Pin)
constexpr uint8_t LEFT_MOTOR_PIN1    = 32;  // IN3 (PWM)
constexpr uint8_t LEFT_MOTOR_PIN2    = 33;  // IN4 (PWM)

// 2 Servo Capit / Gripper (Gunakan catu daya 5V eksternal untuk kedua servo)
constexpr uint8_t GRIPPER_CLAW_PIN   = 19;  // Servo 1: Pencapit (Buka / Tutup)
constexpr uint8_t GRIPPER_ARM_PIN    = 21;  // Servo 2: Lengan Capit (Naik / Turun)

// =============================================================
//  KONFIGURASI SERVO CONTINUOUS ROTATION & BLUETOOTH LOW ENERGY (BLE)
// =============================================================
constexpr uint16_t CONTINUOUS_SERVO_NEUTRAL_US    = 1500;
constexpr uint16_t CONTINUOUS_SERVO_MAX_OFFSET_US = 400;

constexpr const char* BT_DEVICE_NAME   = "ESP32_RC_CAR";
constexpr const char* BT_SERVICE_UUID  = "7e400001-b5a3-f393-e0a9-e50e24dcca9e";
constexpr const char* BT_COMMAND_UUID  = "7e400002-b5a3-f393-e0a9-e50e24dcca9e";
constexpr unsigned long FAILSAFE_TIMEOUT_MS = 800;  // Motor berhenti jika 800 ms tanpa sinyal (toleran jitter BLE)
constexpr unsigned long LOOP_INTERVAL_MS    = 10;   // Loop ~100 Hz
constexpr unsigned long DEBUG_INTERVAL_MS   = 500;  // Interval log serial (ms)

#endif
