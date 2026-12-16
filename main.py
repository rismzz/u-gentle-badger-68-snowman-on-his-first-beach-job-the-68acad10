#!/usr/bin/env python3
"""Snowman on his first beach job: the melting ice cream seller.

Stdlib-only procedural illustration, rendered at 2x and box-downsampled
to a 1024x1024 PNG written to /output/entry.png.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
S = 2                      # supersample factor
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def blend(x, y, col, a=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        else:
            buf[i] = int(buf[i] * (1 - a) + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def rect(x0, y0, x1, y1, col, a=1.0):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    for y in range(max(0, y0), min(CH, y1)):
        base = y * CW * 3
        for x in range(max(0, x0), min(CW, x1)):
            i = base + x * 3
            if a >= 1.0:
                buf[i], buf[i + 1], buf[i + 2] = col
            else:
                buf[i] = int(buf[i] * (1 - a) + col[0] * a)
                buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
                buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry) + 1
    for y in range(max(0, y0), min(CH, y1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = int(cx - dx), int(cx + dx) + 1
        base = y * CW * 3
        for x in range(max(0, x0), min(CW, x1)):
            i = base + x * 3
            if a >= 1.0:
                buf[i], buf[i + 1], buf[i + 2] = col
            else:
                buf[i] = int(buf[i] * (1 - a) + col[0] * a)
                buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
                buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def poly(points, col, a=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys)) + 1
    n = len(pts)
    for y in range(max(0, y0), min(CH, y1)):
        nodes = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            xa, xb = int(nodes[k]), int(nodes[k + 1]) + 1
            for x in range(max(0, xa), min(CW, xb)):
                blend(x, y, col, a)


def thick_line(x0, y0, x1, y1, w, col, a=1.0):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col, a)


def arc_dots(cx, cy, r, a0, a1, w, col, squash=1.0):
    steps = max(8, int(abs(a1 - a0) * r))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(t), cy + r * squash * math.sin(t), w / 2, col)


def vgrad(y0, y1, top, bottom):
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, (y1 - y0))
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        rect(0, y, W, y + 1, col)


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for c in range(3):
                raw.append((buf[i0 + c] + buf[i0 + 3 + c] +
                            buf[i1 + c] + buf[i1 + 3 + c]) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


FONT = {
    "I": ["111", "010", "010", "010", "111"],
    "C": ["011", "100", "100", "100", "011"],
    "E": ["111", "100", "110", "100", "111"],
    "R": ["110", "101", "110", "101", "101"],
    "A": ["010", "101", "111", "101", "101"],
    "M": ["101", "111", "111", "101", "101"],
    "D": ["110", "101", "101", "101", "110"],
    "Y": ["101", "101", "010", "010", "010"],
    "1": ["010", "110", "010", "010", "111"],
    "!": ["010", "010", "010", "000", "010"],
    " ": ["000", "000", "000", "000", "000"],
}


def text(cx, cy, s, px, col):
    w = len(s) * 4 * px - px
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    rect(x + c * px, cy + r * px,
                         x + (c + 1) * px - 1, cy + (r + 1) * px - 1, col)
        x += 4 * px
    return w


# palette
INK = (24, 42, 74)
WHITE = (255, 255, 255)
SNOW = (248, 252, 255)
SNOW_SH = (186, 220, 245)
RED = (232, 48, 64)
PINK = (255, 140, 175)
ORANGE = (245, 124, 22)
YELLOW = (255, 205, 40)
TEAL = (10, 160, 175)
BROWN = (122, 74, 38)
CREAM = (255, 243, 214)


def main():
    # sky, sun, clouds
    vgrad(0, 540, (38, 165, 245), (190, 238, 255))
    for ang in range(0, 360, 30):  # sun rays
        a = math.radians(ang)
        thick_line(880 + 92 * math.cos(a), 128 + 92 * math.sin(a),
                   880 + 128 * math.cos(a), 128 + 128 * math.sin(a), 13, YELLOW)
    circle(880, 128, 84, YELLOW)
    circle(880, 128, 84, (255, 225, 110), 0.35)
    circle(852, 116, 10, INK)
    circle(908, 116, 10, INK)
    arc_dots(880, 132, 34, math.radians(25), math.radians(155), 9, INK)
    circle(826, 146, 14, (255, 160, 90), 0.8)
    circle(934, 146, 14, (255, 160, 90), 0.8)
    for cx, cy, s in [(170, 120, 1.0), (470, 80, 0.75), (660, 170, 0.6)]:
        ellipse(cx, cy, 95 * s, 34 * s, WHITE, 0.95)
        ellipse(cx - 45 * s, cy + 8 * s, 60 * s, 26 * s, WHITE, 0.95)
        ellipse(cx + 50 * s, cy + 8 * s, 65 * s, 28 * s, WHITE, 0.95)
        ellipse(cx, cy - 24 * s, 55 * s, 30 * s, WHITE, 0.95)
    for gx, gy in [(300, 210), (390, 250), (120, 300)]:  # gulls
        arc_dots(gx - 18, gy, 20, math.radians(200), math.radians(330), 6, INK)
        arc_dots(gx + 18, gy, 20, math.radians(210), math.radians(340), 6, INK)
    # sea and sand
    vgrad(500, 700, (16, 178, 190), (8, 130, 170))
    rect(0, 496, W, 506, (220, 250, 255))
    for wy, off in [(545, 0), (590, 90), (635, 40)]:
        for wx in range(-40 + off, W, 190):
            arc_dots(wx + 45, wy, 45, math.radians(180), math.radians(360),
                     7, (200, 245, 255), squash=0.32)
    ellipse(150, 560, 55, 13, RED)          # distant sailboat hull
    poly([(150, 552), (150, 478), (196, 552)], WHITE)
    poly([(142, 552), (142, 492), (112, 552)], (255, 214, 90))
    thick_line(150, 552, 150, 472, 6, BROWN)
    vgrad(692, 1024, (255, 224, 150), (244, 190, 105))
    ellipse(512, 700, 560, 26, (255, 240, 200))   # foam edge
    for i in range(260):                     # sand speckles, deterministic
        sx = (i * 173 + 41) % 1024
        sy = 725 + (i * 97 + 13) % 285
        ellipse(sx, sy, 5, 2.5, (222, 168, 92), 0.7)
    # ice cream cart (right)
    ellipse(800, 928, 210, 26, (214, 158, 82), 0.85)      # cart shadow
    thick_line(648, 640, 648, 470, 10, BROWN)              # awning poles
    thick_line(952, 640, 952, 470, 10, BROWN)
    for i in range(7):                                     # striped awning
        x0 = 612 + i * 54
        col = RED if i % 2 == 0 else WHITE
        poly([(x0, 478), (x0 + 54, 478), (x0 + 66, 556), (x0 - 12, 556)], col)
        ellipse(x0 + 27, 556, 33, 17, col)                 # scalloped edge
    thick_line(600, 556, 1000, 556, 5, INK, 0.25)
    rect(632, 628, 968, 652, BROWN)                        # counter top
    rect(640, 652, 960, 884, CREAM)                        # cart body
    for i in range(6):                                     # body stripes
        if i % 2 == 0:
            rect(640 + i * 54, 652, 640 + (i + 1) * 54, 884, (255, 205, 215))
    rect(640, 652, 960, 884, INK, 0.0)
    for bx in (640, 960):                                  # body outline
        thick_line(bx, 652, bx, 884, 7, INK)
    thick_line(640, 884, 960, 884, 7, INK)
    circle(700, 902, 34, INK)                              # wheels
    circle(900, 902, 34, INK)
    circle(700, 902, 15, (200, 210, 225))
    circle(900, 902, 15, (200, 210, 225))
    # cones lined up on the counter
    for cx, scoop in [(700, PINK), (800, (140, 230, 180)), (900, (150, 92, 52))]:
        poly([(cx - 30, 628), (cx + 30, 628), (cx, 700)], (222, 160, 84))
        thick_line(cx - 22, 648, cx + 12, 648, 5, BROWN, 0.6)
        thick_line(cx - 14, 668, cx + 6, 668, 5, BROWN, 0.6)
        circle(cx, 606, 36, scoop)
        circle(cx - 14, 592, 11, WHITE, 0.55)
        circle(cx, 566, 9, RED)                            # cherry
    # ICE CREAM sign board on the cart front
    rect(662, 714, 938, 856, WHITE)
    for sx, sy, ex, ey in [(662, 714, 938, 714), (662, 856, 938, 856),
                           (662, 714, 662, 856), (938, 714, 938, 856)]:
        thick_line(sx, sy, ex, ey, 8, RED)
    text(800, 726, "ICE", 11, RED)
    text(800, 792, "CREAM", 11, INK)
    # snowman: puddle, shadow, three snowballs with ink outlines
    ellipse(345, 950, 248, 36, (120, 205, 245), 0.95)      # melt puddle
    ellipse(345, 950, 178, 24, (170, 228, 255), 0.95)
    ellipse(345, 928, 185, 24, (214, 158, 82), 0.55)       # sand shadow
    for cx, cy, rx, ry in [(345, 838, 178, 118), (345, 650, 138, 122),
                           (345, 452, 108, 104)]:
        ellipse(cx, cy, rx + 7, ry + 7, INK)
        ellipse(cx, cy, rx, ry, SNOW)
        ellipse(cx + rx * 0.45, cy + ry * 0.25, rx * 0.55, ry * 0.7,
                SNOW_SH, 0.45)                             # cool shading
        ellipse(cx - rx * 0.35, cy - ry * 0.4, rx * 0.32, ry * 0.3,
                WHITE, 0.9)                                # highlight
    # stick arms: left waves hello, right proudly offers a cone
    thick_line(225, 630, 118, 512, 17, BROWN)
    thick_line(118, 512, 82, 452, 12, BROWN)
    thick_line(118, 512, 150, 446, 12, BROWN)
    thick_line(118, 512, 104, 438, 12, BROWN)
    thick_line(462, 636, 576, 566, 17, BROWN)
    thick_line(576, 566, 612, 522, 12, BROWN)
    thick_line(576, 566, 548, 516, 12, BROWN)
    poly([(560, 470), (632, 470), (596, 566)], (222, 160, 84))  # offered cone
    thick_line(576, 498, 616, 498, 6, BROWN, 0.6)
    thick_line(586, 526, 606, 526, 6, BROWN, 0.6)
    circle(596, 442, 44, PINK)
    circle(578, 424, 14, WHITE, 0.6)
    circle(596, 394, 11, RED)                              # cherry on top
    thick_line(596, 394, 612, 372, 6, (40, 140, 70))
    # face: brave grin, carrot nose, rosy cheeks
    circle(308, 436, 13, INK)
    circle(382, 436, 13, INK)
    circle(312, 431, 4, WHITE)
    circle(386, 431, 4, WHITE)
    thick_line(286, 406, 326, 398, 9, INK)                 # raised brows
    thick_line(362, 398, 402, 406, 9, INK)
    poly([(345, 448), (452, 472), (345, 484)], ORANGE)     # carrot nose
    thick_line(386, 458, 392, 476, 5, (190, 84, 10))
    arc_dots(340, 470, 50, math.radians(28), math.radians(152), 10, INK,
             squash=0.72)                                  # big brave smile
    circle(272, 492, 20, PINK, 0.75)
    circle(420, 492, 20, PINK, 0.75)
    # vendor cap with striped band and a sun visor
    ellipse(345, 372, 112, 58, WHITE)
    ellipse(345, 372, 112, 58, INK, 0.0)
    arc_dots(345, 372, 110, math.radians(180), math.radians(360), 8, INK,
             squash=0.52)
    rect(238, 366, 452, 398, RED)                          # cap band
    for i in range(6):
        if i % 2 == 0:
            rect(238 + i * 36, 366, 238 + (i + 1) * 36, 398, WHITE)
    thick_line(238, 398, 452, 398, 7, INK)
    ellipse(345, 402, 128, 20, YELLOW)                     # visor brim
    ellipse(345, 398, 128, 18, (255, 220, 90))
    circle(345, 318, 15, RED)                              # cap button
    # red scarf (he refuses to take it off), coal buttons, DAY 1 badge
    ellipse(345, 552, 104, 34, RED)
    ellipse(345, 544, 104, 30, (245, 80, 92))
    poly([(398, 566), (446, 566), (452, 668), (406, 668)], RED)
    for fy in (640, 652, 664):
        thick_line(408, fy, 450, fy, 6, YELLOW)
    for by in (624, 684, 744):
        circle(345, by, 13, INK)
    circle(268, 642, 52, YELLOW)                           # badge
    arc_dots(268, 642, 50, 0, math.radians(360), 7, INK)
    text(268, 612, "DAY", 6.5, INK)
    text(268, 650, "1!", 6.5, INK)
    # melting tells: sweat drops flying, drips, a brave little fan of ice
    for dx, dy, r in [(208, 420, 15), (178, 470, 12), (486, 408, 14),
                      (516, 462, 11), (232, 356, 11)]:
        poly([(dx, dy - r * 1.7), (dx - r, dy + r * 0.4),
              (dx + r, dy + r * 0.4)], (90, 195, 250))
        circle(dx, dy + r * 0.35, r, (90, 195, 250))
        circle(dx - r * 0.35, dy + r * 0.1, r * 0.32, WHITE, 0.8)
    for dx, dy in [(452, 520), (470, 600), (206, 760), (492, 800)]:
        ellipse(dx, dy, 10, 22, (150, 220, 252), 0.95)     # drips on body
    poly([(96, 900), (196, 900), (182, 986), (110, 986)], TEAL)  # ice bucket
    thick_line(96, 900, 196, 900, 9, INK)
    for ix, iy in [(122, 884), (150, 874), (176, 886)]:
        rect(ix - 15, iy - 15, ix + 15, iy + 15, (205, 240, 255))
        rect(ix - 15, iy - 15, ix + 15, iy - 8, WHITE)
    # foreground beach bits: ball, starfish, shells
    circle(548, 952, 42, WHITE)
    arc_dots(548, 952, 40, 0, math.radians(360), 6, INK)
    poly([(548, 910), (548, 994), (590, 952)], RED, 0.9)
    poly([(548, 910), (506, 952), (548, 994)], TEAL, 0.85)
    circle(548, 952, 10, YELLOW)
    for k in range(5):                                     # starfish
        a = math.radians(-90 + k * 72)
        thick_line(872, 972, 872 + 34 * math.cos(a), 972 + 34 * math.sin(a),
                   17, ORANGE)
    circle(872, 972, 13, (255, 165, 70))
    ellipse(96, 724, 26, 16, PINK)                         # shell
    ellipse(96, 718, 16, 10, (255, 200, 220))
    ellipse(612, 742, 20, 12, (255, 214, 150))
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    save_png(out)


if __name__ == "__main__":
    main()
