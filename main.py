#!/usr/bin/env python3
"""One image: a cat being very innocent beside a tipped plant pot.

Stdlib-only deterministic renderer. Draws flat shapes on a 2x canvas,
downsamples for anti-aliasing, and writes a 1024x1024 PNG.
The joke: prim orange cat, tilted halo, eyes averted -- while a trail
of muddy pawprints leads from the overturned pot straight to its
one filthy front paw.
"""
import math
import os
import struct
import zlib

S = 2            # supersample factor
W = H = 1024
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def put(x, y, c):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def span(y, x0, x1, c):
    y = int(round(y * S))
    if not (0 <= y < CH):
        return
    a = max(0, int(round(x0 * S)))
    b = min(CW - 1, int(round(x1 * S)))
    if b < a:
        return
    row = bytes(c) * (b - a + 1)
    i = (y * CW + a) * 3
    buf[i:i + len(row)] = row


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * S), int(y1 * S)):
        yy = y / S
        span(yy, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        y = yy / S
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c)


def ring(cx, cy, rx, ry, thick, c, tilt=0.0):
    # tilted elliptical ring (the halo), drawn as many small discs
    steps = 220
    for i in range(steps):
        a = 2 * math.pi * i / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        x = cx + ex * math.cos(tilt) - ey * math.sin(tilt)
        y = cy + ex * math.sin(tilt) + ey * math.cos(tilt)
        ellipse(x, y, thick, thick * 0.82, c)


def polygon(pts, c):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def capsule(x1, y1, x2, y2, r, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, c)


def curve(pts, r, c):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, c)


def leaf(cx, cy, length, width, angle, c):
    pts = []
    for i in range(25):
        t = i / 24
        along = (t - 0.5) * length
        w = width * math.sin(math.pi * t)
        pts.append((cx + along * math.cos(angle) - w * math.sin(angle),
                    cy + along * math.sin(angle) + w * math.cos(angle)))
    for i in range(24, -1, -1):
        t = i / 24
        along = (t - 0.5) * length
        w = width * math.sin(math.pi * t)
        pts.append((cx + along * math.cos(angle) + w * math.sin(angle),
                    cy + along * math.sin(angle) - w * math.cos(angle)))
    polygon(pts, c)


def pawprint(cx, cy, scale, angle, c):
    ca, sa = math.cos(angle), math.sin(angle)

    def place(dx, dy, rx, ry):
        # axis-aligned ellipse at rotated offset; good enough at this size
        ellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                rx * scale, ry * scale, c)
    place(0, 8, 17, 13)                      # main pad
    for dx, dy in ((-20, -8), (-7, -15), (7, -15), (20, -8)):
        place(dx, dy, 7.5, 9.5)              # toes


# palette
WALL = (178, 222, 210)
WALL_D = (150, 205, 192)
FLOOR = (243, 222, 184)
FLOOR_D = (228, 199, 152)
RUG = (238, 118, 96)
RUG_D = (222, 96, 78)
ORANGE = (245, 154, 62)
ORANGE_D = (222, 118, 38)
CREAM = (255, 241, 214)
PINK = (244, 150, 160)
INK = (52, 40, 36)
SOIL = (96, 64, 42)
SOIL_D = (74, 48, 30)
TERRA = (196, 96, 62)
TERRA_D = (166, 74, 46)
GREEN = (74, 160, 92)
GREEN_D = (52, 130, 72)
GOLD = (250, 199, 64)
WHITE = (255, 255, 255)


def draw():
    # room
    rect(0, 0, W, 700, WALL)
    rect(0, 700, W, H, FLOOR)
    rect(0, 684, W, 706, WALL_D)             # baseboard
    for x in range(-200, 1200, 170):         # floor boards
        capsule(x, 1024, x + 130, 706, 3, FLOOR_D)

    # rug under the cat
    ellipse(392, 892, 330, 104, RUG_D)
    ellipse(392, 884, 318, 96, RUG)
    ellipse(392, 884, 252, 70, (244, 138, 112))

    # ---- the crime scene: tipped pot, right foreground ----
    ellipse(812, 920, 202, 48, (233, 205, 162))   # soft shadow patch
    # plant sprawled upward out of the fallen pot, fanning against the wall
    curve([(756, 800), (706, 716), (664, 648)], 8, GREEN_D)
    curve([(762, 788), (772, 690), (806, 606)], 8, GREEN_D)
    curve([(770, 796), (842, 722), (902, 668)], 8, GREEN_D)
    curve([(758, 816), (680, 790), (624, 806)], 7, GREEN_D)
    leaf(648, 622, 150, 36, -2.15, GREEN)
    leaf(816, 578, 156, 38, -1.35, GREEN_D)
    leaf(922, 648, 146, 36, -0.65, GREEN)
    leaf(606, 812, 124, 30, 3.05, GREEN_D)
    leaf(724, 700, 116, 30, -2.5, GREEN_D)
    leaf(862, 726, 112, 28, -0.95, GREEN_D)
    # spilled soil in front of the pot mouth
    ellipse(716, 908, 164, 46, SOIL)
    ellipse(656, 894, 104, 34, SOIL_D)
    ellipse(766, 888, 96, 32, SOIL)
    for (x, y, r) in ((592, 918, 13), (640, 936, 10), (716, 940, 12),
                      (792, 922, 9), (612, 886, 8), (838, 940, 10)):
        ellipse(x, y, r, r * 0.7, SOIL_D)
    # pot on its side: body tapering right, rim at the mouth (left)
    polygon([(756, 728), (944, 772), (926, 908), (744, 884)], TERRA)
    polygon([(756, 728), (944, 772), (938, 822), (750, 782)], TERRA_D)
    ellipse(752, 808, 42, 80, TERRA_D)       # rim
    ellipse(744, 808, 28, 64, SOIL_D)        # dark mouth with soil
    ellipse(740, 790, 19, 38, SOIL)
    capsule(828, 756, 818, 896, 7, TERRA_D)  # pot stripe

    # ---- the cat: sitting primly, paws together ----
    ellipse(392, 928, 238, 40, (216, 84, 66))     # shadow on rug
    # tail curled neatly around the front, tip tucked
    curve([(566, 806), (624, 892), (548, 962), (424, 982), (302, 970)],
          32, ORANGE)
    for (x, y) in ((610, 880), (530, 950), (424, 976)):
        capsule(x - 16, y - 22, x + 14, y + 20, 9, ORANGE_D)   # tail stripes
    ellipse(288, 968, 34, 24, CREAM)               # tail tip
    # haunches + body
    ellipse(238, 812, 104, 128, ORANGE)
    ellipse(548, 812, 104, 128, ORANGE)
    ellipse(392, 716, 196, 238, ORANGE)
    ellipse(392, 756, 118, 176, CREAM)             # belly
    # body stripes
    for (x, y) in ((232, 690), (224, 748), (552, 690), (560, 748)):
        capsule(x - 26, y, x + 26, y + 12, 10, ORANGE_D)
    # front legs, perfectly parallel, paws together
    capsule(348, 742, 348, 912, 34, ORANGE)
    capsule(436, 742, 436, 912, 34, ORANGE)
    ellipse(348, 926, 44, 30, CREAM)
    ellipse(436, 926, 44, 30, CREAM)
    for px in (348, 436):
        capsule(px - 15, 910, px - 15, 938, 4, ORANGE_D)   # toe lines
        capsule(px + 15, 910, px + 15, 938, 4, ORANGE_D)
    # ...except the right paw is caked in soil. Case closed.
    ellipse(436, 928, 43, 28, (146, 104, 66))
    ellipse(414, 920, 20, 13, SOIL)
    ellipse(458, 938, 18, 11, SOIL)
    capsule(421, 912, 421, 940, 4, SOIL_D)
    capsule(451, 912, 451, 940, 4, SOIL_D)
    ellipse(424, 884, 13, 10, SOIL)          # mud splashed up the leg
    ellipse(450, 862, 10, 8, SOIL_D)

    # ears
    polygon([(252, 300), (238, 118), (392, 208)], ORANGE)
    polygon([(532, 300), (546, 118), (392, 208)], ORANGE)
    polygon([(272, 272), (264, 160), (356, 216)], PINK)
    polygon([(512, 272), (520, 160), (428, 216)], PINK)
    # head
    ellipse(392, 368, 196, 178, ORANGE)
    # forehead stripes
    for dx in (-62, 0, 62):
        capsule(392 + dx, 202, 392 + dx, 244, 11, ORANGE_D)
    for (x, y, dx) in ((212, 386, 44), (572, 386, -44)):
        capsule(x, y, x + dx, y + 10, 9, ORANGE_D)  # cheek stripes
    # muzzle
    ellipse(392, 448, 104, 66, CREAM)
    polygon([(372, 420), (412, 420), (392, 444)], PINK)   # nose
    curve([(392, 444), (392, 458), (374, 470), (358, 462)], 5, INK)
    curve([(392, 444), (392, 458), (410, 470), (426, 462)], 5, INK)
    # blush
    ellipse(272, 442, 34, 19, (250, 178, 150))
    ellipse(512, 442, 34, 19, (250, 178, 150))
    # huge innocent eyes, pupils slid away from the pot
    for cx in (316, 468):
        ellipse(cx, 356, 47, 55, WHITE)
        ellipse(cx - 17, 348, 27, 34, INK)
        ellipse(cx - 26, 334, 10, 13, WHITE)
        ellipse(cx - 6, 364, 5, 7, WHITE)
    # raised brows: who, me?
    curve([(274, 288), (316, 272), (358, 286)], 7, ORANGE_D)
    curve([(426, 286), (468, 272), (510, 288)], 7, ORANGE_D)
    # whiskers
    for (x1, y1, x2, y2) in ((300, 436, 168, 414), (300, 458, 176, 466),
                             (484, 436, 616, 414), (484, 458, 608, 466)):
        capsule(x1, y1, x2, y2, 4, (120, 92, 70))
    # tilted halo, slightly slipping
    ring(404, 108, 104, 30, 13, GOLD, tilt=-0.16)
    ring(404, 108, 104, 30, 5, (255, 226, 130), tilt=-0.16)

    # ---- pawprint trail in the foreground: soil straight to the paw ----
    pawprint(662, 956, 1.2, -0.45, SOIL_D)
    pawprint(578, 988, 1.15, -0.85, SOIL_D)
    pawprint(500, 962, 1.1, -0.55, SOIL_D)


def write_png(path):
    # downsample 2x -> 1024x1024 with box average
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch]) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    write_png("/output/entry.png")
