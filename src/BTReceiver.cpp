#include "BTReceiver.h"

#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEService.h>
#include <BLECharacteristic.h>
#include <BLEAdvertising.h>
#include <BLE2902.h>
#include <cstring>

class BTCommandCallbacks : public BLECharacteristicCallbacks {
public:
  explicit BTCommandCallbacks(BTReceiver& receiver) : _receiver(receiver) {}

  void onWrite(BLECharacteristic* characteristic) override {
    // 'auto' kompatibel baik dengan std::string (ESP32 Core v2.x) maupun String (Core v3.x)
    auto value = characteristic->getValue();
    if (value.length() > 0) {
      _receiver.enqueuePacket(
        reinterpret_cast<const uint8_t*>(value.c_str()),
        value.length()
      );
    }
  }

private:
  BTReceiver& _receiver;
};

class BTServerCallbacks : public BLEServerCallbacks {
public:
  explicit BTServerCallbacks(BTReceiver& receiver) : _receiver(receiver) {}

  void onConnect(BLEServer* server, esp_ble_gatts_cb_param_t* param) override {
    // Minta parameter koneksi yang stabil & hemat: interval 15-30 ms, tanpa latency,
    // supervision timeout 4 detik (toleran terhadap paket hilang / gangguan radio).
    server->updateConnParams(param->connect.remote_bda, 0x0C, 0x18, 0, 400);
    _receiver.setConnected(true);
  }

  void onDisconnect(BLEServer*) override {
    _receiver.setConnected(false);
    // Jangan blocking di callback BLE; advertising dinyalakan ulang dari update().
    _receiver._restartAdvertising = true;
  }

private:
  BTReceiver& _receiver;
};

bool BTReceiver::begin(const char* deviceName, unsigned long timeoutMs) {
  _timeoutMs = timeoutMs;
  _cmd = {0, 0, 0, 0, false};
  _rxQueue = xQueueCreate(1, sizeof(CommandPacket));
  if (_rxQueue == nullptr) return false;

  BLEDevice::init(deviceName);
  BLEServer* server = BLEDevice::createServer();
  if (server == nullptr) return false;
  server->setCallbacks(new BTServerCallbacks(*this));

  BLEService* service = server->createService(BT_SERVICE_UUID);
  if (service == nullptr) return false;

  BLECharacteristic* commandCharacteristic = service->createCharacteristic(
    BT_COMMAND_UUID,
    BLECharacteristic::PROPERTY_READ |
    BLECharacteristic::PROPERTY_WRITE |
    BLECharacteristic::PROPERTY_WRITE_NR
  );
  if (commandCharacteristic == nullptr) return false;

  commandCharacteristic->addDescriptor(new BLE2902());
  commandCharacteristic->setCallbacks(new BTCommandCallbacks(*this));
  service->start();

  BLEAdvertising* advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(BT_SERVICE_UUID);
  advertising->setScanResponse(true);
  advertising->setMinPreferred(0x06);
  advertising->setMaxPreferred(0x12);
  BLEDevice::startAdvertising();
  return true;
}

void BTReceiver::update() {
  // Nyalakan ulang advertising setelah koneksi putus (jika belum aktif)
  if (_restartAdvertising) {
    _restartAdvertising = false;
    BLEDevice::startAdvertising();
  }
  if (_connected && !_cmd.isConnected) {
    _lastPacketTime = millis();
  }
  _cmd.isConnected = _connected;

  if (_rxQueue == nullptr || !_cmd.isConnected) {
    _cmd.leftSpeed = 0;
    _cmd.rightSpeed = 0;
    _cmd.clawSpeed = 0;
    _cmd.armSpeed = 0;
    if (_rxQueue != nullptr) xQueueReset(_rxQueue);
    return;
  }

  CommandPacket packet;
  while (xQueueReceive(_rxQueue, &packet, 0) == pdTRUE) {
    _cmd.leftSpeed = constrain(packet.leftSpeed, -255, 255);
    _cmd.rightSpeed = constrain(packet.rightSpeed, -255, 255);
    _cmd.clawSpeed = constrain(packet.clawSpeed, -100, 100);
    _cmd.armSpeed = constrain(packet.armSpeed, -100, 100);
    _lastPacketTime = millis();
  }

  if (millis() - _lastPacketTime > _timeoutMs) {
    _cmd.leftSpeed = 0;
    _cmd.rightSpeed = 0;
    _cmd.clawSpeed = 0;
    _cmd.armSpeed = 0;
  }
}

const RobotCommand& BTReceiver::getCommand() const {
  return _cmd;
}

void BTReceiver::enqueuePacket(const uint8_t* data, size_t len) {
  if (data == nullptr || len != sizeof(CommandPacket) || _rxQueue == nullptr) return;
  CommandPacket packet;
  memcpy(&packet, data, sizeof(packet));
  xQueueOverwrite(_rxQueue, &packet);
}

void BTReceiver::setConnected(bool connected) {
  _connected = connected;
}