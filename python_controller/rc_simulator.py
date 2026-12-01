#!/usr/bin/env python3
"""
Robot RC 3D Simulator — Fixed & Optimized
Fitur:
  • Kontrol Capit via D-Pad (Atas/Bawah).
  • UI Minimalis Modern.
  • Lintasan Lebih Panjang & Luas.
"""
import math
import os
import sys
import time
from typing import List, Tuple, Dict, Any, Optional

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

try:
    import config
except ImportError:
    config = None

# ══════════════════════════════════════════════════════════════
#  HELPER: SAFE CONFIG LOADING
# ══════════════════════════════════════════════════════════════
def get_cfg(name: str, default: Any) -> Any:
    return getattr(config, name, default) if config else default

# ══════════════════════════════════════════════════════════════
#  PALETTE — Clean & Professional
# ══════════════════════════════════════════════════════════════
BG_COLOR         = (240, 243, 248)
INK_PRIMARY      = (28, 36, 50)
INK_SECONDARY    = (82, 94, 114)
INK_MUTED        = (136, 146, 164)
ACCENT           = (64, 116, 178)     # Steel blue
SAGE             = (66, 154, 110)     # Sage green
AMBER_MUTED      = (186, 136, 58)     
PANEL_BG         = (28, 36, 50, 240)  # Semi-transparent dark for UI
WHITE            = (255, 255, 255)

SKY_TOP          = (220, 228, 240)
SKY_HORIZON      = (240, 244, 250)
GROUND_BASE      = (230, 235, 242)
GROUND_GRID      = (216, 222, 232)
TRACK_ASPHALT    = (74, 82, 94)
TRACK_SHOULDER   = (204, 210, 222)
TRACK_LINE_WHITE = (238, 241, 246)
DROP_ZONE_COL    = (214, 234, 222)
DROP_ZONE_BORDER = (96, 156, 124)

CHASSIS_LOWER    = (236, 240, 246)
CHASSIS_UPPER    = (214, 220, 232)
BUMPER_COL       = (68, 78, 96)
BATTERY_COL      = (72, 114, 164)
L298N_COL        = (168, 76, 76)
ESP_COL          = (44, 52, 66)
TIRE_COL         = (38, 42, 50)
RIM_COL          = (176, 184, 198)
GRIP_BASE_COL    = (84, 94, 112)
GRIP_JAW_COL     = (64, 116, 178)
GRIP_PAD_COL     = (44, 52, 66)

CONE_COL         = (196, 128, 66)
CONE_BASE_COL    = (68, 74, 86)
BARRIER_COL      = (102, 112, 128)
BARRIER_STRIPE   = (196, 152, 62)
PILLAR_COL       = (132, 142, 158)
GATE_COL         = (62, 72, 88)

# ══════════════════════════════════════════════════════════════
#  CONFIGURATION & CONSTANTS
# ══════════════════════════════════════════════════════════════
DEADZONE         = get_cfg("DEADZONE", 0.12)
GRIP_OPEN_ANG    = get_cfg("GRIPPER_OPEN_ANGLE", 90)
GRIP_CLOSE_ANG   = get_cfg("GRIPPER_CLOSE_ANGLE", 10)
GRIP_STEP        = get_cfg("GRIPPER_STEP", 5)
SPEED_SCALE      = get_cfg("MAX_SPEED_SCALE", 1.0)

AXIS_STEER       = get_cfg("AXIS_STEERING", 0)
AXIS_THROT       = get_cfg("AXIS_THROTTLE", 1)
INV_STEER        = get_cfg("INVERT_STEERING", False)
INV_THROT        = get_cfg("INVERT_THROTTLE", True)
BTN_BRAKE        = get_cfg("BRAKE_BUTTON", 0)

FPS              = 60
WIN_W, WIN_H     = 1280, 740

LIGHT_DIR = (0.38, -0.52, 0.76)
_l_len = math.sqrt(sum(c * c for c in LIGHT_DIR))
LIGHT_DIR = tuple(c / _l_len for c in LIGHT_DIR)

# ══════════════════════════════════════════════════════════════
#  UI HELPERS
# ══════════════════════════════════════════════════════════════
def rounded_rect(surf: pygame.Surface, color, rect: pygame.Rect, radius: int, width: int = 0):
    pygame.draw.rect(surf, color, rect, width, border_radius=max(1, int(radius)))

def draw_centered_text(surf: pygame.Surface, font, text: str, color, center):
    txt = font.render(text, True, color)
    surf.blit(txt, txt.get_rect(center=center))

# ══════════════════════════════════════════════════════════════
#  TRACK & OBSTACLES GEOMETRY (SKALA LEBIH BESAR)
# ══════════════════════════════════════════════════════════════
def build_track_centerline(num_pts: int = 96) -> List[Tuple[float, float]]:
    pts = []
    for i in range(num_pts):
        t = (2.0 * math.pi * i) / num_pts
        # Diperbesar agar lintasan lebih panjang dan lebar
        x = 550.0 * math.cos(t) + 80.0 * math.sin(2.0 * t)
        y = 400.0 * math.sin(t)
        pts.append((x, y))
    return pts

TRACK_CENTERLINE = build_track_centerline(96)
TRACK_WIDTH = 160.0  # Diperlebar sesuai skala

def build_track_and_obstacles():
    n = len(TRACK_CENTERLINE)
    left_edge, right_edge = [], []
    left_shoulder, right_shoulder = [], []
    cones = []
    obstacles = []

    hw = TRACK_WIDTH * 0.5
    sw = hw + 12.0

    for i in range(n):
        p_prev = TRACK_CENTERLINE[(i - 1) % n]
        p_curr = TRACK_CENTERLINE[i]
        p_next = TRACK_CENTERLINE[(i + 1) % n]

        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        tl = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / tl, tx / tl
        seg_yaw = math.atan2(tx, ty)

        left_edge.append((p_curr[0] + nx * hw, p_curr[1] + ny * hw))
        right_edge.append((p_curr[0] - nx * hw, p_curr[1] - ny * hw))
        left_shoulder.append((p_curr[0] + nx * sw, p_curr[1] + ny * sw))
        right_shoulder.append((p_curr[0] - nx * sw, p_curr[1] - ny * sw))

        if i % 8 == 0:
            cones.append((p_curr[0] + nx * (sw + 15), p_curr[1] + ny * (sw + 15)))
            cones.append((p_curr[0] - nx * (sw + 15), p_curr[1] - ny * (sw + 15)))

        # Barrier slalom
        if i in (8, 32, 56):
            side = 1 if i != 32 else -1
            ox = p_curr[0] + nx * (side * 32.0)
            oy = p_curr[1] + ny * (side * 32.0)
            obstacles.append({
                "x": ox, "y": oy, "sx": 48.0, "sy": 16.0, "sz": 20.0,
                "yaw": seg_yaw, "radius": 26.0, "kind": "barrier",
            })

        # Pilar rintangan
        if i in (19, 44, 63):
            side = -1 if i == 19 else 1
            ox = p_curr[0] + nx * (side * 36.0)
            oy = p_curr[1] + ny * (side * 36.0)
            obstacles.append({
                "x": ox, "y": oy, "sx": 26.0, "sy": 26.0, "sz": 36.0,
                "yaw": seg_yaw, "radius": 20.0, "kind": "pillar",
            })

    return left_edge, right_edge, left_shoulder, right_shoulder, cones, obstacles

TRACK_L, TRACK_R, TRACK_SL, TRACK_SR, TRACK_CONES, TRACK_OBSTACLES = build_track_and_obstacles()

# ══════════════════════════════════════════════════════════════
#  3D VECTOR MATH & MESH BUILDERS
# ══════════════════════════════════════════════════════════════
def v_sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def v_cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def v_dot(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def v_norm(a):
    l = math.sqrt(a[0]**2 + a[1]**2 + a[2]**2)
    return (a[0]/l, a[1]/l, a[2]/l) if l > 1e-6 else (0.0, 0.0, 1.0)

def shade_color(rgb, intensity):
    return (max(0, min(255, int(rgb[0]*intensity))), max(0, min(255, int(rgb[1]*intensity))), max(0, min(255, int(rgb[2]*intensity))))

def transform_points(local_pts, rx, ry, rz, yaw, pivot=(0.0, 0.0, 0.0), local_yaw=0.0):
    cl, sl = math.cos(local_yaw), math.sin(local_yaw)
    cy, sy = math.cos(yaw), math.sin(yaw)
    px, py, pz = pivot
    out = []
    for vx, vy, vz in local_pts:
        lx = vx * cl + vy * sl + px
        ly = -vx * sl + vy * cl + py
        lz = vz + pz
        wx = lx * cy + ly * sy + rx
        wy = -lx * sy + ly * cy + ry
        out.append((wx, wy, lz + rz))
    return out

def make_box(rx, ry, rz, sx, sy, sz, yaw, color, pivot=(0.0, 0.0, 0.0), local_yaw=0.0, local_center=(0.0, 0.0, 0.0)):
    hx, hy, hz = sx*0.5, sy*0.5, sz*0.5
    cx, cy, cz = local_center
    verts = [(cx-hx, cy-hy, cz-hz), (cx+hx, cy-hy, cz-hz), (cx+hx, cy+hy, cz-hz), (cx-hx, cy+hy, cz-hz),
             (cx-hx, cy-hy, cz+hz), (cx+hx, cy-hy, cz+hz), (cx+hx, cy+hy, cz+hz), (cx-hx, cy+hy, cz+hz)]
    w = transform_points(verts, rx, ry, rz, yaw, pivot, local_yaw)
    quads = [(4,5,6,7), (0,3,2,1), (0,1,5,4), (2,3,7,6), (1,2,6,5), (3,0,4,7)]
    return [([w[i] for i in q], color, True) for q in quads]

def make_wheel_3d(rx, ry, rz, radius, width, yaw, pivot, spin_angle):
    sides = 8
    hw = width * 0.5
    ring_l, ring_r = [], []
    for i in range(sides):
        a = spin_angle + (2.0 * math.pi * i) / sides
        py, pz = math.cos(a) * radius, math.sin(a) * radius
        ring_l.append((-hw, py, pz))
        ring_r.append(( hw, py, pz))
    wl, wr = transform_points(ring_l, rx, ry, rz, yaw, pivot), transform_points(ring_r, rx, ry, rz, yaw, pivot)
    faces = []
    for i in range(sides):
        ni = (i + 1) % sides
        col = TIRE_COL if i % 2 == 0 else shade_color(TIRE_COL, 1.16)
        faces.append(([wl[i], wl[ni], wr[ni], wr[i]], col, True))
    faces.append((list(reversed(wl)), RIM_COL, True))
    faces.append((list(wr), RIM_COL, True))
    return faces

# ══════════════════════════════════════════════════════════════
#  TRUE LOOK-AT 3D CAMERA
# ══════════════════════════════════════════════════════════════
class Camera3D:
    def __init__(self):
        self.mode, self.yaw, self.pitch = "CHASE", 0.0, 0.28
        self.distance, self.yaw_offset = 280.0, 0.0
        self.target = [0.0, 0.0, 24.0]
        self._eye, self._right, self._up, self._fwd = (0.0, -280.0, 80.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)

    def set_mode(self, mode: str, robot_yaw: float):
        self.mode, self.yaw_offset = mode, 0.0
        if mode == "CHASE": self.yaw, self.pitch, self.distance = robot_yaw, 0.28, 280.0
        elif mode == "ISO": self.yaw, self.pitch, self.distance = robot_yaw + 0.65, 0.56, 450.0
        elif mode == "TOP": self.yaw, self.pitch, self.distance = robot_yaw, 1.28, 700.0

    def update(self, dt: float, rx: float, ry: float, ryaw: float):
        lerp = min(1.0, dt * 7.0)
        if self.mode == "CHASE":
            tx, ty = rx + math.sin(ryaw)*45.0, ry + math.cos(ryaw)*45.0
            self.target[0] += (tx - self.target[0]) * lerp
            self.target[1] += (ty - self.target[1]) * lerp
            self.target[2] += (24.0 - self.target[2]) * lerp
            diff = ((ryaw + self.yaw_offset - self.yaw + math.pi) % (2.0 * math.pi)) - math.pi
            self.yaw += diff * min(1.0, dt * 6.5)
        else:
            self.target[0] += (rx - self.target[0]) * lerp
            self.target[1] += (ry - self.target[1]) * lerp
            self.target[2] += (20.0 - self.target[2]) * lerp

        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        fwd_x, fwd_y = math.sin(self.yaw), math.cos(self.yaw)
        horiz_dist = self.distance * cp
        self._eye = (self.target[0] - fwd_x*horiz_dist, self.target[1] - fwd_y*horiz_dist, self.target[2] + self.distance*sp)
        self._fwd = v_norm(v_sub(tuple(self.target), self._eye))
        self._right = v_norm(v_cross(self._fwd, (0.0, 0.0, 1.0)))
        self._up = v_norm(v_cross(self._right, self._fwd))

    def project(self, pt, viewport: pygame.Rect):
        rel = v_sub(pt, self._eye)
        z_cam = v_dot(rel, self._fwd)
        if z_cam < 15.0: return None
        x_cam, y_cam = v_dot(rel, self._right), v_dot(rel, self._up)
        return (viewport.centerx + (x_cam * 640.0) / z_cam, viewport.centery - (y_cam * 640.0) / z_cam, z_cam)

# ══════════════════════════════════════════════════════════════
#  ROBOT RC PHYSICS
# ══════════════════════════════════════════════════════════════
class RobotSim:
    ARENA_HALF = 800.0
    DROP_ZONE = (550.0, 0.0, 60.0)

    def __init__(self):
        self.x = self.y = self.yaw = self.wheel_phase_l = self.wheel_phase_r = 0.0
        self.gripper_angle = float(GRIP_OPEN_ANG)
        self.left_pwm = self.right_pwm = 0
        self.cargos = []
        self.reset()

    def reset(self):
        p0, p1 = TRACK_CENTERLINE[72], TRACK_CENTERLINE[73]
        self.x, self.y = p0[0], p0[1]
        self.yaw = math.atan2(p1[0] - p0[0], p1[1] - p0[1])
        self.wheel_phase_l = self.wheel_phase_r = 0.0
        self.gripper_angle = float(GRIP_OPEN_ANG)
        self.left_pwm = self.right_pwm = 0
        c1, c2 = TRACK_CENTERLINE[78], TRACK_CENTERLINE[86]
        self.cargos = [
            {"x": c1[0], "y": c1[1], "yaw": 0.2, "held": False, "col": AMBER_MUTED},
            {"x": c2[0], "y": c2[1], "yaw": -0.3, "held": False, "col": ACCENT},
        ]

    def holding_count(self) -> int: return sum(1 for c in self.cargos if c["held"])

    def update(self, dt: float, left_pwm: int, right_pwm: int, target_grip: float):
        self.left_pwm, self.right_pwm = left_pwm, right_pwm
        max_ws = 220.0
        vl, vr = (left_pwm / 255.0) * max_ws, (right_pwm / 255.0) * max_ws
        v, omega = (vl + vr) * 0.5, (vl - vr) / 56.0
        
        self.yaw += omega * dt
        self.x += math.sin(self.yaw) * v * dt
        self.y += math.cos(self.yaw) * v * dt

        for ob in TRACK_OBSTACLES:
            dx, dy = self.x - ob["x"], self.y - ob["y"]
            dist = math.hypot(dx, dy)
            min_d = 28.0 + ob["radius"]
            if 1e-4 < dist < min_d:
                push = (min_d - dist) + 1.5
                self.x += (dx / dist) * push
                self.y += (dy / dist) * push

        limit = self.ARENA_HALF - 60.0
        self.x, self.y = max(-limit, min(limit, self.x)), max(-limit, min(limit, self.y))
        self.wheel_phase_l += (vl / 11.0) * dt
        self.wheel_phase_r += (vr / 11.0) * dt
        
        self.gripper_angle += (target_grip - self.gripper_angle) * min(1.0, dt * 16.0)

        gx = self.x + math.sin(self.yaw) * 65.0
        gy = self.y + math.cos(self.yaw) * 65.0
        is_closing = self.gripper_angle <= (GRIP_OPEN_ANG + GRIP_CLOSE_ANG) * 0.55

        for c in self.cargos:
            if c["held"]:
                if is_closing: c["x"], c["y"], c["yaw"] = gx, gy, self.yaw
                else: c["held"] = False
            else:
                dist = math.hypot(c["x"] - gx, c["y"] - gy)
                if is_closing and dist < 32.0: c["held"] = True
                elif dist < 26.0:
                    ang = math.atan2(c["y"] - gy, c["x"] - gx)
                    c["x"] += math.cos(ang) * (26.0 - dist) * 0.65
                    c["y"] += math.sin(ang) * (26.0 - dist) * 0.65
                c["x"], c["y"] = max(-limit, min(limit, c["x"])), max(-limit, min(limit, c["y"]))

def is_grip_closed(angle: float) -> bool:
    return angle <= (GRIP_OPEN_ANG + GRIP_CLOSE_ANG) * 0.55

# ══════════════════════════════════════════════════════════════
#  RENDERING
# ══════════════════════════════════════════════════════════════
def draw_sky_and_ground(surf: pygame.Surface, rect: pygame.Rect, cam: Camera3D):
    horizon_pt = cam.project((cam.target[0] + math.sin(cam.yaw)*4000.0, cam.target[1] + math.cos(cam.yaw)*4000.0, 0.0), rect)
    hy = max(rect.top, min(rect.bottom, int(horizon_pt[1]) if horizon_pt else rect.top + int(rect.h * 0.25)))
    if hy > rect.top:
        pygame.draw.rect(surf, SKY_TOP, (rect.x, rect.y, rect.w, hy - rect.y))
        pygame.draw.rect(surf, SKY_HORIZON, (rect.x, hy - min(48, hy-rect.top), rect.w, min(48, hy-rect.top)))
    if hy < rect.bottom:
        pygame.draw.rect(surf, GROUND_BASE, (rect.x, hy, rect.w, rect.bottom - hy))

def render_3d_scene(surf: pygame.Surface, rect: pygame.Rect, cam: Camera3D, robot: RobotSim, fonts: Dict):
    rounded_rect(surf, SKY_TOP, rect, 12)
    old_clip = surf.get_clip()
    surf.set_clip(rect)
    draw_sky_and_ground(surf, rect, cam)

    lim, step = int(robot.ARENA_HALF), 100
    for g in range(-lim, lim + 1, step):
        for p1, p2 in [(cam.project((g, -lim, 0.0), rect), cam.project((g, lim, 0.0), rect)),
                       (cam.project((-lim, g, 0.0), rect), cam.project((lim, g, 0.0), rect))]:
            if p1 and p2: pygame.draw.line(surf, GROUND_GRID, (p1[0], p1[1]), (p2[0], p2[1]), 1)

    n = len(TRACK_CENTERLINE)
    for i in range(n):
        ni = (i + 1) % n
        for q, col, z in [([TRACK_SL[i], TRACK_SL[ni], TRACK_SR[ni], TRACK_SR[i]], TRACK_SHOULDER, 0.1),
                          ([TRACK_L[i], TRACK_L[ni], TRACK_R[ni], TRACK_R[i]], TRACK_ASPHALT, 0.2)]:
            pts = [cam.project((pt[0], pt[1], z), rect) for pt in q]
            if all(pts): pygame.draw.polygon(surf, col, [(p[0], p[1]) for p in pts])
        
        for l1, col in [(TRACK_L, TRACK_LINE_WHITE), (TRACK_R, TRACK_LINE_WHITE)]:
            p1, p2 = cam.project((l1[i][0], l1[i][1], 0.3), rect), cam.project((l1[ni][0], l1[ni][1], 0.3), rect)
            if p1 and p2: pygame.draw.line(surf, col, (p1[0], p1[1]), (p2[0], p2[1]), 2)

    sf_idx, sf_n = 72, 73
    psf = [cam.project((TRACK_L[sf_idx][0], TRACK_L[sf_idx][1], 0.4), rect), cam.project((TRACK_L[sf_n][0], TRACK_L[sf_n][1], 0.4), rect),
           cam.project((TRACK_R[sf_n][0], TRACK_R[sf_n][1], 0.4), rect), cam.project((TRACK_R[sf_idx][0], TRACK_R[sf_idx][1], 0.4), rect)]
    if all(psf): pygame.draw.polygon(surf, TRACK_LINE_WHITE, [(p[0], p[1]) for p in psf])

    dx, dy, dr = robot.DROP_ZONE
    dz_pts = [(dx-dr, dy-dr, 0.35), (dx+dr, dy-dr, 0.35), (dx+dr, dy+dr, 0.35), (dx-dr, dy+dr, 0.35)]
    proj_dz = [cam.project(pt, rect) for pt in dz_pts]
    if all(proj_dz):
        pts2 = [(p[0], p[1]) for p in proj_dz]
        pygame.draw.polygon(surf, DROP_ZONE_COL, pts2)
        pygame.draw.lines(surf, DROP_ZONE_BORDER, True, pts2, 3)
        p_lbl = cam.project((dx, dy, 2.0), rect)
        if p_lbl: draw_centered_text(surf, fonts["mono_xs"], "DROP ZONE", SAGE, (p_lbl[0], p_lbl[1]))

    faces = []
    for cx, cy in TRACK_CONES:
        if math.hypot(cx - robot.x, cy - robot.y) < 800.0:
            faces += make_box(cx, cy, 2.0, 14, 14, 5, 0.0, CONE_BASE_COL)
            faces += make_box(cx, cy, 12.0, 8, 8, 14, 0.0, CONE_COL)

    for ob in TRACK_OBSTACLES:
        if math.hypot(ob["x"] - robot.x, ob["y"] - robot.y) < 850.0:
            if ob["kind"] == "barrier":
                faces += make_box(ob["x"], ob["y"], ob["sz"]*0.5, ob["sx"], ob["sy"], ob["sz"], ob["yaw"], BARRIER_COL)
                faces += make_box(ob["x"], ob["y"], ob["sz"]+2.0, ob["sx"]*0.9, ob["sy"]*0.9, 4.0, ob["yaw"], BARRIER_STRIPE)
            else:
                faces += make_box(ob["x"], ob["y"], 4.0, ob["sx"]+8, ob["sy"]+8, 8.0, ob["yaw"], CONE_BASE_COL)
                faces += make_box(ob["x"], ob["y"], ob["sz"]*0.5+5.0, ob["sx"], ob["sy"], ob["sz"], ob["yaw"], PILLAR_COL)

    gp, gp_next = TRACK_CENTERLINE[sf_idx], TRACK_CENTERLINE[sf_n]
    g_yaw = math.atan2(gp_next[0] - gp[0], gp_next[1] - gp[1])
    if math.hypot(gp[0] - robot.x, gp[1] - robot.y) < 900.0:
        faces += make_box(gp[0], gp[1], 42.0, 10, 10, 84, g_yaw, GATE_COL, pivot=(-84, 0, 0))
        faces += make_box(gp[0], gp[1], 42.0, 10, 10, 84, g_yaw, GATE_COL, pivot=( 84, 0, 0))
        faces += make_box(gp[0], gp[1], 86.0, 178, 12, 12, g_yaw, ACCENT)

    for c in robot.cargos:
        faces += make_box(c["x"], c["y"], 18.0 if c["held"] else 12.0, 22, 22, 22, c["yaw"], c["col"])

    rx, ry, ryaw = robot.x, robot.y, robot.yaw
    faces += make_box(rx, ry, 14.0, 56, 84, 9, ryaw, CHASSIS_LOWER)
    faces += make_box(rx, ry, 22.0, 48, 64, 8, ryaw, CHASSIS_UPPER, pivot=(0, -6, 0))
    faces += make_box(rx, ry, 14.0, 58, 6, 10, ryaw, BUMPER_COL, pivot=(0, -42, 0))
    faces += make_box(rx, ry, 28.0, 28, 20, 7, ryaw, BATTERY_COL, pivot=(0, -22, 0))
    faces += make_box(rx, ry, 28.0, 22, 18, 7, ryaw, L298N_COL, pivot=(-9, 4, 0))
    faces += make_box(rx, ry, 28.0, 18, 28, 6, ryaw, ESP_COL, pivot=(11, 6, 0))

    faces += make_wheel_3d(rx, ry, 14.0, 14.0, 10.0, ryaw, (-34.0, 24, 0), robot.wheel_phase_l)
    faces += make_wheel_3d(rx, ry, 14.0, 14.0, 10.0, ryaw, (-34.0, -24, 0), robot.wheel_phase_l)
    faces += make_wheel_3d(rx, ry, 14.0, 14.0, 10.0, ryaw, ( 34.0, 24, 0), robot.wheel_phase_r)
    faces += make_wheel_3d(rx, ry, 14.0, 14.0, 10.0, ryaw, ( 34.0, -24, 0), robot.wheel_phase_r)

    faces += make_box(rx, ry, 14.0, 32, 12, 8, ryaw, GRIP_BASE_COL, pivot=(0, 44, 0))
    span = max(1.0, float(GRIP_OPEN_ANG - GRIP_CLOSE_ANG))
    open_ratio = max(0.0, min(1.0, (robot.gripper_angle - GRIP_CLOSE_ANG) / span))
    hinge_ang = 0.04 + open_ratio * 0.58
    arm_len = 22.0

    l_tip_x, l_tip_y = -13.0 + math.sin(-hinge_ang)*arm_len, 46.0 + math.cos(-hinge_ang)*arm_len
    faces += make_box(rx, ry, 14.0, 5.5, arm_len, 7.0, ryaw, GRIP_JAW_COL, pivot=(-13.0, 46.0, 0), local_yaw=-hinge_ang, local_center=(0, arm_len*0.5, 0))
    faces += make_box(rx, ry, 14.0, 5.0, 12.0, 7.0, ryaw, GRIP_PAD_COL, pivot=(l_tip_x, l_tip_y, 0), local_yaw=-hinge_ang+0.65, local_center=(0, 5.5, 0))

    r_tip_x, r_tip_y = 13.0 + math.sin(hinge_ang)*arm_len, 46.0 + math.cos(hinge_ang)*arm_len
    faces += make_box(rx, ry, 14.0, 5.5, arm_len, 7.0, ryaw, GRIP_JAW_COL, pivot=(13.0, 46.0, 0), local_yaw=hinge_ang, local_center=(0, arm_len*0.5, 0))
    faces += make_box(rx, ry, 14.0, 5.0, 12.0, 7.0, ryaw, GRIP_PAD_COL, pivot=(r_tip_x, r_tip_y, 0), local_yaw=hinge_ang-0.65, local_center=(0, 5.5, 0))

    eye = cam._eye
    render_list = []
    for verts3d, base_col, cull in faces:
        e1, e2 = v_sub(verts3d[1], verts3d[0]), v_sub(verts3d[2], verts3d[0])
        normal = v_norm(v_cross(e1, e2))
        if cull and v_dot(normal, v_sub(eye, verts3d[0])) <= 0.0: continue
        
        ndotl = max(0.0, v_dot(normal, LIGHT_DIR))
        lit_col = shade_color(base_col, 0.58 + 0.44 * ndotl)
        
        pts2d, depth_sum, valid = [], 0.0, True
        for v in verts3d:
            pr = cam.project(v, rect)
            if pr is None: valid = False; break
            pts2d.append((pr[0], pr[1])); depth_sum += pr[2]
        if valid: render_list.append((depth_sum / len(verts3d), pts2d, lit_col))

    render_list.sort(key=lambda item: item[0], reverse=True)
    for _, pts2d, col in render_list:
        pygame.draw.polygon(surf, col, pts2d)
        pygame.draw.polygon(surf, shade_color(col, 0.86), pts2d, 1)

    # Minimalist HUD Overlay
    grip_state = "HOLDING" if robot.holding_count() > 0 else ("CLOSED" if is_grip_closed(robot.gripper_angle) else "OPEN")
    hud_text = f"POS: ({robot.x:+.0f}, {robot.y:+.0f})  |  GRIP: {robot.gripper_angle:.0f}° ({grip_state})  |  [1] Chase  [2] Iso  [3] Top  |  Scroll: Zoom"
    txt = fonts["mono_xs"].render(hud_text, True, INK_PRIMARY)
    
    hud_rect = pygame.Rect(rect.x + 14, rect.bottom - 36, txt.get_width() + 16, 24)
    rounded_rect(surf, WHITE, hud_rect, 6)
    surf.blit(txt, (hud_rect.x + 8, hud_rect.y + 4))
    
    surf.set_clip(old_clip)
    rounded_rect(surf, (180, 190, 206), rect, 12, 2)

# ══════════════════════════════════════════════════════════════
#  GAMEPAD & UI PANELS
# ══════════════════════════════════════════════════════════════
def detect_profile(joy_name: str, num_axes: int, num_btns: int) -> str:
    name_l = joy_name.lower()
    if sys.platform.startswith("linux") and ("xbox" in name_l or "360" in name_l or (num_axes == 6 and num_btns == 11)): return "xbox_linux"
    if "xbox" in name_l or "360" in name_l: return "xbox_std"
    return "standard"

def extract_gamepad_state(axes: List, btns: List, hats: List, profile: str) -> Dict:
    n_ax, n_bt = len(axes), len(btns)
    ax = lambda i, d=0.0: axes[i] if i < n_ax else d
    bt = lambda i: bool(btns[i]) if i < n_bt else False

    if profile == "xbox_linux":
        lx, ly, rx, ry = ax(0), ax(1), ax(3), ax(4)
        lt = max(0.0, min(1.0, (ax(2, -1.0) + 1.0) / 2.0))
        rt = max(0.0, min(1.0, (ax(5, -1.0) + 1.0) / 2.0))
    else:
        lx, ly, rx, ry = ax(0), ax(1), ax(2), ax(3)
        lt = max(0.0, min(1.0, (ax(4, -1.0) + 1.0) / 2.0)) if n_ax > 4 else (1.0 if bt(6) else 0.0)
        rt = max(0.0, min(1.0, (ax(5, -1.0) + 1.0) / 2.0)) if n_ax > 5 else (1.0 if bt(7) else 0.0)
    
    # Handle HAT safely
    hx, hy = 0, 0
    if hats:
        hat_val = hats[0]
        if isinstance(hat_val, tuple) and len(hat_val) >= 2:
            hx, hy = hat_val[0], hat_val[1]
            
    return {"lx": lx, "ly": ly, "rx": rx, "ry": ry, "lt": lt, "rt": rt, "hx": hx, "hy": hy}

def apply_rescaled_deadzone(val: float) -> float:
    if abs(val) < DEADZONE: return 0.0
    sign = 1.0 if val > 0 else -1.0
    return sign * (abs(val) - DEADZONE) / (1.0 - DEADZONE)

def draw_minimal_panel(surf: pygame.Surface, card: pygame.Rect, state: Dict, robot: RobotSim, connected: bool, profile: str, fonts: Dict):
    # Buat surface semi-transparan untuk efek modern
    panel_surf = pygame.Surface((card.w, card.h), pygame.SRCALPHA)
    rounded_rect(panel_surf, PANEL_BG, pygame.Rect(0, 0, card.w, card.h), 12)
    
    px, py, pw = 20, 20, card.w - 40
    
    # 1. Status Koneksi
    status_color = SAGE if connected else AMBER_MUTED
    status_text = f"{profile.upper()} CONNECTED" if connected else "KEYBOARD MODE"
    surf_status = fonts["mono_sm"].render(status_text, True, status_color)
    panel_surf.blit(surf_status, (px, py))
    pygame.draw.circle(panel_surf, status_color, (px - 12, py + 8), 5)
    py += 30

    # 2. Telemetri Sederhana
    panel_surf.blit(fonts["section"].render("TELEMETRI", True, INK_MUTED), (px, py))
    py += 22
    
    speed = abs(robot.left_pwm + robot.right_pwm) // 2
    speed_pct = int((speed / 255) * 100)
    
    infos = [
        ("Kecepatan", f"{speed_pct}%", SAGE if speed > 0 else INK_MUTED),
        ("Capit", f"{robot.gripper_angle:.0f}°", ACCENT),
        ("Kargo", f"{robot.holding_count()}/2", AMBER_MUTED if robot.holding_count()>0 else INK_MUTED)
    ]
    
    for label, val, col in infos:
        panel_surf.blit(fonts["mono_xs"].render(label, True, INK_SECONDARY), (px, py))
        panel_surf.blit(fonts["mono_sm"].render(val, True, col), (px + pw - 40, py - 2))
        
        # Bar indikator simpel
        bar_rect = pygame.Rect(px, py + 16, pw, 6)
        rounded_rect(panel_surf, (255,255,255,30), bar_rect, 3)
        if label == "Kecepatan" and speed_pct > 0:
            w_bar = int((speed_pct / 100) * pw)
            rounded_rect(panel_surf, col, (px, py + 16, w_bar, 6), 3)
        elif label == "Capit":
            grip_pct = 100 - int(((robot.gripper_angle - GRIP_CLOSE_ANG) / (GRIP_OPEN_ANG - GRIP_CLOSE_ANG)) * 100)
            w_bar = int((grip_pct / 100) * pw)
            rounded_rect(panel_surf, col, (px, py + 16, w_bar, 6), 3)
        py += 32

    py += 10
    pygame.draw.line(panel_surf, (255,255,255,40), (px, py), (px + pw, py), 1)
    py += 20

    # 3. Panduan Kontrol (Simpel & Jelas)
    panel_surf.blit(fonts["section"].render("KONTROL", True, INK_MUTED), (px, py))
    py += 22
    
    controls = [
        ("Gerak", "Stick Kiri / WASD"),
        ("Rem", "Tombol A / Space"),
        ("Capit Buka", "D-Pad Atas / Q"),
        ("Capit Tutup", "D-Pad Bawah / E"),
        ("Kamera", "1, 2, 3 / Drag Mouse")
    ]
    
    for lbl, desc in controls:
        # Highlight jika sedang aktif (untuk D-pad)
        is_active = False
        if lbl == "Capit Buka" and (state["hy"] == 1): is_active = True
        if lbl == "Capit Tutup" and (state["hy"] == -1): is_active = True
        
        col = ACCENT if is_active else INK_SECONDARY
        surf_lbl = fonts["mono_xs"].render(lbl, True, col)
        surf_desc = fonts["mono_xs"].render(desc, True, WHITE if is_active else INK_SECONDARY)
        
        panel_surf.blit(surf_lbl, (px, py))
        panel_surf.blit(surf_desc, (px + 80, py))
        py += 20

    surf.blit(panel_surf, (card.x, card.y))

# ══════════════════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════════════════
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H), pygame.RESIZABLE)
    pygame.display.set_caption("Robot RC 3D Simulator")
    clock = pygame.time.Clock()

    try:
        fonts = {
            "title":   pygame.font.SysFont("Ubuntu,Segoe UI,Arial", 20, bold=True),
            "section": pygame.font.SysFont("Ubuntu,Segoe UI,Arial", 12, bold=True),
            "mono_sm": pygame.font.SysFont("Consolas,Ubuntu Mono,monospace", 13, bold=True),
            "mono_xs": pygame.font.SysFont("Consolas,Ubuntu Mono,monospace", 12),
        }
    except Exception:
        f_def = pygame.font.Font(None, 18)
        fonts = {k: f_def for k in ("title", "section", "mono_sm", "mono_xs")}

    pygame.joystick.init()
    joystick = None
    joy_name, profile_idx = "", 0
    profiles = ["xbox_linux", "xbox_std", "standard"]

    def try_connect() -> bool:
        nonlocal joystick, joy_name, profile_idx
        pygame.joystick.quit(); pygame.joystick.init()
        if pygame.joystick.get_count() > 0:
            joystick = pygame.joystick.Joystick(0); joystick.init()
            joy_name = joystick.get_name()
            profile_idx = profiles.index(detect_profile(joy_name, joystick.get_numaxes(), joystick.get_numbuttons()))
            return True
        joystick, joy_name = None, ""
        return False

    try_connect()
    robot, cam = RobotSim(), Camera3D()
    cam.set_mode("CHASE", robot.yaw)
    target_grip = float(GRIP_OPEN_ANG)
    last_joy_check, dragging = time.time(), False

    running = True
    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: running = False
                elif event.key == pygame.K_1: cam.set_mode("CHASE", robot.yaw)
                elif event.key == pygame.K_2: cam.set_mode("ISO", robot.yaw)
                elif event.key == pygame.K_3: cam.set_mode("TOP", robot.yaw)
                elif event.key == pygame.K_r:
                    robot.reset(); cam.set_mode(cam.mode, robot.yaw); target_grip = float(GRIP_OPEN_ANG)
                elif event.key == pygame.K_m: profile_idx = (profile_idx + 1) % len(profiles)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: dragging = True
                elif event.button == 4: cam.distance = max(150.0, cam.distance - 25.0)
                elif event.button == 5: cam.distance = min(900.0, cam.distance + 25.0)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1: dragging = False
            elif event.type == pygame.MOUSEMOTION and dragging:
                if cam.mode == "CHASE": cam.yaw_offset += event.rel[0] * 0.008
                else: cam.yaw += event.rel[0] * 0.008
                cam.pitch = max(0.14, min(1.35, cam.pitch + event.rel[1] * 0.007))

        if joystick is None and time.time() - last_joy_check > 2.0:
            try_connect(); last_joy_check = time.time()

        active_profile = profiles[profile_idx]
        keys = pygame.key.get_pressed()

        if joystick is not None:
            axes = [joystick.get_axis(i) for i in range(joystick.get_numaxes())]
            btns = [joystick.get_button(i) for i in range(joystick.get_numbuttons())]
            hats = [joystick.get_hat(i) for i in range(joystick.get_numhats())]
            state = extract_gamepad_state(axes, btns, hats, active_profile)

            raw_s = axes[AXIS_STEER] if len(axes) > AXIS_STEER else 0.0
            raw_t = axes[AXIS_THROT] if len(axes) > AXIS_THROT else 0.0
            steer = apply_rescaled_deadzone(-raw_s if INV_STEER else raw_s)
            throt = apply_rescaled_deadzone(-raw_t if INV_THROT else raw_t)

            if (len(btns) > BTN_BRAKE and btns[BTN_BRAKE]) or keys[pygame.K_SPACE]:
                left_pwm = right_pwm = 0
            else:
                left_pwm = int(max(-1.0, min(1.0, throt + steer)) * SPEED_SCALE * 255)
                right_pwm = int(max(-1.0, min(1.0, throt - steer)) * SPEED_SCALE * 255)

            # KONTROL CAPIT VIA D-PAD
            dpad_up = state["hy"] == 1 or keys[pygame.K_q]
            dpad_down = state["hy"] == -1 or keys[pygame.K_e]
            
            if dpad_down:
                target_grip = max(GRIP_CLOSE_ANG, target_grip - GRIP_STEP * 0.8)
            elif dpad_up:
                target_grip = min(GRIP_OPEN_ANG, target_grip + GRIP_STEP * 0.8)

            rs_x, rs_y = apply_rescaled_deadzone(state["rx"]), apply_rescaled_deadzone(state["ry"])
            if abs(rs_x) > 0.0:
                cam.yaw_offset += rs_x * dt * 1.8 if cam.mode == "CHASE" else rs_x * dt * 1.8
            if abs(rs_y) > 0.0:
                cam.pitch = max(0.14, min(1.35, cam.pitch + rs_y * dt * 1.1))
        else:
            throt = (1.0 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0.0) - (1.0 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0.0)
            steer = (1.0 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0.0) - (1.0 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0.0)
            
            if keys[pygame.K_SPACE]: left_pwm = right_pwm = 0
            else:
                left_pwm = int(max(-1.0, min(1.0, throt + steer)) * 255)
                right_pwm = int(max(-1.0, min(1.0, throt - steer)) * 255)

            if keys[pygame.K_e]: target_grip = max(GRIP_CLOSE_ANG, target_grip - 2.5)
            elif keys[pygame.K_q]: target_grip = min(GRIP_OPEN_ANG, target_grip + 2.5)

            state = {"lx": steer, "ly": -throt, "rx": 0.0, "ry": 0.0, "lt": 0.0, "rt": 0.0, "hx": 0, "hy": 0}

        robot.update(dt, left_pwm, right_pwm, target_grip)
        cam.update(dt, robot.x, robot.y, robot.yaw)

        w, h = screen.get_size()
        screen.fill(BG_COLOR)

        # Header Minimalis
        pygame.draw.rect(screen, WHITE, (0, 0, w, 50))
        pygame.draw.line(screen, (216, 222, 232), (0, 50), (w, 50), 1)
        screen.blit(fonts["title"].render("Robot RC 3D Simulator", True, INK_PRIMARY), (20, 14))
        
        # Panel Kiri (Simpel & Elegan)
        pad = 16
        left_w = min(320, max(280, int(w * 0.28)))
        left_card = pygame.Rect(pad, 66, left_w, h - 82)
        draw_minimal_panel(screen, left_card, state, robot, joystick is not None, active_profile, fonts)

        # Viewport 3D
        right_x = pad + left_w + 14
        right_rect = pygame.Rect(right_x, 66, max(280, w - right_x - pad), h - 82)
        render_3d_scene(screen, right_rect, cam, robot, fonts)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()