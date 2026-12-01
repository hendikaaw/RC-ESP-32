#include <Arduino.h>
#include "Config.h"
#include "BTReceiver.h"
#include "MotorDriver.h"
#include "ContinuousServo.h"

BTReceiver   btReceiver;
MotorDriver  motors(
  ENABLE_RIGHT_MOTOR, RIGHT_MOTOR_PIN1, RIGHT_MOTOR_PIN2,
  ENABLE_LEFT_MOTOR,  LEFT_MOTOR_PIN1,  LEFT_MOTOR_PIN2
);
ContinuousServo clawServo(
  GRIPPER_CLAW_PIN, CONTINUOUS_SERVO_NEUTRAL_US, CONTINUOUS_SERVO_MAX_OFFSET_US
);
ContinuousServo armServo(
  GRIPPER_ARM_PIN, CONTINUOUS_SERVO_NEUTRAL_US, CONTINUOUS_SERVO_MAX_OFFSET_US
);

bool          lastConnState = false;
unsigned long lastLoopTime  = 0;
unsigned long lastDebugTime = 0;

void setup() {
  Serial.begin(115200);
  Serial.println(F("\n=== RC Car ESP32 + 2-Servo Capit ==="));

  motors.begin();
  clawServo.begin();
  armServo.begin();

  if (btReceiver.begin(BT_DEVICE_NAME, FAILSAFE_TIMEOUT_MS)) {
    Serial.printf("[BT] Menunggu koneksi ke: %s\n", BT_DEVICE_NAME);
  } else {
    Serial.println(F("[BT] Gagal menginisialisasi Bluetooth!"));
  }
}

void loop() {
  unsigned long now = millis();
  if (now - lastLoopTime < LOOP_INTERVAL_MS) return;
  lastLoopTime = now;

  btReceiver.update();
  const RobotCommand& cmd = btReceiver.getCommand();

  if (cmd.isConnected != lastConnState) {
    lastConnState = cmd.isConnected;
    Serial.println(cmd.isConnected
      ? F("[BT] Python Controller terhubung!")
      : F("[BT] Koneksi putus! Motor dan servo dihentikan."));
  }

  motors.drive(cmd.rightSpeed, cmd.leftSpeed);
  clawServo.setSpeed(cmd.clawSpeed);
  armServo.setSpeed(cmd.armSpeed);

  if (now - lastDebugTime >= DEBUG_INTERVAL_MS) {
    lastDebugTime = now;
    if (cmd.isConnected) {
      Serial.printf("[DBG] L:%4d R:%4d Claw:%4d Arm:%4d\n",
                    cmd.leftSpeed, cmd.rightSpeed, cmd.clawSpeed, cmd.armSpeed);
    }
  }
}
