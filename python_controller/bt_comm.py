import asyncio
import struct
import time

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError

import config

_BLE_ERRORS = (BleakError, OSError, asyncio.TimeoutError, EOFError, AttributeError)


class BluetoothComm:
    MAX_RETRIES = 4
    RETRY_DELAY = 1.5
    SCAN_TIMEOUT = 8.0
    CONNECT_TIMEOUT = 15.0

    def __init__(self, device_name: str = config.BT_DEVICE_NAME):
        self.device_name = device_name
        self.conn: BleakClient | None = None
        self._last_packet: bytes = b""
        self._last_send_time: float = 0.0
        self._disconnected = asyncio.Event()

    def _on_disconnect(self, _client) -> None:
        self._disconnected.set()

    @property
    def is_connected(self) -> bool:
        return (
            self.conn is not None
            and self.conn.is_connected
            and not self._disconnected.is_set()
        )

    async def connect(self) -> bool:
        """Cari dan sambungkan ke perangkat BLE ESP32."""
        service_uuid = str(config.BT_SERVICE_UUID).lower()

        def match(candidate, advertisement) -> bool:
            name = advertisement.local_name or candidate.name
            uuids = {str(u).lower() for u in (advertisement.service_uuids or [])}
            return name == self.device_name or service_uuid in uuids

        for attempt in range(1, self.MAX_RETRIES + 1):
            client = None
            try:
                device = await BleakScanner.find_device_by_filter(
                    match, timeout=self.SCAN_TIMEOUT
                )
                if device is None:
                    raise BleakError(f"Perangkat {self.device_name} tidak ditemukan")

                self._disconnected.clear()
                client = BleakClient(
                    device,
                    disconnected_callback=self._on_disconnect,
                    timeout=self.CONNECT_TIMEOUT,
                )
                await client.connect()
                if not client.is_connected:
                    raise BleakError("Koneksi BLE gagal")

                self.conn = client
                print(f"[BLE] Terhubung ke {self.device_name}")
                self._last_packet = b""
                self._last_send_time = 0.0
                # Beri waktu ESP32 menyelesaikan negosiasi parameter koneksi
                await asyncio.sleep(0.5)
                return True
            except _BLE_ERRORS as err:
                self.conn = None
                if client is not None:
                    try:
                        await client.disconnect()
                    except _BLE_ERRORS:
                        pass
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
        if not self.is_connected:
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
        except _BLE_ERRORS as err:
            print(f"\n[BLE] Koneksi terputus: {err}")
            self._last_packet = b""
            return False

    async def reconnect(self) -> bool:
        """Tutup koneksi lama dan coba sambungkan kembali."""
        await self._safe_close()
        # Beri waktu ESP32 mendeteksi putus & mengiklankan diri lagi
        await asyncio.sleep(1.0)
        print("[BLE] Mencoba reconnect...")
        return await self.connect()

    async def close(self):
        """Kirim perintah berhenti lalu tutup koneksi BLE."""
        if self.is_connected:
            await self.send_command(0, 0, 0, 0, force=True)
            await asyncio.sleep(0.1)
        await self._safe_close()
        print("[BLE] Koneksi ditutup.")

    async def _safe_close(self):
        if self.conn is not None:
            try:
                if self.conn.is_connected:
                    await self.conn.disconnect()
            except _BLE_ERRORS as err:
                print(f"[BLE] Gagal menutup koneksi dengan bersih: {err}")
        self.conn = None
