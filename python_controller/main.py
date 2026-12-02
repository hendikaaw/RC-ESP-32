#!/usr/bin/env python3
"""
Robot RC Controller — menghubungkan gamepad ke ESP32 via Bluetooth Low Energy.
Servo continuous rotation bergerak selama D-Pad ditahan.

Usage:
    python3 main.py                      # Sambung ke nama BLE default
    python3 main.py ESP32_RC_CAR         # Tentukan nama perangkat BLE
    python3 main.py --test               # Buka Gamepad Tester
    python3 main.py --sim                # Buka Simulasi 3D + Gamepad Tester
"""
import asyncio
import argparse
import time

import config
from bt_comm import BluetoothComm
from gamepad_reader import GamepadReader


def parse_args():
    parser = argparse.ArgumentParser(description="Robot RC ESP32 BLE Controller")
    parser.add_argument(
        "device_name",
        nargs="?",
        default=config.BT_DEVICE_NAME,
        help="Nama perangkat BLE (default: %(default)s)",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Jalankan GUI Gamepad Tester",
    )
    parser.add_argument(
        "--sim",
        action="store_true",
        help="Jalankan Simulasi 3D Mobil RC + Gamepad Tester",
    )
    return parser.parse_args()


async def async_main():
    args = parse_args()

    if args.test:
        import gamepad_tester
        gamepad_tester.main()
        return

    if args.sim:
        import rc_simulator
        rc_simulator.main()
        return

    print(f"[MAIN] Target BLE device: {args.device_name}")

    gamepad = GamepadReader(deadzone=config.DEADZONE)
    bt = BluetoothComm(device_name=args.device_name)

    if not gamepad.begin():
        return

    if not await bt.connect():
        gamepad.close()
        return

    print("=== Kontrol BLE Aktif! ===")
    print(f"  Axis {config.AXIS_STEERING} & {config.AXIS_THROTTLE} : Gerak maju/mundur/belok")
    print("  D-Pad Atas/Bawah : Gerakkan servo arm (lepas untuk berhenti)")
    print("  D-Pad Kiri/Kanan : Gerakkan servo claw (lepas untuk berhenti)")
    print(f"  Button {config.BRAKE_BUTTON} (A/Cross) : Rem darurat")
    print("  Ctrl+C           : Keluar")

    reconnect_count = 0
    last_printed = None

    try:
        while True:
            t_start = time.monotonic()
            left_spd, right_spd, claw_speed, arm_speed = gamepad.read()

            if not await bt.send_command(left_spd, right_spd, claw_speed, arm_speed):
                reconnect_count += 1
                print(f"\n[MAIN] Koneksi hilang, reconnect ke-{reconnect_count}...")
                if await bt.reconnect():
                    reconnect_count = 0
                    print("[MAIN] Reconnect berhasil!")
                elif reconnect_count >= config.MAX_RECONNECT_ATTEMPTS:
                    print("\n[MAIN] Reconnect gagal berulang kali. Keluar.")
                    break
                else:
                    await asyncio.sleep(1.0)
                continue

            reconnect_count = 0
            state = (left_spd, right_spd, claw_speed, arm_speed)
            if state != last_printed:
                print(
                    f"\rL:{left_spd:4d} R:{right_spd:4d} "
                    f"Claw:{claw_speed:4d} Arm:{arm_speed:4d}  ",
                    end="", flush=True,
                )
                last_printed = state

            elapsed = time.monotonic() - t_start
            if elapsed < config.SEND_INTERVAL_SEC:
                await asyncio.sleep(config.SEND_INTERVAL_SEC - elapsed)

    except KeyboardInterrupt:
        print("\n[MAIN] Program dihentikan oleh pengguna.")
    finally:
        await bt.close()
        gamepad.close()


def main():
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
