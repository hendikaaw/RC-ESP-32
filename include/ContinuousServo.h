#ifndef CONTINUOUS_SERVO_H
#define CONTINUOUS_SERVO_H

#include <Arduino.h>
#include <ESP32Servo.h>

class ContinuousServo {
public:
  explicit ContinuousServo(
    uint8_t pin,
    uint16_t neutralPulseUs = 1500,
    uint16_t maxOffsetUs = 400
  );

  void begin();
  void setSpeed(int16_t speed);

private:
  Servo     _servo;
  uint8_t   _pin;
  uint16_t  _neutralPulseUs;
  uint16_t  _maxOffsetUs;
  int16_t   _currentSpeed = 0;
};

#endif
