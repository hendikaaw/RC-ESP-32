#!/usr/bin/env python3
"""
Gamepad Tester — Professional Monochrome 2D Hardware Diagnostic

Fitur:
  • Supersampled 2x 2D controller blueprint (halus setara vektor).
  • Tema monokrom bersih (hitam, putih, abu-abu) dengan hierarki tipografi modern.
  • Auto-detect mapping Xbox 360 / Linux xpad (Axis 2=LT, Axis 3/4=R-Stick, Axis 5=RT)
    serta Standard / PlayStation layout (tekan [M] untuk ganti manual).
  • Radar analog stick dengan deadzone ring, koordinat X/Y, dan indikator L3/R3.

Usage:
    cd "/home/hendika/Documents/program/Robot RC"
    source .venv/bin/activate
    python3 python_controller/gamepad_tester.py
"""
import math
import os
import sys
import time

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

try:
    import config
    DEADZONE = config.DEADZONE
except ImportError:
    DEADZONE = 0.12

# ══════════════════════════════════════════════════════════════
#  PALETTE — Neutral Muted Colors (Cohesive & Calm)
# ══════════════════════════════════════════════════════════════
BG               = (241, 244, 248)    # Soft cool slate background
SURFACE          = (255, 255, 255)
SURFACE_SUBTLE   = (247, 249, 252)
BORDER           = (218, 224, 234)
BORDER_STRONG    = (184, 194, 208)

INK_PRIMARY      = (32, 40, 54)       # Deep slate
INK_SECONDARY    = (86, 98, 118)
INK_MUTED        = (138, 148, 166)
INK_FAINT        = (188, 196, 208)

ACCENT           = (66, 118, 178)     # Muted steel blue (netral & elegan)
ACCENT_SOFT      = (232, 240, 249)
SAGE             = (68, 156, 112)     # Muted sage green
SAGE_SOFT        = (232, 245, 238)
AMBER_MUTED      = (184, 134, 58)     # Warm muted amber

ACTIVE_BG        = ACCENT
ACTIVE_TEXT      = (255, 255, 255)
BADGE_BG         = ACCENT_SOFT

# Controller 2D Blueprint Colors
CTRL_SHADOW      = (220, 226, 236)
CTRL_BODY        = (248, 250, 253)
CTRL_SEAM        = (220, 226, 236)
CTRL_OUTLINE     = (112, 124, 142)

CTRL_BTN_OFF     = (235, 239, 246)
CTRL_BTN_BORDER  = (176, 186, 202)
CTRL_BTN_ON      = ACCENT

# Warna khas tombol A / B / X / Y versi netral/muted
FACE_COLORS = {
    "A": (68, 156, 112),   # Sage green
    "B": (196, 88, 88),    # Muted coral
    "X": (66, 118, 178),   # Steel blue
    "Y": (196, 152, 62),   # Warm ochre
}
CTRL_GUIDE_ON    = SAGE

CTRL_WELL        = (234, 239, 246)
CTRL_CAP         = (255, 255, 255)
CTRL_CAP_SHADOW  = (206, 214, 226)
CTRL_CAP_ACTIVE  = ACCENT_SOFT
CTRL_STICK_ON    = ACCENT

FPS              = 60
WIN_W, WIN_H     = 1120, 660

HAT_LABELS = {
    (0, 0):   "CENTER",
    (0, 1):   "UP",
    (0, -1):  "DOWN",
    (-1, 0):  "LEFT",
    (1, 0):   "RIGHT",
    (-1, 1):  "UP-LEFT",
    (1, 1):   "UP-RIGHT",
    (-1, -1): "DOWN-LEFT",
    (1, -1):  "DOWN-RIGHT",
}


# ══════════════════════════════════════════════════════════════
#  GEOMETRY HELPERS
# ══════════════════════════════════════════════════════════════
def cubic_bezier(p0, p1, p2, p3, steps=20):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = (u**3) * p0[0] + 3 * (u**2) * t * p1[0] + 3 * u * (t**2) * p2[0] + (t**3) * p3[0]
        y = (u**3) * p0[1] + 3 * (u**2) * t * p1[1] + 3 * u * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def build_controller_outline():
    right = []
    right += cubic_bezier((0, -86), (56, -86), (112, -84), (144, -66), 18)
    right += cubic_bezier((144, -66), (174, -48), (188, 6), (178, 60), 20)
    right += cubic_bezier((178, 60), (170, 98), (144, 114), (118, 108), 16)
    right += cubic_bezier((118, 108), (95, 102), (82, 58), (52, 40), 18)
    right += cubic_bezier((52, 40), (32, 33), (15, 35), (0, 35), 12)
    left = [(-x, y) for (x, y) in reversed(right[:-1])]
    return right + left


CONTROLLER_POLY = build_controller_outline()


def rounded_rect(surf, color, rect, radius, width=0):
    pygame.draw.rect(surf, color, rect, width, border_radius=max(1, int(radius)))


def draw_centered_text(surf, font, text, color, center):
    txt = font.render(text, True, color)
    surf.blit(txt, txt.get_rect(center=center))


def draw_keycap(surf, x, y, key_text, desc_text, font_key, font_desc):
    """Menggambar shortcut keycap bergaya modern ([R] Reconnect)."""
    kt = font_key.render(key_text, True, INK_PRIMARY)
    kw = max(22, kt.get_width() + 12)
    kh = 22
    krect = pygame.Rect(x, y, kw, kh)
    rounded_rect(surf, SURFACE_SUBTLE, krect, 5)
    rounded_rect(surf, BORDER_STRONG, krect, 5, 1)
    surf.blit(kt, kt.get_rect(center=krect.center))

    dt = font_desc.render(desc_text, True, INK_SECONDARY)
    surf.blit(dt, (x + kw + 6, y + (kh - dt.get_height()) // 2))
    return kw + 6 + dt.get_width()


# ══════════════════════════════════════════════════════════════
#  INPUT MAPPING
# ══════════════════════════════════════════════════════════════
def detect_profile(joy_name: str, num_axes: int, num_btns: int) -> str:
    name_l = joy_name.lower()
    if sys.platform.startswith("linux") and (
        "xbox" in name_l or "x-box" in name_l or "360" in name_l
        or (num_axes == 6 and num_btns == 11)
    ):
        return "xbox_linux"
    if "xbox" in name_l or "360" in name_l:
        return "xbox_std"
    return "standard"


def extract_state(axes: list[float], btns: list[int], hats: list[tuple[int, int]], profile: str) -> dict:
    n_ax = len(axes)
    n_bt = len(btns)

    def ax(i, default=0.0):
        return axes[i] if i < n_ax else default

    def bt(i):
        return bool(btns[i]) if i < n_bt else False

    if profile == "xbox_linux":
        lx, ly = ax(0), ax(1)
        rx, ry = ax(3), ax(4)
        lt = max(0.0, min(1.0, (ax(2, -1.0) + 1.0) / 2.0))
        rt = max(0.0, min(1.0, (ax(5, -1.0) + 1.0) / 2.0))
        lx_idx, ly_idx, rx_idx, ry_idx = 0, 1, 3, 4
        btn_back, btn_start, btn_guide, btn_l3, btn_r3 = bt(6), bt(7), bt(8), bt(9), bt(10)
    else:
        lx, ly = ax(0), ax(1)
        rx, ry = ax(2), ax(3)
        lt = max(0.0, min(1.0, (ax(4, -1.0) + 1.0) / 2.0)) if n_ax > 4 else (1.0 if bt(6) else 0.0)
        rt = max(0.0, min(1.0, (ax(5, -1.0) + 1.0) / 2.0)) if n_ax > 5 else (1.0 if bt(7) else 0.0)
        lx_idx, ly_idx, rx_idx, ry_idx = 0, 1, 2, 3
        btn_back, btn_start, btn_l3, btn_r3, btn_guide = bt(8), bt(9), bt(10), bt(11), bt(12)

    hat_x = hats[0][0] if hats else 0
    hat_y = hats[0][1] if hats else 0

    return {
        "lx": lx, "ly": ly, "rx": rx, "ry": ry,
        "lx_idx": lx_idx, "ly_idx": ly_idx,
        "rx_idx": rx_idx, "ry_idx": ry_idx,
        "lt": lt, "rt": rt,
        "a": bt(0), "b": bt(1), "x": bt(2), "y": bt(3),
        "lb": bt(4), "rb": bt(5),
        "back": btn_back, "start": btn_start, "guide": btn_guide,
        "l3": btn_l3, "r3": btn_r3,
        "hat_x": hat_x, "hat_y": hat_y,
    }


# ══════════════════════════════════════════════════════════════
#  SUPERSAMPLED 2D CONTROLLER DIAGRAM (2x AA)
# ══════════════════════════════════════════════════════════════
def draw_controller_2d(target_surf, rect: pygame.Rect, state: dict):
    """Menggambar controller 2D dengan 2x supersampling agar kurva sehalus vektor."""
    ss = 2  # Supersampling factor
    sw, sh = max(100, rect.w * ss), max(100, rect.h * ss)
    canvas = pygame.Surface((sw, sh), pygame.SRCALPHA)

    cx = sw // 2
    cy = int(sh * 0.54)
    s = min(rect.w / 400.0, rect.h / 320.0, 1.32) * ss

    font_btn = pygame.font.SysFont("Ubuntu,DejaVu Sans,Segoe UI,Arial", max(12, int(12 * s)), bold=True)
    font_lbl = pygame.font.SysFont("Ubuntu Mono,DejaVu Sans Mono,Consolas,monospace", max(11, int(10.5 * s)), bold=True)

    def p(x, y):
        return (int(cx + x * s), int(cy + y * s))

    def sz(v):
        return max(1, int(round(v * s)))

    # ─── 1. Trigger LT & RT ───
    def draw_trigger(x, y, val, label):
        bw, bh = sz(54), sz(26)
        rx, ry = p(x, y)
        r = pygame.Rect(rx - bw // 2, ry - bh // 2, bw, bh)

        rounded_rect(canvas, CTRL_BTN_OFF, r, sz(6))
        if val > 0.02:
            fh = max(sz(5), int((bh - sz(4)) * val))
            frect = pygame.Rect(r.x + sz(2), r.bottom - sz(2) - fh, bw - sz(4), fh)
            rounded_rect(canvas, CTRL_BTN_ON, frect, sz(4))

        bcol = CTRL_BTN_ON if val > 0.05 else CTRL_OUTLINE
        rounded_rect(canvas, bcol, r, sz(6), sz(1.6))

        tcol = ACTIVE_TEXT if val > 0.55 else INK_PRIMARY
        draw_centered_text(canvas, font_lbl, label, tcol, r.center)

        pct_str = f"{int(round(val * 100))}%"
        pcol = INK_PRIMARY if val > 0.05 else INK_MUTED
        draw_centered_text(canvas, font_lbl, pct_str, pcol, (r.centerx, r.top - sz(11)))

    draw_trigger(-96, -142, state["lt"], "LT")
    draw_trigger(96, -142, state["rt"], "RT")

    # ─── 2. Bumper LB & RB ───
    def draw_bumper(x, y, pressed, label):
        bw, bh = sz(76), sz(20)
        rx, ry = p(x, y)
        r = pygame.Rect(rx - bw // 2, ry - bh // 2, bw, bh)
        fill = CTRL_BTN_ON if pressed else CTRL_BTN_OFF
        bcol = CTRL_BTN_ON if pressed else CTRL_OUTLINE
        rounded_rect(canvas, fill, r, sz(7))
        rounded_rect(canvas, bcol, r, sz(7), sz(1.6))
        draw_centered_text(canvas, font_lbl, label, ACTIVE_TEXT if pressed else INK_PRIMARY, r.center)

    draw_bumper(-96, -104, state["lb"], "LB")
    draw_bumper(96, -104, state["rb"], "RB")

    # ─── 3. Body Controller ───
    shadow_pts = [p(x + 2, y + 6) for (x, y) in CONTROLLER_POLY]
    pygame.draw.polygon(canvas, CTRL_SHADOW, shadow_pts)

    body_pts = [p(x, y) for (x, y) in CONTROLLER_POLY]
    pygame.draw.polygon(canvas, CTRL_BODY, body_pts)

    # Garis kontur grip halus (detail casing)
    left_seam = [p(x, y) for (x, y) in cubic_bezier((-118, -76), (-118, -20), (-126, 35), (-148, 96), 12)]
    right_seam = [p(x, y) for (x, y) in cubic_bezier((118, -76), (118, -20), (126, 35), (148, 96), 12)]
    pygame.draw.lines(canvas, CTRL_SEAM, False, left_seam, sz(1.5))
    pygame.draw.lines(canvas, CTRL_SEAM, False, right_seam, sz(1.5))

    pygame.draw.polygon(canvas, CTRL_OUTLINE, body_pts, sz(2.0))

    # ─── 4. Analog Sticks ───
    def draw_stick(x, y, ax_x, ax_y, pressed, label):
        scx, scy = p(x, y)
        well_r = sz(31)
        cap_r = sz(19)
        max_off = sz(14)

        pygame.draw.circle(canvas, CTRL_WELL, (scx, scy), well_r)
        pygame.draw.circle(canvas, BORDER_STRONG, (scx, scy), well_r, sz(1.5))
        pygame.draw.line(canvas, CTRL_SEAM, (scx - well_r + sz(5), scy), (scx + well_r - sz(5), scy), sz(1))
        pygame.draw.line(canvas, CTRL_SEAM, (scx, scy - well_r + sz(5)), (scx, scy + well_r - sz(5)), sz(1))

        kx = scx + int(ax_x * max_off)
        ky = scy + int(ax_y * max_off)
        is_active = abs(ax_x) > DEADZONE or abs(ax_y) > DEADZONE or pressed

        # Bayangan cap stick
        pygame.draw.circle(canvas, CTRL_CAP_SHADOW, (kx + sz(1.5), ky + sz(2.5)), cap_r)

        cap_fill = CTRL_STICK_ON if pressed else (CTRL_CAP_ACTIVE if is_active else CTRL_CAP)
        cap_border = CTRL_STICK_ON if is_active else CTRL_OUTLINE
        pygame.draw.circle(canvas, cap_fill, (kx, ky), cap_r)
        pygame.draw.circle(canvas, cap_border, (kx, ky), cap_r, sz(1.8))

        # Ring dalam thumbstick
        inner_col = ACTIVE_TEXT if pressed else (CTRL_STICK_ON if is_active else INK_MUTED)
        pygame.draw.circle(canvas, inner_col, (kx, ky), sz(11), sz(1.2))
        pygame.draw.circle(canvas, inner_col, (kx, ky), sz(3.5))

        lbl_txt = f"{label}3" if pressed else label
        draw_centered_text(canvas, font_lbl, lbl_txt, CTRL_STICK_ON if is_active else INK_MUTED, (scx, scy + well_r + sz(11)))

    draw_stick(-92, -30, state["lx"], state["ly"], state["l3"], "L")
    draw_stick(48, 22, state["rx"], state["ry"], state["r3"], "R")

    # ─── 5. D-Pad ───
    dcx, dcy = p(-48, 22)
    arm_w = sz(15)
    arm_l = sz(19)
    gap = sz(1)

    pygame.draw.circle(canvas, CTRL_WELL, (dcx, dcy), sz(28))
    pygame.draw.circle(canvas, BORDER, (dcx, dcy), sz(28), sz(1.2))
    pygame.draw.rect(canvas, CTRL_BTN_OFF, (dcx - arm_w // 2, dcy - arm_w // 2, arm_w, arm_w))

    hx, hy = state["hat_x"], state["hat_y"]
    dpad_arms = [
        (dcx - arm_w // 2, dcy - arm_w // 2 - arm_l + gap, arm_w, arm_l, hy > 0),
        (dcx - arm_w // 2, dcy + arm_w // 2 - gap, arm_w, arm_l, hy < 0),
        (dcx - arm_w // 2 - arm_l + gap, dcy - arm_w // 2, arm_l, arm_w, hx < 0),
        (dcx + arm_w // 2 - gap, dcy - arm_w // 2, arm_l, arm_w, hx > 0),
    ]
    for rx, ry, rw, rh, active in dpad_arms:
        col = CTRL_BTN_ON if active else CTRL_BTN_OFF
        bcol = CTRL_BTN_ON if active else CTRL_BTN_BORDER
        rounded_rect(canvas, col, (rx, ry, rw, rh), sz(3))
        rounded_rect(canvas, bcol, (rx, ry, rw, rh), sz(3), sz(1.2))

    # Titik tengah D-pad
    pygame.draw.circle(canvas, CTRL_SEAM, (dcx, dcy), sz(3.5))

    # ─── 6. Face Buttons (A, B, X, Y) ───
    fcx, fcy = p(94, -30)
    br = sz(12.5)
    bsp = sz(24)

    for ox, oy, sym, pressed in [
        (0, bsp, "A", state["a"]),
        (bsp, 0, "B", state["b"]),
        (-bsp, 0, "X", state["x"]),
        (0, -bsp, "Y", state["y"]),
    ]:
        bx, by = fcx + ox, fcy + oy
        face_col = FACE_COLORS[sym]
        if pressed:
            pygame.draw.circle(canvas, face_col, (bx, by), br)
            tcol = ACTIVE_TEXT
        else:
            pygame.draw.circle(canvas, CTRL_BTN_OFF, (bx, by), br)
            pygame.draw.circle(canvas, face_col, (bx, by), br, sz(1.6))
            tcol = face_col
        draw_centered_text(canvas, font_btn, sym, tcol, (bx, by))

    # ─── 7. Center Buttons (Back / Guide / Start) ───
    sr = sz(8)
    for pos, pressed, lbl in [(p(-28, -32), state["back"], "BACK"), (p(28, -32), state["start"], "START")]:
        col = CTRL_BTN_ON if pressed else CTRL_BTN_OFF
        bcol = CTRL_BTN_ON if pressed else CTRL_BTN_BORDER
        pygame.draw.circle(canvas, col, pos, sr)
        pygame.draw.circle(canvas, bcol, pos, sr, sz(1.2))
        draw_centered_text(canvas, font_lbl, lbl, INK_MUTED, (pos[0], pos[1] + sr + sz(9)))

    gd_pos = p(0, -54)
    gr = sz(11)
    pygame.draw.circle(canvas, CTRL_GUIDE_ON if state["guide"] else CTRL_BTN_OFF, gd_pos, gr)
    pygame.draw.circle(canvas, CTRL_GUIDE_ON if state["guide"] else CTRL_BTN_BORDER, gd_pos, gr, sz(1.4))
    draw_centered_text(canvas, font_lbl, "G", ACTIVE_TEXT if state["guide"] else INK_PRIMARY, gd_pos)

    # Smoothscale turun dari 2x ke ukuran asli -> hasil sangat halus
    smooth = pygame.transform.smoothscale(canvas, (rect.w, rect.h))
    target_surf.blit(smooth, rect.topleft)


# ══════════════════════════════════════════════════════════════
#  HEADER & LEFT DIAGNOSTIC PANELS
# ══════════════════════════════════════════════════════════════
def draw_header(surf, w, joy_name, connected, profile, fonts, frame):
    pygame.draw.rect(surf, SURFACE, (0, 0, w, 68))
    pygame.draw.line(surf, BORDER, (0, 68), (w, 68), 1)

    surf.blit(fonts["title"].render("Gamepad Tester", True, INK_PRIMARY), (24, 12))

    # Status pill
    pill_y = 40
    if connected:
        status_str = f"{joy_name}"
        dot_col = SAGE
        txt_col = SAGE
    else:
        blink = (frame // 28) % 2 == 0
        status_str = "Menunggu koneksi gamepad..."
        dot_col = AMBER_MUTED if blink else INK_FAINT
        txt_col = AMBER_MUTED

    pygame.draw.circle(surf, dot_col, (29, pill_y + 7), 4)
    surf.blit(fonts["sub"].render(status_str, True, txt_col), (40, pill_y))

    if connected:
        badge_txt = fonts["mono_sm"].render(profile.upper(), True, ACCENT)
        bx = 40 + fonts["sub"].size(status_str)[0] + 12
        brect = pygame.Rect(bx, pill_y - 1, badge_txt.get_width() + 14, 18)
        rounded_rect(surf, BADGE_BG, brect, 9)
        surf.blit(badge_txt, badge_txt.get_rect(center=brect.center))

    # Shortcut keycaps di kanan header
    rx = w - 24
    items = [("ESC", "Quit"), ("R", "Reconnect"), ("M", "Mapping")]
    for key_lbl, desc in items:
        kw = max(22, fonts["mono_sm"].size(key_lbl)[0] + 12)
        dw = fonts["sub"].size(desc)[0]
        total_w = kw + 6 + dw
        rx -= total_w
        draw_keycap(surf, rx, 23, key_lbl, desc, fonts["mono_sm"], fonts["sub"])
        rx -= 18


def draw_button_grid(surf, x, y, w, btns, fonts):
    surf.blit(fonts["section"].render("BUTTONS", True, INK_MUTED), (x, y))

    # Hitung tombol yang sedang ditekan
    active_count = sum(1 for b in btns if b)
    count_str = f"{active_count} active" if active_count else f"{len(btns)} total"
    ct = fonts["mono_sm"].render(count_str, True, ACCENT if active_count else INK_MUTED)
    surf.blit(ct, (x + w - ct.get_width(), y))
    y += 22

    cols = 6
    gap = 6
    cell_w = (w - gap * (cols - 1)) // cols
    cell_h = 36

    for i, pressed in enumerate(btns):
        col = i % cols
        row = i // cols
        bx = x + col * (cell_w + gap)
        by = y + row * (cell_h + gap)
        rect = pygame.Rect(bx, by, cell_w, cell_h)

        if pressed:
            rounded_rect(surf, ACTIVE_BG, rect, 7)
            lbl_col = (212, 228, 246)
            val_col = ACTIVE_TEXT
            val_str = "1.00"
        else:
            rounded_rect(surf, SURFACE_SUBTLE, rect, 7)
            rounded_rect(surf, BORDER, rect, 7, 1)
            lbl_col = INK_MUTED
            val_col = INK_FAINT
            val_str = "0.00"

        surf.blit(fonts["mono_xs"].render(f"B{i}", True, lbl_col), (bx + 8, by + 4))
        surf.blit(fonts["mono_md"].render(val_str, True, val_col), (bx + 8, by + 17))

    rows = max(1, (len(btns) + cols - 1) // cols)
    return y + rows * (cell_h + gap) + 8


def draw_stick_radar(surf, x, y, title_str, ax_x, ax_y, idx_x, idx_y, clicked, fonts):
    surf.blit(fonts["section"].render(title_str, True, INK_MUTED), (x, y))
    if clicked:
        cbadge = pygame.Rect(x + 62, y - 1, 26, 15)
        rounded_rect(surf, ACTIVE_BG, cbadge, 4)
        draw_centered_text(surf, fonts["mono_xs"], "CLK", ACTIVE_TEXT, cbadge.center)
    y += 20

    r = 46
    cx = x + r + 2
    cy = y + r + 2

    pygame.draw.circle(surf, SURFACE_SUBTLE, (cx, cy), r)
    pygame.draw.circle(surf, BORDER_STRONG, (cx, cy), r, 1)
    # Deadzone inner ring
    pygame.draw.circle(surf, BORDER, (cx, cy), max(4, int(r * DEADZONE)), 1)
    pygame.draw.line(surf, BORDER, (cx - r + 4, cy), (cx + r - 4, cy), 1)
    pygame.draw.line(surf, BORDER, (cx, cy - r + 4), (cx, cy + r - 4), 1)

    max_off = r - 7
    dx = int(max(-1.0, min(1.0, ax_x)) * max_off)
    dy = int(max(-1.0, min(1.0, ax_y)) * max_off)
    active = abs(ax_x) > DEADZONE or abs(ax_y) > DEADZONE

    if active:
        pygame.draw.line(surf, ACCENT, (cx, cy), (cx + dx, cy + dy), 1)
    pygame.draw.circle(surf, ACCENT if active else INK_SECONDARY, (cx + dx, cy + dy), 5)

    tx = cx + r + 14
    surf.blit(fonts["mono_xs"].render(f"AXIS {idx_x}", True, INK_MUTED), (tx, y + 6))
    surf.blit(fonts["mono_md"].render(f"{ax_x:+.4f}", True, ACCENT if abs(ax_x) > DEADZONE else INK_SECONDARY), (tx, y + 20))

    surf.blit(fonts["mono_xs"].render(f"AXIS {idx_y}", True, INK_MUTED), (tx, y + 44))
    surf.blit(fonts["mono_md"].render(f"{ax_y:+.4f}", True, ACCENT if abs(ax_y) > DEADZONE else INK_SECONDARY), (tx, y + 58))

    mag = min(1.0, math.hypot(ax_x, ax_y))
    surf.blit(fonts["mono_xs"].render(f"MAG {mag:.2f}", True, INK_MUTED), (tx, y + 80))

    return cy + r + 16


def draw_triggers_and_hat(surf, x, y, w, state, fonts):
    surf.blit(fonts["section"].render("TRIGGERS & D-PAD", True, INK_MUTED), (x, y))
    y += 20

    half_w = (w - 14) // 2
    for idx, (label, val) in enumerate([("LT (Left Trigger)", state["lt"]), ("RT (Right Trigger)", state["rt"])]):
        bx = x + idx * (half_w + 14)
        surf.blit(fonts["mono_xs"].render(label, True, INK_SECONDARY), (bx, y))
        val_txt = fonts["mono_sm"].render(f"{int(round(val * 100)):3d}%", True, ACCENT if val > 0.05 else INK_MUTED)
        surf.blit(val_txt, (bx + half_w - val_txt.get_width(), y - 1))

        bar_rect = pygame.Rect(bx, y + 16, half_w, 10)
        rounded_rect(surf, CTRL_BTN_OFF, bar_rect, 5)
        if val > 0.01:
            fw = max(6, int(half_w * val))
            rounded_rect(surf, ACTIVE_BG, (bx, y + 16, fw, 10), 5)

    y += 38

    # D-Pad status row
    hat_tuple = (state["hat_x"], state["hat_y"])
    hat_str = HAT_LABELS.get(hat_tuple, str(hat_tuple))
    hat_active = hat_tuple != (0, 0)

    row_rect = pygame.Rect(x, y, w, 30)
    rounded_rect(surf, ACTIVE_BG if hat_active else SURFACE_SUBTLE, row_rect, 7)
    if not hat_active:
        rounded_rect(surf, BORDER, row_rect, 7, 1)

    surf.blit(fonts["mono_xs"].render("D-PAD", True, (212, 228, 246) if hat_active else INK_MUTED), (x + 12, y + 9))
    val_lbl = fonts["mono_md"].render(hat_str, True, ACTIVE_TEXT if hat_active else INK_SECONDARY)
    surf.blit(val_lbl, (x + w - val_lbl.get_width() - 12, y + 7))

    return y + 36


# ══════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H), pygame.RESIZABLE)
    pygame.display.set_caption("Gamepad Tester")
    clock = pygame.time.Clock()

    try:
        fonts = {
            "title":   pygame.font.SysFont("Ubuntu,DejaVu Sans,Segoe UI,Arial", 21, bold=True),
            "sub":     pygame.font.SysFont("Ubuntu,DejaVu Sans,Segoe UI,Arial", 13),
            "section": pygame.font.SysFont("Ubuntu,DejaVu Sans,Segoe UI,Arial", 11, bold=True),
            "mono_md": pygame.font.SysFont("Ubuntu Mono,DejaVu Sans Mono,Consolas,monospace", 13, bold=True),
            "mono_sm": pygame.font.SysFont("Ubuntu Mono,DejaVu Sans Mono,Consolas,monospace", 11, bold=True),
            "mono_xs": pygame.font.SysFont("Ubuntu Mono,DejaVu Sans Mono,Consolas,monospace", 10, bold=True),
        }
    except Exception:
        f_def = pygame.font.Font(None, 18)
        fonts = {k: f_def for k in ("title", "sub", "section", "mono_md", "mono_sm", "mono_xs")}

    pygame.joystick.init()
    joystick = None
    joy_name = ""
    profiles = ["xbox_linux", "xbox_std", "standard"]
    profile_idx = 0

    def try_connect():
        nonlocal joystick, joy_name, profile_idx
        pygame.joystick.quit()
        pygame.joystick.init()
        if pygame.joystick.get_count() > 0:
            joystick = pygame.joystick.Joystick(0)
            joystick.init()
            joy_name = joystick.get_name()
            detected = detect_profile(joy_name, joystick.get_numaxes(), joystick.get_numbuttons())
            profile_idx = profiles.index(detected)
            return True
        joystick = None
        joy_name = ""
        return False

    try_connect()
    last_check = time.time()
    frame = 0

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    try_connect()
                elif event.key == pygame.K_m:
                    profile_idx = (profile_idx + 1) % len(profiles)

        if joystick is None and time.time() - last_check > 2.0:
            try_connect()
            last_check = time.time()

        w, h = screen.get_size()
        screen.fill(BG)
        frame += 1

        active_profile = profiles[profile_idx]
        draw_header(screen, w, joy_name, joystick is not None, active_profile, fonts, frame)

        if joystick is None:
            empty_card = pygame.Rect(w // 2 - 220, h // 2 - 60, 440, 120)
            rounded_rect(screen, SURFACE, empty_card, 14)
            rounded_rect(screen, BORDER, empty_card, 14, 1)
            draw_centered_text(screen, fonts["title"], "Tidak ada gamepad terdeteksi", INK_PRIMARY, (w // 2, h // 2 - 14))
            draw_centered_text(screen, fonts["sub"], "Hubungkan USB / Bluetooth controller lalu tekan [R]", INK_MUTED, (w // 2, h // 2 + 18))
            pygame.display.flip()
            clock.tick(FPS)
            continue

        num_axes = joystick.get_numaxes()
        num_btns = joystick.get_numbuttons()
        num_hats = joystick.get_numhats()

        axes = [joystick.get_axis(i) for i in range(num_axes)]
        btns = [joystick.get_button(i) for i in range(num_btns)]
        hats = [joystick.get_hat(i) for i in range(num_hats)]
        state = extract_state(axes, btns, hats, active_profile)

        # ─── Split Layout ───
        pad = 20
        left_w = min(470, max(380, int(w * 0.43)))
        right_x = pad + left_w + 16
        right_w = w - right_x - pad

        # Left Panel Card
        left_card = pygame.Rect(pad, 84, left_w, h - 104)
        rounded_rect(screen, SURFACE, left_card, 14)
        rounded_rect(screen, BORDER, left_card, 14, 1)

        px = left_card.x + 20
        py = left_card.y + 18
        pw = left_card.w - 40

        meta = fonts["mono_sm"].render(
            f"INDEX 0   |   AXES {num_axes}   |   BUTTONS {num_btns}   |   HATS {num_hats}",
            True, INK_SECONDARY,
        )
        screen.blit(meta, (px, py))
        py += 22
        pygame.draw.line(screen, BORDER, (px, py), (px + pw, py), 1)
        py += 14

        py = draw_button_grid(screen, px, py, pw, btns, fonts)
        pygame.draw.line(screen, BORDER, (px, py), (px + pw, py), 1)
        py += 14

        half = pw // 2
        y_l = draw_stick_radar(screen, px, py, "LEFT STICK",
                               state["lx"], state["ly"], state["lx_idx"], state["ly_idx"],
                               state["l3"], fonts)
        y_r = draw_stick_radar(screen, px + half, py, "RIGHT STICK",
                               state["rx"], state["ry"], state["rx_idx"], state["ry_idx"],
                               state["r3"], fonts)
        py = max(y_l, y_r) + 6

        pygame.draw.line(screen, BORDER, (px, py), (px + pw, py), 1)
        py += 14

        draw_triggers_and_hat(screen, px, py, pw, state, fonts)

        # Right Panel Card (2D Controller Blueprint)
        if right_w > 240:
            right_card = pygame.Rect(right_x, 84, right_w, h - 104)
            rounded_rect(screen, SURFACE, right_card, 14)
            rounded_rect(screen, BORDER, right_card, 14, 1)

            screen.blit(fonts["section"].render("CONTROLLER VIEW", True, INK_MUTED), (right_card.x + 20, right_card.y + 18))

            diagram_rect = pygame.Rect(
                right_card.x + 12,
                right_card.y + 38,
                right_card.w - 24,
                right_card.h - 50,
            )
            draw_controller_2d(screen, diagram_rect, state)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
