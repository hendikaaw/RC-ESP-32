#include "MotorDriver.h"

MotorDriver::MotorDriver(uint8_t enaRight, uint8_t rPin1, uint8_t rPin2,
                         uint8_t enaLeft,  uint8_t lPin1, uint8_t lPin2)
  : _enaRight(enaRight), _rPin1(rPin1), _rPin2(rPin2),
    _enaLeft(enaLeft),   _lPin1(lPin1), _lPin2(lPin2) {}

void MotorDriver::begin() {
  pinMode(_rPin1, OUTPUT);
  pinMode(_rPin2, OUTPUT);
  pinMode(_lPin1, OUTPUT);
  pinMode(_lPin2, OUTPUT);

#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR < 3)
  ledcSetup(4, PWM_FREQ, PWM_RESOLUTION);
  ledcSetup(5, PWM_FREQ, PWM_RESOLUTION);
  ledcAttachPin(_enaRight, 4);
  ledcAttachPin(_enaLeft,  5);
#else
  ledcAttach(_enaRight, PWM_FREQ, PWM_RESOLUTION);
  ledcAttach(_enaLeft,  PWM_FREQ, PWM_RESOLUTION);
#endif

  stop();
}

void MotorDriver::drive(int16_t rightSpeed, int16_t leftSpeed) {
  rightSpeed = constrain(rightSpeed, -255, 255);
  leftSpeed  = constrain(leftSpeed,  -255, 255);

  if (rightSpeed != _lastRightSpeed) {
    setSingleMotor(_enaRight, _rPin1, _rPin2, rightSpeed);
    _lastRightSpeed = rightSpeed;
  }
  if (leftSpeed != _lastLeftSpeed) {
    setSingleMotor(_enaLeft, _lPin1, _lPin2, leftSpeed);
    _lastLeftSpeed = leftSpeed;
  }
}

void MotorDriver::stop() {
  drive(0, 0);
}

void MotorDriver::setSingleMotor(uint8_t enaPin, uint8_t pin1, uint8_t pin2, int16_t speed) {
  if (speed > 0) {
    digitalWrite(pin1, HIGH);
    digitalWrite(pin2, LOW);
  } else if (speed < 0) {
    digitalWrite(pin1, LOW);
    digitalWrite(pin2, HIGH);
  } else {
    digitalWrite(pin1, LOW);
    digitalWrite(pin2, LOW);
  }

  uint8_t duty = static_cast<uint8_t>(abs(speed));

#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR < 3)
  ledcWrite(enaPin == _enaRight ? 4 : 5, duty);
#else
  ledcWrite(enaPin, duty);
#endif
}
