import asyncio
import struct
import time

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError

import config


class BluetoothComm:
    MAX_RETRIES = 3
    RETRY_DELAY = 2.0

    def __init__(self, device_name: str = config.BT_DEVICE_NAME):
        self.device_name = device_name
        self.conn: BleakClient | None = None
        self._last_packet: bytes = b""
        self._last_send_time: float = 0.0

    async def connect(self) -> bool:
        """Cari dan sambungkan ke perangkat BLE ESP32."""
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                service_uuid = str(config.BT_SERVICE_UUID).lower()
                device = await BleakScanner.find_device_by_filter(
                    lambda candidate, advertisement: (
                        (advertisement.local_name or candidate.name)
                        == self.device_name
                        or service_uuid
                        in {
                            str(uuid).lower()
                            for uuid in advertisement.service_uuids
                        }
                    ),
                    timeout=5.0,
                )

                if device is None:
                    raise BleakError(f"Perangkat {self.device_name} tidak ditemukan")

                self.conn = BleakClient(device)
                await self.conn.connect()
                if not self.conn.is_connected:
                    self.conn = None
                    raise BleakError("Koneksi BLE gagal")

                print(f"[BLE] Terhubung ke {self.device_name}")
                self._last_packet = b""
                self._last_send_time = 0.0
                return True
            except (BleakError, OSError, asyncio.TimeoutError) as err:
                self.conn = None
                print(f"[BLE] Percobaan {attempt}/{self.MAX_RETRIES} gagal: {err}")
                if attempt < self.MAX_RETRIES:
                    await asyncio.sleep(self.RETRY_DELAY)

        print(f"[BLE] Gagal terhubung ke {self.device_name}.")
        return False

    async def send_command(
        self, left_speed: int, right_speed: int, claw_speed: int, arm_speed: int,
        force: bool = False,
    ) -> bool:
        """Kirim empat nilai signed 16-bit melalui characteristic BLE."""
        if self.conn is None or not self.conn.is_connected:
            return False

        left_speed = max(-255, min(255, int(left_speed)))
        right_speed = max(-255, min(255, int(right_speed)))
        claw_speed = max(-100, min(100, int(claw_speed)))
        arm_speed = max(-100, min(100, int(arm_speed)))

        packet = struct.pack(
            "<hhhh", left_speed, right_speed, claw_speed, arm_speed
        )
        now = time.monotonic()
        if not force and packet == self._last_packet and (
            now - self._last_send_time
        ) < config.HEARTBEAT_SEC:
            return True

        try:
            await self.conn.write_gatt_char(
                config.BT_COMMAND_UUID, packet, response=False
            )
            self._last_packet = packet
            self._last_send_time = now
            return True
        except (BleakError, OSError, asyncio.TimeoutError) as err:
            print(f"\n[BLE] Koneksi terputus: {err}")
            self._last_packet = b""
            return False

    async def reconnect(self) -> bool:
        """Tutup koneksi lama dan coba sambungkan kembali."""
        await self._safe_close()
        print("[BLE] Mencoba reconnect...")
        return await self.connect()

    async def close(self):
        """Kirim perintah berhenti lalu tutup koneksi BLE."""
        if self.conn and self.conn.is_connected:
            await self.send_command(0, 0, 0, 0, force=True)
            await asyncio.sleep(0.1)
        await self._safe_close()
        print("[BLE] Koneksi ditutup.")

    async def _safe_close(self):
        if self.conn and self.conn.is_connected:
            try:
                await self.conn.disconnect()
            except (BleakError, OSError, asyncio.TimeoutError) as err:
                print(f"[BLE] Gagal menutup koneksi dengan bersih: {err}")
        self.conn = None
