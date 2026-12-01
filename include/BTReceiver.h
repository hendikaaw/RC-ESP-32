#ifndef BT_RECEIVER_H
#define BT_RECEIVER_H

#include <Arduino.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include "Config.h"

class BTCommandCallbacks;
class BTServerCallbacks;

struct RobotCommand {
  int16_t leftSpeed;    // -255 .. +255
  int16_t rightSpeed;   // -255 .. +255
  int16_t clawSpeed;    // -100 .. +100; 0 stops continuous servo
  int16_t armSpeed;     // -100 .. +100; 0 stops continuous servo
  bool    isConnected;
};

class BTReceiver {
public:
  bool begin(const char* deviceName, unsigned long timeoutMs = 500);
  void update();
  const RobotCommand& getCommand() const;

private:
  friend class BTCommandCallbacks;
  friend class BTServerCallbacks;

  struct CommandPacket {
    int16_t leftSpeed;
    int16_t rightSpeed;
    int16_t clawSpeed;
    int16_t armSpeed;
  };
  static_assert(sizeof(CommandPacket) == 8, "BLE command packet must be 8 bytes");

  QueueHandle_t _rxQueue = nullptr;
  volatile bool _connected = false;
  RobotCommand  _cmd = {0, 0, 0, 0, false};
  unsigned long _lastPacketTime = 0;
  unsigned long _timeoutMs      = 500;

  void enqueuePacket(const uint8_t* data, size_t len);
  void setConnected(bool connected);
};

#endif
