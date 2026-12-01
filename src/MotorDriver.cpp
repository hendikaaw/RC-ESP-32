#include "MotorDriver.h"

MotorDriver::MotorDriver(uint8_t rPin1, uint8_t rPin2,
                         uint8_t lPin1, uint8_t lPin2)
  : _rPin1(rPin1), _rPin2(rPin2),
    _lPin1(lPin1), _lPin2(lPin2) {}

void MotorDriver::begin() {
#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR < 3)
  // Gunakan channel 4, 5, 6, 7 agar tidak bentrok dengan timer ESP32Servo (channel 0-3)
  ledcSetup(4, PWM_FREQ, PWM_RESOLUTION);
  ledcSetup(5, PWM_FREQ, PWM_RESOLUTION);
  ledcSetup(6, PWM_FREQ, PWM_RESOLUTION);
  ledcSetup(7, PWM_FREQ, PWM_RESOLUTION);

  ledcAttachPin(_rPin1, 4);
  ledcAttachPin(_rPin2, 5);
  ledcAttachPin(_lPin1, 6);
  ledcAttachPin(_lPin2, 7);
#else
  ledcAttach(_rPin1, PWM_FREQ, PWM_RESOLUTION);
  ledcAttach(_rPin2, PWM_FREQ, PWM_RESOLUTION);
  ledcAttach(_lPin1, PWM_FREQ, PWM_RESOLUTION);
  ledcAttach(_lPin2, PWM_FREQ, PWM_RESOLUTION);
#endif

  stop();
}

void MotorDriver::drive(int16_t rightSpeed, int16_t leftSpeed) {
  rightSpeed = constrain(rightSpeed, -255, 255);
  leftSpeed  = constrain(leftSpeed,  -255, 255);

  if (rightSpeed != _lastRightSpeed) {
    setSingleMotor(_rPin1, _rPin2, rightSpeed);
    _lastRightSpeed = rightSpeed;
  }
  if (leftSpeed != _lastLeftSpeed) {
    setSingleMotor(_lPin1, _lPin2, leftSpeed);
    _lastLeftSpeed = leftSpeed;
  }
}

void MotorDriver::stop() {
  drive(0, 0);
}

void MotorDriver::setSingleMotor(uint8_t pin1, uint8_t pin2, int16_t speed) {
  uint8_t duty1 = 0;
  uint8_t duty2 = 0;

  if (speed > 0) {
    duty1 = static_cast<uint8_t>(speed);
    duty2 = 0;
  } else if (speed < 0) {
    duty1 = 0;
    duty2 = static_cast<uint8_t>(-speed);
  }

#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR < 3)
  uint8_t ch1 = (pin1 == _rPin1) ? 4 : 6;
  uint8_t ch2 = (pin2 == _rPin2) ? 5 : 7;
  ledcWrite(ch1, duty1);
  ledcWrite(ch2, duty2);
#else
  ledcWrite(pin1, duty1);
  ledcWrite(pin2, duty2);
#endif
}