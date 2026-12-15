# SPDX-License-Identifier: MIT
"""Loaf Achieved: a flour-dusted robot hoists its first lopsided sourdough.

Pure-stdlib renderer: draws the scene at 2x with simple shape primitives,
box-downsamples to 1024x1024, and writes a PNG to /output/entry.png.
"""
import math
import os
import random
import struct
import zlib

S = 2                 # supersampling factor
W = H = 1024 * S
buf = bytearray(W * H * 3)
rng = random.Random(20261215)

INK = (74, 44, 32)    # warm brown outline


def _span(y, x0, x1, color, alpha):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(color) * n
    else:
        r, g, b = color
        a = alpha / 255.0
        ia = 1.0 - a
        for _ in range(n):
            buf[i] = int(r * a + buf[i] * ia)
            buf[i + 1] = int(g * a + buf[i + 1] * ia)
            buf[i + 2] = int(b * a + buf[i + 2] * ia)
            i += 3


def ell(cx, cy, rx, ry, color, alpha=255):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), color, alpha)


def rrect(x, y, w, h, r, color, alpha=255):
    x, y, w, h, r = x * S, y * S, w * S, h * S, r * S
    for yy in range(int(y), int(y + h) + 1):
        dy = 0
        if yy < y + r:
            dy = (y + r) - yy
        elif yy > y + h - r:
            dy = yy - (y + h - r)
        inset = 0
        if dy:
            inset = r - math.sqrt(max(0.0, r * r - dy * dy))
        _span(yy, int(x + inset), int(x + w - inset), color, alpha)


def poly(pts, color, alpha=255):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), color, alpha)


def line(x1, y1, x2, y2, w, color, alpha=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(steps + 1):
        t = i / steps
        ell(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, w, color, alpha=255):
    steps = max(8, int(abs(a1 - a0) * 40))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, color, alpha)
        prev = p


def blob(cx, cy, rx, ry, wobble, color, alpha=255, phase=0.0):
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        k = 1 + wobble * math.sin(3 * a + phase) + 0.5 * wobble * math.sin(5 * a + 1.7)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    poly(pts, color, alpha)


def outlined_ell(cx, cy, rx, ry, color, ow=5):
    ell(cx, cy, rx + ow, ry + ow, INK)
    ell(cx, cy, rx, ry, color)


def puff(cx, cy, r, color=(255, 252, 245), alpha=235):
    for dx, dy, k in [(0, 0, 1.0), (-0.75, 0.25, 0.72), (0.75, 0.25, 0.72),
                      (-0.4, -0.45, 0.66), (0.45, -0.4, 0.62), (0, 0.45, 0.8)]:
        ell(cx + dx * r, cy + dy * r, r * k, r * k * 0.82, color, alpha)


def splat(cx, cy, r, alpha=230):
    blob(cx, cy, r, r * 0.7, 0.35, (255, 253, 248), alpha, phase=cx * 0.01)
    for _ in range(7):
        a = rng.uniform(0, 6.28)
        d = rng.uniform(1.1, 1.9) * r
        ell(cx + d * math.cos(a), cy + d * math.sin(a) * 0.7,
            rng.uniform(2, 5), rng.uniform(2, 4), (255, 253, 248), alpha)


# ---------------------------------------------------------------- background
for y in range(H):
    t = y / H
    top, bot = (252, 226, 182), (238, 172, 122)
    c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    _span(y, 0, W - 1, c, 255)
# soft sun glow, upper left
for r, a in [(430, 26), (330, 30), (240, 34)]:
    ell(180, 190, r, r, (255, 244, 205), a)
# wall tiles (subtle)
for gx in range(64, 1024, 128):
    line(gx, 0, gx, 800, 3, (255, 255, 255), 36)
for gy in range(96, 800, 128):
    line(0, gy, 1024, gy, 3, (255, 255, 255), 30)

# arched window, left
rrect(66, 92, 218, 330, 100, INK)
rrect(76, 102, 198, 310, 92, (255, 238, 196))
ell(150, 205, 46, 46, (255, 205, 110))                      # sun
puff(122, 344, 24, (255, 250, 235), 210)
puff(205, 372, 16, (255, 250, 235), 180)
line(175, 110, 175, 405, 10, INK)
line(80, 258, 270, 258, 10, INK)
# gingham curtain valance
for i in range(6):
    ell(92 + i * 34, 112, 22, 26, (214, 96, 84) if i % 2 else (232, 128, 110))

# shelf, right, with jars
rrect(742, 238, 248, 20, 8, INK)
rrect(746, 242, 240, 12, 6, (166, 104, 66))
for jx, jc, jh in [(772, (240, 196, 120), 74), (838, (196, 222, 200), 92),
                   (908, (244, 176, 150), 66)]:
    rrect(jx - 27, 238 - jh, 54, jh, 12, INK)
    rrect(jx - 22, 243 - jh, 44, jh - 10, 9, jc)
    rrect(jx - 24, 232 - jh, 48, 16, 6, (150, 92, 58))
    ell(jx, 238 - jh / 2, 13, 16, (255, 255, 255), 110)
# hanging utensils
line(790, 300, 790, 368, 7, INK)
ell(790, 388, 17, 24, (196, 202, 208))
ell(790, 388, 17, 24, INK, 0)
line(862, 300, 862, 360, 7, INK)
rrect(846, 360, 32, 44, 8, (196, 202, 208))
line(934, 300, 934, 372, 7, INK)
ell(934, 392, 20, 20, (232, 170, 96))

# bunting across the top
arc(512, -430, 640, 500, 0.55, 2.59, 5, INK, 200)
flag_cols = [(214, 96, 84), (240, 196, 110), (122, 184, 164), (244, 176, 150)]
for i in range(9):
    a = 0.72 + i * 0.213
    fx, fy = 512 + 640 * math.cos(a), -430 + 500 * math.sin(a)
    poly([(fx - 26, fy), (fx + 26, fy), (fx, fy + 52)], flag_cols[i % 4])

# counter
poly([(0, 806), (1024, 806), (1024, 1024), (0, 1024)], (168, 106, 68))
poly([(0, 806), (1024, 806), (1024, 838), (0, 838)], (196, 134, 88))
line(0, 806, 1024, 806, 7, INK)
for gx in range(90, 1024, 170):
    line(gx, 850, gx - 26, 1024, 5, (140, 86, 52), 160)
ell(512, 905, 330, 46, (90, 52, 34), 70)                    # robot shadow

# tipped flour sack, left of robot
poly([(128, 880), (150, 782), (238, 762), (268, 856), (240, 892), (150, 896)], INK)
poly([(138, 874), (158, 792), (232, 774), (256, 850), (234, 882), (156, 886)],
     (238, 222, 192))
poly([(158, 792), (232, 774), (244, 812), (168, 828)], (250, 244, 228))
line(164, 812, 240, 796, 6, (196, 160, 116))
# wheat stalk printed on the sack
line(198, 874, 198, 832, 5, (196, 138, 74))
for wy in (838, 850, 862):
    line(198, wy, 182, wy - 12, 5, (214, 160, 90))
    line(198, wy, 214, wy - 12, 5, (214, 160, 90))
splat(292, 886, 52)
splat(96, 912, 34)
# mixing bowl, right
poly([(796, 838), (952, 838), (922, 918), (826, 918)], INK)
poly([(806, 846), (942, 846), (916, 908), (832, 908)], (122, 184, 164))
ell(874, 842, 78, 17, INK)
ell(874, 842, 70, 12, (250, 240, 218))
line(902, 838, 958, 772, 13, (196, 134, 88))                 # spoon
ell(964, 762, 17, 23, (196, 134, 88))
splat(874, 934, 40)
# rolling pin
line(120, 958, 300, 930, 34, INK)
line(120, 958, 300, 930, 26, (222, 178, 128))
line(96, 962, 128, 956, 15, (150, 92, 58))
line(292, 932, 326, 926, 15, (150, 92, 58))
splat(210, 946, 30, 180)

# ------------------------------------------------------------------- robot
# legs / feet (tiptoe with effort)
line(452, 828, 440, 884, 34, INK)
line(452, 828, 440, 884, 25, (96, 158, 152))
line(574, 828, 590, 884, 34, INK)
line(574, 828, 590, 884, 25, (96, 158, 152))
outlined_ell(428, 896, 52, 22, (214, 96, 84))
outlined_ell(604, 896, 52, 22, (214, 96, 84))
splat(428, 888, 22, 200)
splat(604, 888, 18, 200)

# body: round teal belly in a flour-dusted apron
outlined_ell(512, 712, 158, 142, (110, 184, 174), 6)
ell(462, 640, 66, 88, (150, 214, 200), 130)                 # sheen
# apron
poly([(428, 618), (596, 618), (636, 822), (388, 822)], INK)
poly([(438, 628), (586, 628), (622, 812), (402, 812)], (252, 246, 232))
line(438, 628, 586, 628, 8, (214, 96, 84))
rrect(468, 726, 88, 62, 12, (244, 226, 198))                # pocket
line(468, 726, 556, 726, 6, (214, 150, 110))
line(512, 726, 512, 788, 5, (222, 190, 150))
splat(470, 676, 34)
splat(566, 700, 26)
splat(512, 790, 30, 210)
splat(430, 762, 20)
# neckerchief
poly([(452, 596), (572, 596), (512, 652)], INK)
poly([(462, 600), (562, 600), (512, 642)], (214, 96, 84))
ell(512, 602, 17, 15, (190, 74, 64))

# arms raised, straining up to the board
for sx, hx, hy in [(392, 338, 352), (632, 688, 338)]:
    ex, ey = (sx + hx) / 2 + ( -26 if sx < 512 else 26), (640 + hy) / 2
    line(sx, 640, ex, ey, 46, INK)
    line(sx, 640, ex, ey, 36, (110, 184, 174))
    line(ex, ey, hx, hy, 42, INK)
    line(ex, ey, hx, hy, 32, (110, 184, 174))
    ell(ex, ey, 24, 24, INK)
    ell(ex, ey, 18, 18, (240, 196, 110))                    # elbow joint
    outlined_ell(hx, hy, 30, 26, (250, 240, 220), 5)        # mitten hand
    splat(hx, hy - 6, 18, 220)

# head
outlined_ell(512, 486, 150, 124, (250, 240, 220), 6)
ell(448, 420, 74, 52, (255, 252, 240), 150)                 # sheen
# ear caps
outlined_ell(362, 492, 26, 38, (240, 196, 110), 5)
outlined_ell(662, 492, 26, 38, (240, 196, 110), 5)
ell(362, 492, 11, 18, (214, 150, 84))
ell(662, 492, 11, 18, (214, 150, 84))
# little chef-hat puff of flour where an antenna would be
puff(512, 372, 34)
# face plate
outlined_ell(512, 500, 116, 92, (84, 62, 66), 4)
ell(466, 448, 58, 34, (255, 255, 255), 42)
# left eye: big, glowing, hopeful (looking up at the loaf)
ell(458, 486, 34, 42, (255, 214, 120))
ell(458, 486, 34, 42, (255, 170, 80), 90)
ell(458, 472, 17, 22, (74, 44, 32))
ell(450, 458, 8, 11, (255, 255, 255))
ell(468, 490, 4, 6, (255, 255, 255), 220)
# right eye: squinting shut with pride
arc(566, 492, 32, 26, math.pi * 1.08, math.pi * 1.92, 11, (255, 214, 120))
# proud raised brow over the open eye
arc(458, 446, 36, 20, math.pi * 1.15, math.pi * 1.85, 9, (255, 240, 210))
# open delighted mouth
poly([(482, 532), (542, 532), (530, 566), (512, 574), (494, 566)], (120, 52, 48))
ell(512, 560, 17, 10, (232, 128, 120))
rrect(494, 531, 36, 9, 4, (255, 252, 245))
# cheeks
ell(404, 540, 26, 16, (244, 150, 130), 190)
ell(620, 540, 26, 16, (244, 150, 130), 190)
# flour all over the face and head
splat(420, 404, 30)
splat(612, 420, 24)
splat(560, 388, 20, 210)
splat(392, 520, 16, 200)
ell(512, 372, 60, 16, (255, 253, 248), 200)

# ------------------------------------------------------------- board + loaf
# wooden board, tilted, loaf sliding toward the low (right) end
poly([(300, 330), (724, 300), (732, 336), (308, 368)], INK)
poly([(308, 334), (718, 306), (724, 330), (314, 358)], (196, 134, 88))
line(330, 344, 700, 318, 5, (164, 104, 64), 170)
splat(380, 332, 26, 200)
splat(660, 316, 20, 200)

# lopsided sourdough: tall dome left, sagging lobe drooping off the right
blob(548, 238, 196, 108, 0.05, INK, phase=0.6)
blob(548, 236, 188, 101, 0.05, (206, 138, 74), phase=0.6)
blob(500, 214, 150, 82, 0.05, (228, 166, 96), phase=0.6)
blob(462, 192, 104, 56, 0.05, (242, 192, 124), phase=0.6)
# drooping lobe sagging over the board's edge, still one loaf
blob(682, 270, 84, 70, 0.07, INK, phase=2.1)
blob(682, 268, 77, 63, 0.07, (218, 152, 86), phase=2.1)
blob(660, 246, 50, 38, 0.07, (238, 184, 116), phase=2.1)
# scoring: diagonal leaf cuts opening along the dome
for sx, sy in [(428, 210), (512, 186), (594, 200)]:
    poly([(sx - 44, sy + 14), (sx + 30, sy - 22), (sx + 46, sy - 16),
          (sx - 28, sy + 22)], (252, 238, 210))
    line(sx - 40, sy + 16, sx + 40, sy - 18, 5, (190, 122, 64))
# flour dusting on the crust
splat(470, 158, 30, 190)
splat(600, 168, 24, 180)
splat(712, 252, 18, 190)
# steam curls, one shaped like a heart-ish swirl
for sx, sy, ph in [(420, 96, 0.0), (560, 78, 2.0), (676, 104, 4.0)]:
    pts = [(sx + 20 * math.sin(ph + t * 2.6), sy - t * 62) for t in
           [i / 24 for i in range(25)]]
    for p, q in zip(pts, pts[1:]):
        line(p[0], p[1], q[0], q[1], 9, (255, 252, 245), 175)

# flour clouds bursting around the triumph + falling dust
puff(252, 330, 40)
puff(796, 300, 36)
puff(272, 548, 32, alpha=200)
puff(760, 536, 34, alpha=200)
puff(512, 150, 30, alpha=170)
for _ in range(150):
    x, y = rng.uniform(210, 820), rng.uniform(90, 760)
    r = rng.uniform(2, 5.5)
    ell(x, y, r, r, (255, 253, 248), rng.randint(90, 210))
# sparkles of pride
for sx, sy, sr in [(250, 190, 20), (800, 150, 24), (838, 420, 18), (196, 430, 16)]:
    poly([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28), (sx + sr, sy),
          (sx + sr * 0.28, sy + sr * 0.28), (sx, sy + sr),
          (sx - sr * 0.28, sy + sr * 0.28), (sx - sr, sy),
          (sx - sr * 0.28, sy - sr * 0.28)], (255, 214, 110))

# caption ribbon: the punchline, in hand-drawn stroke letters
GLYPHS = {
    "L": [[(0, 0), (0, 1), (0.8, 1)]],
    "O": [[(0.5, 0), (0.9, 0.15), (1, 0.5), (0.9, 0.85), (0.5, 1),
           (0.1, 0.85), (0, 0.5), (0.1, 0.15), (0.5, 0)]],
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.62), (0.76, 0.62)]],
    "F": [[(0.85, 0), (0, 0), (0, 1)], [(0, 0.45), (0.68, 0.45)]],
    "C": [[(0.92, 0.18), (0.55, 0), (0.14, 0.14), (0, 0.5), (0.14, 0.86),
           (0.55, 1), (0.92, 0.82)]],
    "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.15, 0), (0.85, 0)], [(0.15, 1), (0.85, 1)]],
    "E": [[(0.85, 0), (0, 0), (0, 1), (0.85, 1)], [(0, 0.5), (0.68, 0.5)]],
    "V": [[(0, 0), (0.5, 1), (1, 0)]],
    "D": [[(0, 0), (0, 1)], [(0, 0), (0.55, 0.04), (0.95, 0.3), (0.95, 0.7),
                               (0.55, 0.96), (0, 1)]],
    "!": [[(0.5, 0), (0.5, 0.68)]],
    " ": [],
}
poly([(262, 946), (762, 946), (800, 976), (762, 1006), (262, 1006),
      (224, 976)], INK)
poly([(270, 952), (754, 952), (786, 976), (754, 1000), (270, 1000),
      (238, 976)], (214, 96, 84))
word = "LOAF ACHIEVED!"
cw, chh, x0, y0 = 30, 34, 512 - len(word) * 17, 959
for n, ch in enumerate(word):
    for stroke in GLYPHS[ch]:
        for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
            line(x0 + n * 34 + ax * cw, y0 + ay * chh,
                 x0 + n * 34 + bx * cw, y0 + by * chh, 7, (255, 246, 226))
    if ch == "!":
        ell(x0 + n * 34 + 15, y0 + 32, 4.5, 4.5, (255, 246, 226))
splat(252, 940, 10, 200)
splat(782, 1012, 9, 200)

# ------------------------------------------------------------- downsample+PNG
out = bytearray(1024 * 1024 * 3)
for y in range(1024):
    r0 = (2 * y) * W * 3
    r1 = (2 * y + 1) * W * 3
    o = y * 1024 * 3
    for x in range(1024):
        i0 = r0 + 6 * x
        i1 = r1 + 6 * x
        out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) >> 2
        out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) >> 2
        out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) >> 2
        o += 3
raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072]) for y in range(1024))


def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", len(png), "bytes, 1024x1024")
