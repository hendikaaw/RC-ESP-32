#ifndef MOTOR_DRIVER_H
#define MOTOR_DRIVER_H

#include <Arduino.h>

class MotorDriver {
public:
  MotorDriver(uint8_t enaRight, uint8_t rPin1, uint8_t rPin2,
              uint8_t enaLeft,  uint8_t lPin1, uint8_t lPin2);

  void begin();
  void drive(int16_t rightSpeed, int16_t leftSpeed);
  void stop();

private:
  uint8_t _enaRight, _rPin1, _rPin2;
  uint8_t _enaLeft,  _lPin1, _lPin2;

  // Cache kecepatan terakhir untuk menghindari GPIO/PWM write berulang
  int16_t _lastRightSpeed = 32767;
  int16_t _lastLeftSpeed  = 32767;

  static constexpr uint32_t PWM_FREQ       = 1000;
  static constexpr uint8_t  PWM_RESOLUTION = 8;

  void setSingleMotor(uint8_t enaPin, uint8_t pin1, uint8_t pin2, int16_t speed);
};

#endif
