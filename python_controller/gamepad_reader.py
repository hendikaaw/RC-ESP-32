import pygame
import config


class GamepadReader:
    def __init__(self, deadzone: float = config.DEADZONE):
        self.deadzone = deadzone
        self.joystick = None

    def begin(self) -> bool:
        pygame.joystick.init()
        pygame.display.init()

        if pygame.joystick.get_count() == 0:
            print("[GAMEPAD] Tidak ada stik terdeteksi. Hubungkan gamepad terlebih dahulu.")
            return False

        self.joystick = pygame.joystick.Joystick(0)
        self.joystick.init()
        print(f"[GAMEPAD] Terhubung ke: {self.joystick.get_name()}")
        print(f"[GAMEPAD] Axes: {self.joystick.get_numaxes()}, "
              f"Buttons: {self.joystick.get_numbuttons()}, "
              f"Hats: {self.joystick.get_numhats()}")
        return True

    def _apply_rescaled_deadzone(self, value: float) -> float:
        """Deadzone halus: nilai 0 di dalam deadzone, lalu diskalakan 0..1 di luar deadzone."""
        if abs(value) < self.deadzone:
            return 0.0
        sign = 1.0 if value > 0 else -1.0
        return sign * (abs(value) - self.deadzone) / (1.0 - self.deadzone)

    def read(self) -> tuple[int, int, int, int]:
        """
        Membaca input gamepad dan mengembalikan:
        (left_speed, right_speed, claw_speed, arm_speed).
        """
        pygame.event.pump()

        if self.joystick is None:
            return 0, 0, 0, 0

        num_buttons = self.joystick.get_numbuttons()
        num_axes = self.joystick.get_numaxes()
        num_hats = self.joystick.get_numhats()

        # Rem darurat
        if num_buttons > config.BRAKE_BUTTON and self.joystick.get_button(config.BRAKE_BUTTON):
            left_speed, right_speed = 0, 0
        else:
            raw_steer = self.joystick.get_axis(config.AXIS_STEERING) if num_axes > config.AXIS_STEERING else 0.0
            raw_throt = self.joystick.get_axis(config.AXIS_THROTTLE) if num_axes > config.AXIS_THROTTLE else 0.0

            if config.INVERT_STEERING:
                raw_steer = -raw_steer
            if config.INVERT_THROTTLE:
                raw_throt = -raw_throt

            steering = self._apply_rescaled_deadzone(raw_steer)
            throttle = self._apply_rescaled_deadzone(raw_throt)

            left_raw = max(-1.0, min(1.0, throttle + steering)) * config.MAX_SPEED_SCALE
            right_raw = max(-1.0, min(1.0, throttle - steering)) * config.MAX_SPEED_SCALE

            left_speed = int(left_raw * 255)
            right_speed = int(right_raw * 255)

        claw_speed = 0
        arm_speed = 0

        # Continuous-rotation servos run only while the D-Pad is held.
        if num_hats > 0:
            hat_x, hat_y = self.joystick.get_hat(0)
            if config.INVERT_DPAD_CLAW:
                hat_x = -hat_x
            if config.INVERT_DPAD_ARM:
                hat_y = -hat_y

            if hat_x:
                claw_speed = config.SERVO_MOVE_SPEED if hat_x > 0 else -config.SERVO_MOVE_SPEED
            if hat_y:
                arm_speed = config.SERVO_MOVE_SPEED if hat_y > 0 else -config.SERVO_MOVE_SPEED

        return left_speed, right_speed, claw_speed, arm_speed

    def close(self):
        pygame.quit()
