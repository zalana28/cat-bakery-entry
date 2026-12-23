#!/usr/bin/env python3
"""A Cat Secretly Running a Christmas Bakery.

One square storybook illustration, rasterized from scratch with the
Python standard library only. Shapes are painted as scanline spans on a
2x supersampled canvas, box-downsampled to 1024x1024, and encoded as
PNG with zlib. Deterministic: byte-identical output on every run.

The scene: after closing time (CLOSED sign in the snowy window, clock
at midnight) an orange tabby in a tilted chef hat and apron stands
behind the counter of a warm Christmas bakery, one paw raised in a
"shh", the other holding up a tray of gingerbread men. A brick oven
glows on the left, a rack of holiday bakes stands on the right, and
flour dust, paw prints, string lights and a wreath fill the room.
"""
import math
import os
import struct
import zlib

SS = 2
SIZE = 1024
W = SIZE * SS
INK = (74, 44, 34)
px = bytearray(W * W * 3)


def _span(y, x0, x1, c):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    for y in range(max(0, y0), min(W, y1 + 1)):
        _span(y, x0, x1, c)


def vgrad(x0, y0, x1, y1, top, bottom):
    steps = max(1, int(y1 - y0))
    for i in range(steps + 1):
        t = i / steps
        c = tuple(round(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x0, y0 + i, x1, y0 + i + 1, c)


def ell(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, max(1.0, rx * SS), max(1.0, ry * SS)
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        _span(int(cy) + dy, int(cx - dx), int(cx + dx), c)


def oell(cx, cy, rx, ry, c, w=4, ink=INK):
    ell(cx, cy, rx + w, ry + w, ink)
    ell(cx, cy, rx, ry, c)


def ring(cx, cy, rx, ry, w, c):
    cx, cy, rx, ry, w = cx * SS, cy * SS, rx * SS, ry * SS, w * SS
    irx, iry = max(1.0, rx - w), max(1.0, ry - w)
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        y = int(cy) + dy
        ti = 1.0 - (dy / iry) ** 2
        if ti <= 0:
            _span(y, int(cx - dx), int(cx + dx), c)
        else:
            idx = irx * math.sqrt(ti)
            _span(y, int(cx - dx), int(cx - idx), c)
            _span(y, int(cx + idx), int(cx + dx), c)


def poly(pts, c):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(W, int(max(ys)) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), c)


def opoly(pts, c, w=4, ink=INK):
    # outline by stroking the closed loop, then fill inside
    poly(pts, c)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        line(a, b, w, ink)


def disc(cx, cy, r, c):
    ell(cx, cy, r, r, c)


def line(p0, p1, w, c):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d * w / 2, dx / d * w / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    disc(x0, y0, w / 2, c)
    disc(x1, y1, w / 2, c)


def stroke(pts, w, c):
    for a, b in zip(pts, pts[1:]):
        line(a, b, w, c)


def curve(pts, w, c):
    """Catmull-Rom spline through pts."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        for s in range(16):
            t = s / 16
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t +
                       (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 +
                       (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in range(2)))
    out.append(pts[-1])
    stroke(out, w, c)


def arc(cx, cy, r, a0, a1, w, c, ry=None):
    ry = r if ry is None else ry
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    stroke(pts, w, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        disc(cx, cy, r, c)


def orrect(x0, y0, x1, y1, r, c, w=4, ink=INK):
    rrect(x0 - w, y0 - w, x1 + w, y1 + w, r + w, ink)
    rrect(x0, y0, x1, y1, r, c)


def star(cx, cy, r, c, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = rot + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, c)


def heart(cx, cy, s, c):
    pts = []
    for i in range(40):
        t = i / 40 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    poly(pts, c)


# --- tiny 5x7 bitmap font (uppercase + a few marks) -----------------------
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    '&': ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    ' ': ["00000"] * 7,
}


def text(s, cx, cy, scale, c):
    """Draw s centred at (cx, cy); each font pixel is scale x scale."""
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 3.5 * scale
    for ch in s:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for col, bit in enumerate(row):
                if bit == '1':
                    rect(x + col * scale, y + r * scale,
                         x + (col + 1) * scale - 1, y + (r + 1) * scale - 1, c)
        x += 6 * scale


# --- palette ---------------------------------------------------------------
WALL_T = (52, 96, 78)
WALL_B = (38, 74, 60)
WOOD = (146, 94, 58)
WOOD_D = (110, 68, 42)
WOOD_L = (186, 130, 84)
CREAM = (250, 238, 214)
PAPER = (252, 246, 228)
RED = (192, 52, 48)
RED_D = (150, 38, 38)
GREEN = (46, 122, 72)
GREEN_D = (32, 92, 54)
GOLD = (240, 184, 64)
ORANGE = (238, 148, 62)
ORANGE_D = (206, 110, 40)
GINGER = (168, 102, 52)
GINGER_D = (132, 76, 38)
NIGHT = (30, 44, 84)
SNOW = (240, 246, 252)
FLOUR = (253, 250, 240)


def holly(cx, cy, s=1.0):
    for dx, dy, a in ((-14, 0, -0.6), (14, 0, 0.6), (0, -12, 0)):
        pts = [(cx + dx * s + 16 * s * math.sin(a + t), cy + dy * s - 16 * s * math.cos(a + t))
               for t in (0, 2.4, 4.2)]
        poly([(cx + dx * s, cy + dy * s)] + pts, GREEN)
    for dx, dy in ((-6, 6), (6, 6), (0, 12)):
        oell(cx + dx * s, cy + dy * s, 6 * s, 6 * s, RED, 2)


def candy_cane(cx, cy, s=1.0, flip=1):
    pts = [(cx, cy + 44 * s), (cx, cy - 18 * s)]
    pts += [(cx + flip * 16 * s * math.sin(t), cy - 18 * s - 16 * s + 16 * s * math.cos(t))
            for t in (0.5, 1.0, 1.57, 2.1, 2.6)]
    curve(pts, 13 * s, INK)
    curve(pts, 9 * s, PAPER)
    for i in range(4):
        y = cy + 34 * s - i * 16 * s
        line((cx - 5 * s, y), (cx + 5 * s, y - 8 * s), 5 * s, RED)


def gingerbread_man(cx, cy, s=1.0):
    """Little gingerbread figure, s ~ half-height/40."""
    oell(cx, cy - 26 * s, 13 * s, 13 * s, GINGER, 2.5)
    # arms and legs as thick strokes with ink underlay
    for w, c in ((17 * s, INK), (12 * s, GINGER)):
        line((cx - 22 * s, cy - 6 * s), (cx + 22 * s, cy - 6 * s), w, c)
        line((cx - 4 * s, cy + 12 * s), (cx - 13 * s, cy + 34 * s), w, c)
        line((cx + 4 * s, cy + 12 * s), (cx + 13 * s, cy + 34 * s), w, c)
    oell(cx, cy + 2 * s, 12 * s, 16 * s, GINGER, 2.5)
    disc(cx - 5 * s, cy - 29 * s, 2.2 * s, PAPER)
    disc(cx + 5 * s, cy - 29 * s, 2.2 * s, PAPER)
    arc(cx, cy - 24 * s, 6 * s, 0.25, math.pi - 0.25, 2.4 * s, PAPER)
    for i, c in enumerate((RED, GREEN, GOLD)):
        disc(cx, cy - 4 * s + i * 9 * s, 2.6 * s, c)
    # icing squiggles on limbs
    for dx in (-20, 20):
        disc(cx + dx * s, cy - 6 * s, 2.4 * s, PAPER)
    for dx in (-13, 13):
        disc(cx + dx * s, cy + 32 * s, 2.4 * s, PAPER)


def mince_pie(cx, cy, s=1.0):
    oell(cx, cy, 26 * s, 15 * s, (214, 158, 92), 3)
    ell(cx, cy - 3 * s, 20 * s, 10 * s, (226, 176, 108))
    star(cx, cy - 4 * s, 9 * s, (196, 132, 66))
    disc(cx, cy - 4 * s, 2.5 * s, RED)


def loaf(cx, cy, s=1.0, c=(222, 164, 96)):
    oell(cx, cy, 34 * s, 19 * s, c, 3)
    for dx in (-18, 0, 18):
        arc(cx + dx * s, cy - 8 * s, 8 * s, math.pi * 1.05, math.pi * 1.75,
            3.5 * s, (250, 224, 168))


def cupcake(cx, cy, s=1.0, frost=(250, 214, 220)):
    opoly([(cx - 20 * s, cy), (cx + 20 * s, cy),
           (cx + 14 * s, cy + 30 * s), (cx - 14 * s, cy + 30 * s)], RED, 3)
    for dx in (-10, 0, 10):
        line((cx + dx * s, cy + 3 * s), (cx + dx * 0.7 * s, cy + 27 * s),
             3 * s, PAPER)
    oell(cx, cy - 8 * s, 22 * s, 14 * s, frost, 3)
    oell(cx, cy - 20 * s, 14 * s, 10 * s, frost, 3)
    oell(cx, cy - 30 * s, 7 * s, 6 * s, frost, 2.5)
    oell(cx, cy - 38 * s, 5 * s, 5 * s, RED, 2)


def jar(cx, cy, s, fill, lid=RED):
    orrect(cx - 20 * s, cy - 26 * s, cx + 20 * s, cy + 26 * s, 8 * s,
           (232, 240, 238), 3)
    rrect(cx - 16 * s, cy - 6 * s, cx + 16 * s, cy + 22 * s, 6 * s, fill)
    rrect(cx - 22 * s, cy - 34 * s, cx + 22 * s, cy - 24 * s, 4 * s, lid)
    rect(cx - 12 * s, cy - 20 * s, cx - 7 * s, cy + 16 * s, (252, 252, 248))


def paw_print(cx, cy, s, c, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(dx, dy):
        return cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s

    x, y = rot(0, 4)
    ell(x, y, 9 * s, 7 * s, c)
    for dx, dy in ((-11, -5), (-4, -9), (4, -9), (11, -5)):
        x, y = rot(dx, dy)
        ell(x, y, 3.6 * s, 4.6 * s, c)


def steam(cx, cy, s=1.0):
    for dx in (-16, 0, 16):
        curve([(cx + dx * s, cy), (cx + (dx - 8) * s, cy - 22 * s),
               (cx + (dx + 8) * s, cy - 44 * s), (cx + dx * s, cy - 64 * s)],
              5 * s, (252, 250, 242))


def draw():
    # ---- room -------------------------------------------------------------
    vgrad(0, 0, 1024, 920, WALL_T, WALL_B)
    # subtle wall panels
    for x in range(64, 1024, 128):
        rect(x, 0, x + 3, 920, (44, 84, 68))
    rect(0, 856, 1024, 920, WOOD_D)            # skirting / wainscot base
    rect(0, 850, 1024, 858, WOOD)
    # checker floor
    for r in range(2):
        for i in range(10):
            c = (238, 226, 200) if (i + r) % 2 == 0 else (128, 52, 52)
            y0 = 920 + r * 52
            poly([(i * 112 - r * 28, y0), ((i + 1) * 112 - r * 28, y0),
                  ((i + 1) * 112 - (r + 1) * 28, y0 + 52),
                  (i * 112 - (r + 1) * 28, y0 + 52)], c)
    rect(0, 916, 1024, 922, INK)

    # warm glow pools (drawn before furniture, soft layered ellipses)
    for r, c in ((330, (70, 116, 88)), (260, (84, 128, 92)), (190, (100, 140, 96))):
        ell(512, 470, r, r * 0.82, c)
    for r, c in ((190, (120, 92, 62)), (140, (150, 104, 62)), (95, (186, 122, 64))):
        ell(178, 590, r, r * 0.8, c)

    # ---- snowy window, top left, with CLOSED sign -------------------------
    orrect(48, 84, 300, 348, 14, WOOD_D, 5)
    vgrad(62, 98, 286, 334, (24, 38, 78), (52, 74, 122))
    disc(238, 146, 26, (250, 240, 196))         # moon
    disc(226, 138, 22, (36, 54, 96))
    for sx, sy in ((92, 130), (140, 108), (180, 160), (110, 196),
                   (262, 210), (84, 250), (200, 116)):
        star(sx, sy, 6, SNOW)
    # snowy rooftops outside
    poly([(62, 334), (62, 292), (130, 262), (198, 292), (198, 334)], (44, 60, 104))
    poly([(170, 334), (170, 300), (232, 272), (286, 300), (286, 334)], (38, 52, 94))
    poly([(62, 292), (130, 262), (198, 292), (186, 292), (130, 270), (74, 292)], SNOW)
    poly([(170, 300), (232, 272), (286, 300), (274, 300), (232, 280), (182, 300)], SNOW)
    for wx, wy in ((104, 306), (150, 312), (222, 308)):
        rect(wx, wy, wx + 14, wy + 16, GOLD)
    # falling snow dots
    for i in range(46):
        sx = 70 + (i * 53) % 208
        sy = 106 + (i * 37) % 214
        disc(sx, sy, 2.6, SNOW)
    # window cross frame + sill with snow
    rect(168, 98, 180, 334, WOOD_D)
    rect(62, 208, 286, 220, WOOD_D)
    rrect(38, 340, 310, 362, 8, WOOD)
    ell(120, 342, 66, 12, SNOW)
    ell(238, 344, 52, 10, SNOW)
    # half-open blind at top
    for i in range(4):
        rect(62, 98 + i * 13, 286, 106 + i * 13, (238, 226, 198))
        rect(62, 106 + i * 13, 286, 108 + i * 13, (196, 178, 146))
    # hanging CLOSED sign (the secret: shop shut, cat still working)
    line((124, 220), (146, 252), 3, INK)
    line((224, 220), (202, 252), 3, INK)
    orrect(102, 252, 246, 302, 8, PAPER, 4)
    text("CLOSED", 174, 277, 3.7, RED_D)

    # wreath on the wall beside the window
    ring(356, 168, 52, 52, 26, GREEN_D)
    ring(356, 168, 52, 52, 14, GREEN)
    for i in range(10):
        a = i / 10 * 2 * math.pi
        disc(356 + 45 * math.cos(a), 168 + 45 * math.sin(a), 6, RED)
        disc(356 + 38 * math.cos(a + 0.3), 168 + 38 * math.sin(a + 0.3), 4, GOLD)
    # bow
    poly([(356, 216), (326, 200), (330, 232)], RED)
    poly([(356, 216), (386, 200), (382, 232)], RED)
    oell(356, 216, 9, 9, RED_D, 2.5)

    # ---- shelves, top right -----------------------------------------------
    for sy in (196, 316):
        rect(692, sy, 984, sy + 14, WOOD_D)
        rect(692, sy, 984, sy + 5, WOOD_L)
        poly([(716, sy + 14), (716, sy + 40), (742, sy + 14)], WOOD_D)
        poly([(934, sy + 14), (934, sy + 40), (960, sy + 14)], WOOD_D)
    jar(736, 162, 1.0, (226, 196, 150))
    jar(800, 162, 1.0, (196, 84, 72), GREEN)
    # gingerbread house on top shelf
    opoly([(858, 196), (858, 140), (902, 108), (946, 140), (946, 196)], GINGER, 4)
    poly([(846, 144), (902, 100), (958, 144), (946, 144), (902, 112), (858, 144)], PAPER)
    orrect(888, 158, 916, 196, 12, GINGER_D, 3)
    disc(910, 178, 3, GOLD)
    oell(902, 140, 10, 10, (250, 224, 150), 3)
    for dx in (-34, -12, 12, 34):
        disc(902 + dx, 128 - abs(dx) * 0.55, 5, RED if dx % 24 else GREEN)
    candy_cane(968, 150, 0.8)
    # lower shelf: pies, cupcakes, mugs
    mince_pie(736, 300, 1.05)
    mince_pie(792, 302, 0.9)
    cupcake(852, 282, 0.95)
    cupcake(906, 284, 0.85, (196, 226, 196))
    jar(960, 284, 0.85, (240, 220, 170), RED)

    # hanging pan and spoon left of the cat
    line((306, 296), (386, 296), 6, WOOD_D)
    line((332, 296), (332, 318), 4, INK)
    oell(332, 348, 27, 27, (84, 88, 96), 4)
    ell(332, 348, 18, 18, (116, 122, 132))
    line((374, 296), (374, 322), 4, INK)
    oell(374, 346, 13, 20, WOOD_L, 3.5)

    # ---- brick oven, left ---------------------------------------------------
    orrect(40, 392, 322, 812, 18, (150, 84, 66), 5)
    # brick courses
    for row, y in enumerate(range(416, 800, 34)):
        rect(46, y, 316, y + 3, (124, 66, 52))
        off = 34 if row % 2 else 0
        for x in range(70 + off, 316, 68):
            rect(x, y - 31, x + 3, y, (124, 66, 52))
    # chimney pipe
    orrect(150, 330, 196, 400, 8, (96, 92, 98), 4)
    rect(140, 322, 206, 336, (70, 66, 72))
    # arched mouth with fire
    poly([(86, 700), (86, 540)] +
         [(181 + 95 * math.cos(math.pi - i / 12 * math.pi),
           540 - 95 * math.sin(i / 12 * math.pi)) for i in range(13)] +
         [(276, 700)], INK)
    poly([(98, 692), (98, 546)] +
         [(181 + 83 * math.cos(math.pi - i / 12 * math.pi),
           546 - 83 * math.sin(i / 12 * math.pi)) for i in range(13)] +
         [(264, 692)], (66, 30, 22))
    vgrad(104, 560, 258, 690, (214, 96, 36), (120, 44, 24))
    ell(181, 640, 74, 46, (240, 140, 48))
    ell(181, 652, 52, 32, (252, 186, 72))
    # flames
    for fx, fh, fc in ((128, 74, (240, 120, 40)), (162, 104, (252, 164, 56)),
                       (196, 88, (240, 120, 40)), (228, 62, (252, 164, 56)),
                       (180, 70, (254, 214, 110))):
        poly([(fx - 17, 678), (fx - 6, 678 - fh * 0.55), (fx, 678 - fh),
              (fx + 8, 678 - fh * 0.5), (fx + 17, 678)], fc)
    # logs
    line((118, 684), (196, 668), 17, (92, 54, 34))
    line((168, 688), (248, 672), 17, (76, 44, 28))
    disc(118, 684, 8, (196, 150, 104))
    disc(248, 672, 8, (196, 150, 104))
    # tray of loaves inside the mouth, on the stone lip
    rect(92, 692, 270, 706, (88, 80, 78))
    loaf(140, 676, 0.78, (232, 176, 104))
    loaf(222, 676, 0.78, (222, 164, 96))
    # arch trim + keystone
    arc(181, 540, 102, math.pi, 2 * math.pi, 13, (196, 140, 104), ry=102)
    orrect(166, 424, 196, 462, 6, (196, 140, 104), 3.5)
    star(181, 443, 11, GOLD)
    # oven door leaning open + mitt on a hook
    opoly([(286, 560), (330, 586), (330, 742), (286, 716)], (70, 66, 72), 4)
    oell(308, 648, 15, 22, (52, 48, 54), 3)
    curve([(64, 452), (48, 492), (58, 528)], 4, INK)
    opoly([(44, 528), (78, 528), (84, 584), (76, 606), (48, 606), (40, 584)],
          RED, 4)
    rect(44, 528, 78, 544, PAPER)
    heart(62, 574, 13, PAPER)
    # firewood basket at oven base
    opoly([(58, 812), (70, 756), (168, 756), (182, 812)], WOOD_D, 4)
    for i, y in enumerate((772, 788, 802)):
        line((64 + i * 3, y), (176 - i * 3, y), 4, WOOD)
    line((84, 758), (108, 724), 15, (110, 70, 44))
    line((128, 758), (146, 720), 15, (92, 54, 34))
    disc(108, 724, 7, (196, 150, 104))
    disc(146, 720, 7, (196, 150, 104))

    # ---- baking rack, right -------------------------------------------------
    for x in (822, 966):
        rect(x, 420, x + 10, 824, (96, 92, 98))
    for i, ty in enumerate((452, 548, 644, 740)):
        rect(814, ty, 984, ty + 10, (130, 126, 132))
        rect(814, ty, 984, ty + 4, (172, 168, 176))
    # trays of bakes on the rack
    rect(832, 438, 968, 450, (88, 84, 90))
    gingerbread_man(868, 408, 0.72)
    gingerbread_man(928, 408, 0.72)
    rect(832, 534, 968, 546, (88, 84, 90))
    mince_pie(872, 522, 0.95)
    mince_pie(932, 522, 0.95)
    rect(832, 630, 968, 642, (88, 84, 90))
    loaf(876, 614, 0.9)
    loaf(940, 616, 0.72, (232, 176, 104))
    rect(832, 726, 968, 738, (88, 84, 90))
    cupcake(868, 700, 0.85)
    cupcake(924, 702, 0.78, (250, 226, 170))

    # ---- the cat (behind the counter, centre) -------------------------------
    CX = 512
    # tail curling out to the right, striped, tip up
    curve([(CX + 108, 700), (CX + 228, 684), (CX + 282, 612),
           (CX + 288, 528), (CX + 262, 486)], 40, INK)
    curve([(CX + 108, 700), (CX + 228, 684), (CX + 282, 612),
           (CX + 288, 528), (CX + 262, 486)], 30, ORANGE)
    for tx, ty, ta in ((CX + 284, 584, 0.4), (CX + 288, 540, 0.8),
                       (CX + 276, 504, 1.1)):
        line((tx - 13 * math.cos(ta), ty - 13 * math.sin(ta)),
             (tx + 13 * math.cos(ta), ty + 13 * math.sin(ta)), 9, ORANGE_D)
    ell(CX + 260, 484, 17, 17, CREAM)

    # body
    oell(CX, 648, 128, 118, ORANGE, 5)
    ell(CX, 676, 82, 88, CREAM)                  # belly (apron covers most)
    # apron
    opoly([(CX - 88, 566), (CX + 88, 566), (CX + 104, 742),
           (CX - 104, 742)], PAPER, 5)
    rect(CX - 88, 566, CX + 88, 584, (238, 226, 198))
    # apron pocket with a candy cane peeking out
    candy_cane(CX + 54, 636, 0.58, flip=-1)
    orrect(CX + 20, 642, CX + 88, 690, 8, (244, 234, 210), 4)
    heart(CX - 50, 626, 19, RED)
    # flour smears on the apron
    ell(CX - 62, 706, 26, 12, FLOUR)
    ell(CX + 30, 724, 20, 9, FLOUR)
    paw_print(CX - 30, 700, 0.8, (226, 214, 190), 0.4)
    # neckerchief
    poly([(CX - 62, 548), (CX + 62, 548), (CX, 612)], RED)
    for a, b in (((CX - 62, 548), (CX, 612)), ((CX + 62, 548), (CX, 612)),
                 ((CX - 62, 548), (CX + 62, 548))):
        line(a, b, 5, INK)
    oell(CX, 556, 15, 13, RED_D, 3.5)
    disc(CX - 30, 566, 4, PAPER)
    disc(CX + 28, 566, 4, PAPER)
    disc(CX, 584, 4, PAPER)

    # left arm (viewer right) holding the tray high
    curve([(CX + 96, 596), (CX + 168, 560), (CX + 196, 492)], 46, INK)
    curve([(CX + 96, 596), (CX + 168, 560), (CX + 196, 492)], 36, ORANGE)
    for sx, sy in ((CX + 150, 566), (CX + 182, 528)):
        line((sx - 12, sy + 10), (sx + 12, sy - 10), 8, ORANGE_D)
    # tray of gingerbread men
    ell(CX + 200, 468, 104, 20, INK)
    ell(CX + 200, 464, 100, 18, (196, 200, 206))
    ell(CX + 200, 462, 88, 14, (224, 228, 234))
    gingerbread_man(CX + 148, 424, 0.82)
    gingerbread_man(CX + 206, 416, 0.9)
    gingerbread_man(CX + 262, 426, 0.8)
    steam(CX + 206, 372, 0.85)
    # paw gripping tray edge
    oell(CX + 196, 484, 24, 17, ORANGE, 4)
    for dx in (-12, 0, 12):
        line((CX + 196 + dx, 474), (CX + 196 + dx, 486), 3.5, INK)
    ell(CX + 186, 476, 10, 6, FLOUR)             # flour on the paw

    # right arm (viewer left) raised to the mouth: "shh"
    curve([(CX - 96, 600), (CX - 158, 556), (CX - 120, 486),
           (CX - 52, 452)], 46, INK)
    curve([(CX - 96, 600), (CX - 158, 556), (CX - 120, 486),
           (CX - 52, 452)], 36, ORANGE)
    for sx, sy in ((CX - 142, 548), (CX - 128, 508)):
        line((sx - 12, sy - 8), (sx + 12, sy + 8), 8, ORANGE_D)

    # ears (one flattened in alarm)
    opoly([(CX - 104, 330), (CX - 128, 228), (CX - 34, 282)], ORANGE, 5)
    poly([(CX - 96, 314), (CX - 112, 252), (CX - 52, 288)], (244, 168, 168))
    opoly([(CX + 104, 330), (CX + 150, 262), (CX + 40, 278)], ORANGE, 5)
    poly([(CX + 96, 314), (CX + 128, 276), (CX + 58, 288)], (244, 168, 168))
    # holly sprig tucked by the upright ear
    holly(CX - 118, 246, 0.85)

    # head
    oell(CX, 392, 128, 112, ORANGE, 5)
    # tabby forehead stripes
    for dx, ln in ((-52, 30), (-18, 38), (18, 38), (52, 30)):
        curve([(CX + dx, 292), (CX + dx * 1.08, 292 + ln * 0.6),
               (CX + dx, 292 + ln)], 9, ORANGE_D)
    for sx, sy in ((CX - 116, 392), (CX + 116, 392)):
        line((sx - 14, sy), (sx + 14, sy + 4), 8, ORANGE_D)
        line((sx - 12, sy + 26), (sx + 12, sy + 30), 8, ORANGE_D)
    # cream muzzle
    ell(CX, 448, 66, 44, CREAM)
    ell(CX - 34, 436, 34, 28, CREAM)
    ell(CX + 34, 436, 34, 28, CREAM)
    # flour dust on nose bridge and cheek
    ell(CX + 8, 420, 20, 10, FLOUR)
    ell(CX - 78, 430, 18, 11, FLOUR)
    paw_print(CX + 84, 452, 0.55, FLOUR, -0.5)
    # wide caught-in-the-act eyes, glancing sideways toward the window
    for ex in (CX - 52, CX + 52):
        oell(ex, 384, 30, 36, PAPER, 4.5)
        ell(ex - 11, 390, 15, 20, (52, 120, 84))
        ell(ex - 12, 392, 8, 13, (30, 26, 24))
        disc(ex - 17, 380, 5.5, PAPER)
        disc(ex - 6, 402, 3, PAPER)
    # raised brows
    arc(CX - 52, 340, 30, math.pi * 1.12, math.pi * 1.88, 7, INK, ry=16)
    arc(CX + 52, 340, 30, math.pi * 1.12, math.pi * 1.88, 7, INK, ry=16)
    # nose and small "o" mouth behind the shushing paw
    poly([(CX - 13, 434), (CX + 13, 434), (CX, 448)], (226, 110, 118))
    line((CX - 13, 434), (CX + 13, 434), 4, INK)
    line((CX - 13, 434), (CX, 448), 4, INK)
    line((CX + 13, 434), (CX, 448), 4, INK)
    oell(CX + 26, 468, 10, 13, (120, 52, 48), 3.5)
    ell(CX + 26, 474, 6, 6, (226, 130, 130))
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-8, -14), (4, 0), (16, 14)):
            curve([(CX + sgn * 52, 442 + dy),
                   (CX + sgn * 108, 438 + dy + tilt * 0.5),
                   (CX + sgn * 158, 436 + dy + tilt)], 4, (250, 244, 230))
    # forearm crossing the cheek so the shushing paw connects to the arm
    curve([(CX - 118, 500), (CX - 84, 472), (CX - 38, 462)], 40, INK)
    curve([(CX - 118, 500), (CX - 84, 472), (CX - 38, 462)], 30, ORANGE)
    line((CX - 96, 472), (CX - 82, 492), 8, ORANGE_D)
    # shushing paw pressed vertically to the lips, one toe up
    oell(CX - 16, 466, 17, 27, ORANGE, 4.5)
    line((CX - 16, 442), (CX - 16, 462), 4, INK)
    line((CX - 26, 450), (CX - 26, 464), 3.5, INK)
    line((CX - 6, 450), (CX - 6, 464), 3.5, INK)
    ell(CX - 24, 484, 10, 7, FLOUR)

    # tilted chef hat
    poly([(CX - 78, 300), (CX + 84, 282), (CX + 88, 238), (CX - 72, 254)], PAPER)
    for a, b in (((CX - 78, 300), (CX + 84, 282)), ((CX - 72, 254), (CX + 88, 238)),
                 ((CX - 78, 300), (CX - 72, 254)), ((CX + 84, 282), (CX + 88, 238))):
        line(a, b, 5, INK)
    for hx, hy, hr in ((CX - 62, 238, 42), (CX - 8, 214, 50),
                       (CX + 48, 226, 44), (CX + 86, 252, 32)):
        oell(hx, hy, hr, hr * 0.86, PAPER, 5)
    rect(CX - 70, 252, CX + 86, 292, PAPER)      # band over puff bases
    poly([(CX - 78, 300), (CX + 84, 282), (CX + 86, 252), (CX - 72, 268)], PAPER)
    line((CX - 78, 300), (CX + 84, 282), 5, INK)
    line((CX - 72, 268), (CX + 86, 252), 4, (214, 200, 172))
    ell(CX + 30, 232, 24, 12, FLOUR)             # flour on the hat

    # ---- counter ------------------------------------------------------------
    # front panel
    orrect(252, 716, 820, 924, 10, WOOD, 5)
    for x in range(292, 820, 66):
        rect(x, 724, x + 4, 916, WOOD_D)
    rect(252, 716, 820, 730, WOOD_L)
    # glass display inset with pies
    orrect(292, 812, 560, 902, 8, (206, 230, 228), 4)
    rect(292, 812, 560, 826, (236, 248, 246))
    mince_pie(352, 864, 0.95)
    mince_pie(436, 866, 0.9)
    cupcake(512, 840, 0.8, (250, 214, 220))
    line((316, 892), (392, 822), 9, (240, 250, 248))
    line((420, 894), (478, 824), 6, (240, 250, 248))
    # hanging plaque naming the shop
    line((618, 730), (640, 752), 3.5, INK)
    line((782, 730), (760, 752), 3.5, INK)
    orrect(582, 752, 816, 812, 10, (84, 52, 40), 4)
    text("PAW & CRUMB", 699, 782, 3.1, (250, 226, 168))
    holly(598, 764, 0.5)
    holly(800, 764, 0.5)
    # counter top slab
    orrect(228, 684, 844, 722, 10, WOOD_L, 5)
    rect(228, 684, 844, 696, (214, 164, 112))
    # flour dusted all over the counter top
    for fx, fr in ((306, 40), (356, 26), (470, 34), (566, 42),
                   (652, 30), (724, 38), (796, 28)):
        ell(fx, 704, fr, 9, (246, 238, 218))
        ell(fx + 14, 698, fr * 0.55, 6, FLOUR)
    paw_print(372, 702, 0.85, (214, 196, 168), 0.3)
    paw_print(452, 706, 0.85, (214, 196, 168), -0.2)
    paw_print(648, 704, 0.85, (214, 196, 168), 0.5)
    # dough being rolled, rolling pin, piping bag, bowl
    oell(438, 692, 62, 17, (248, 232, 196), 3.5)
    ell(438, 690, 46, 11, (252, 240, 212))
    line((352, 664), (524, 648), 26, INK)
    line((352, 664), (524, 648), 18, WOOD_L)
    line((322, 668), (354, 664), 13, WOOD_D)
    line((522, 648), (554, 644), 13, WOOD_D)
    # piping bag with icing
    opoly([(586, 626), (640, 652), (598, 694)], PAPER, 4)
    line((592, 638), (622, 654), 6, RED)
    line((596, 656), (616, 668), 5, (226, 214, 192))
    poly([(598, 694), (612, 700), (604, 682)], (170, 176, 186))
    gingerbread_man(648, 678, 0.42)
    disc(604, 704, 6, PAPER)
    curve([(604, 708), (620, 716), (640, 708)], 5, PAPER)
    # mixing bowl with batter and spoon
    poly([(258, 652), (342, 652), (326, 694), (274, 694)], RED)
    for a, b in (((258, 652), (342, 652)), ((258, 652), (274, 694)),
                 ((342, 652), (326, 694)), ((274, 694), (326, 694))):
        line(a, b, 4.5, INK)
    ell(300, 652, 42, 11, (250, 236, 200))
    ell(300, 650, 42, 10, INK)
    ell(300, 649, 38, 8, (250, 236, 200))
    line((318, 648), (356, 606), 11, WOOD_D)
    oell(360, 602, 11, 15, WOOD_L, 3.5)
    # gingerbread house + candy jar on the counter right
    opoly([(716, 684), (716, 624), (758, 594), (800, 624), (800, 684)], GINGER, 4)
    poly([(706, 628), (758, 588), (810, 628), (800, 628), (758, 600), (716, 628)], PAPER)
    orrect(744, 646, 772, 684, 12, GINGER_D, 3)
    oell(758, 628, 9, 9, (250, 224, 150), 3)
    for dx in (-30, 30):
        oell(758 + dx, 648, 10, 12, (250, 224, 150), 3)
    for dx, c in ((-36, RED), (-12, GREEN), (12, GOLD), (36, RED)):
        disc(758 + dx, 618 - abs(dx) * 0.5, 5, c)
    # stacked plates + a lone mince pie, left of the bowl
    for i in range(3):
        ell(262, 700 - i * 9, 34, 9, INK)
        ell(262, 698 - i * 9, 32, 8, PAPER)
    mince_pie(262, 676, 0.8)

    # stool peeking out left of the counter, cat's foot on it
    orrect(192, 798, 270, 820, 8, RED, 4)
    rect(202, 820, 216, 920, WOOD_L)
    rect(246, 820, 260, 920, WOOD_L)
    rect(202, 866, 260, 878, WOOD_L)
    line((202, 820), (202, 920), 3.5, INK)
    line((260, 820), (260, 920), 3.5, INK)
    curve([(300, 742), (262, 770), (238, 796)], 34, INK)
    curve([(300, 742), (262, 770), (238, 796)], 25, ORANGE)
    oell(232, 798, 24, 13, ORANGE, 4)
    for dx in (-12, 0, 12):
        line((232 + dx, 790), (232 + dx, 800), 3.5, INK)
    ell(224, 790, 10, 6, FLOUR)

    # flour sack with a mouse accomplice, front right
    opoly([(862, 924), (872, 836), (900, 812), (940, 812), (964, 836),
           (972, 924)], (226, 206, 172), 5)
    ell(920, 820, 34, 14, FLOUR)
    ell(920, 816, 24, 10, PAPER)
    heart(920, 880, 22, RED)
    paw_print(920, 880, 0.7, PAPER, 0.2)
    # mouse peeking over the sack rim, tiny Santa hat, holding a cookie
    oell(884, 796, 17, 17, (168, 162, 170), 3.5)
    ell(884, 796, 9, 9, (244, 196, 196))
    oell(916, 792, 17, 17, (168, 162, 170), 3.5)
    ell(916, 792, 9, 9, (244, 196, 196))
    oell(900, 812, 24, 20, (178, 172, 180), 4)
    ell(900, 822, 13, 10, (240, 236, 238))
    disc(890, 808, 3.6, INK)
    disc(910, 808, 3.6, INK)
    disc(891, 806, 1.4, PAPER)
    disc(911, 806, 1.4, PAPER)
    disc(900, 818, 4, (226, 130, 140))
    for sgn in (-1, 1):
        line((900 + sgn * 12, 818), (900 + sgn * 34, 812), 2.5, PAPER)
        line((900 + sgn * 12, 822), (900 + sgn * 34, 824), 2.5, PAPER)
    poly([(882, 792), (918, 790), (934, 752)], RED)
    line((882, 792), (918, 790), 4, INK)
    line((918, 790), (934, 752), 4, INK)
    rect(878, 788, 922, 800, PAPER)
    disc(936, 750, 9, PAPER)
    # cookie in its paws
    oell(900, 844, 17, 17, (214, 158, 92), 3.5)
    for dx, dy in ((-7, -5), (6, -8), (0, 4), (-8, 7), (8, 6)):
        disc(900 + dx, 844 + dy, 3, GINGER_D)
    ell(880, 838, 8, 6, (178, 172, 180))
    ell(920, 838, 8, 6, (178, 172, 180))

    # flour paw-print trail across the floor to the counter
    for i, (fx, fy, fa) in enumerate(((120, 986, 0.5), (210, 962, 0.2),
                                      (306, 988, 0.6), (404, 960, 0.1),
                                      (512, 986, 0.5), (624, 958, 0.2),
                                      (728, 984, 0.6))):
        paw_print(fx, fy, 1.0, (250, 244, 228), fa)
    ell(170, 1002, 60, 12, FLOUR)
    ell(680, 1006, 72, 12, FLOUR)

    # ---- garland + string lights across the top -----------------------------
    for gx0, gx1, sag in ((0, 360, 64), (340, 700, 76), (680, 1024, 64)):
        pts = [(gx0 + (gx1 - gx0) * i / 24,
                18 + sag * math.sin(math.pi * i / 24)) for i in range(25)]
        curve(pts, 9, GREEN_D)
        curve(pts, 5, GREEN)
        for i in range(1, 12):
            t = i / 12
            bx = gx0 + (gx1 - gx0) * t
            by = 18 + sag * math.sin(math.pi * t)
            line((bx, by), (bx, by + 14), 3.5, INK)
            c = (RED, GOLD, (96, 180, 240), (250, 150, 190), GREEN)[i % 5]
            ell(bx, by + 24, 13, 13, tuple(min(255, v + 60) for v in c))
            oell(bx, by + 24, 8.5, 10, c, 2.5)
            disc(bx - 3, by + 20, 2.6, PAPER)
        for i in range(6):
            t = (i + 0.5) / 6
            bx = gx0 + (gx1 - gx0) * t
            by = 18 + sag * math.sin(math.pi * t)
            disc(bx, by + 6, 5, RED)
    # clock at midnight, drawn over the garland so the time reads
    oell(648, 150, 47, 47, PAPER, 6, WOOD_D)
    ring(648, 150, 47, 47, 7, WOOD)
    for i in range(12):
        a = i / 12 * 2 * math.pi
        disc(648 + 37 * math.cos(a), 150 + 37 * math.sin(a),
             4 if i % 3 == 0 else 2.4, INK)
    line((648, 150), (648, 120), 6, INK)
    line((648, 150), (648, 128), 9, INK)
    disc(648, 150, 6, RED)
    holly(648, 96, 0.8)

    rect(0, 0, 1024, 6, INK)
    rect(0, 1018, 1024, 1024, INK)
    rect(0, 0, 6, 1024, INK)
    rect(1018, 0, 1024, 1024, INK)


def encode_png():
    # box downsample 2x -> 1024x1024 RGB
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for k in range(3):
                raw.append((px[i0 + k] + px[i0 + 3 + k] +
                            px[i1 + k] + px[i1 + 3 + k] + 2) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw()
    data = encode_png()
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)
    try:
        beside = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "entry.png")
        with open(beside, "wb") as f:
            f.write(data)
    except OSError:
        pass


if __name__ == "__main__":
    main()
