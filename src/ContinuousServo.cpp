#include "ContinuousServo.h"

ContinuousServo::ContinuousServo(uint8_t pin, uint16_t neutralPulseUs, uint16_t maxOffsetUs)
  : _pin(pin), _neutralPulseUs(neutralPulseUs), _maxOffsetUs(maxOffsetUs) {}

void ContinuousServo::begin() {
  _servo.attach(_pin, 500, 2500);
  _servo.writeMicroseconds(_neutralPulseUs);
  _currentSpeed = 0;
}

void ContinuousServo::setSpeed(int16_t speed) {
  speed = constrain(speed, -100, 100);
  if (speed != _currentSpeed) {
    const int32_t pulseOffset =
      static_cast<int32_t>(speed) * _maxOffsetUs / 100;
    _servo.writeMicroseconds(_neutralPulseUs + pulseOffset);
    _currentSpeed = speed;
  }
}
