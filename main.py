#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib rasterizer (no Pillow, no numpy) that draws one frame:
the leftovers holding a secret midnight meeting inside a dark fridge,
lit by the warm fridge bulb, with a milk carton standing guard with
a tiny flashlight. Writes /output/entry.png (768x768, deterministic).
"""
import math
import os
import struct
import zlib

W = H = 768
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
NAVY_DEEP = (10, 18, 38)
NAVY = (16, 30, 58)
NAVY_LT = (28, 50, 88)
WARM = (255, 214, 140)
WARM_HOT = (255, 238, 190)
BULB = (255, 226, 150)
SHELF = (74, 96, 128)
SHELF_TOP = (120, 148, 178)
WALL_L = (13, 24, 48)
WALL_R = (11, 21, 44)
TABLE = (150, 104, 62)
TABLE_DK = (112, 74, 40)
BUTTER = (255, 214, 90)
INK = (24, 20, 16)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)


def _off(x, y):
    return (y * W + x) * 3


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = _off(x, y)
        px[o] = c[0]
        px[o + 1] = c[1]
        px[o + 2] = c[2]


def hspan(y, x0, x1, c):
    """Fill a horizontal run on row y (fast slice assignment)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    o = _off(x0, y)
    n = x1 - x0 + 1
    px[o:o + n * 3] = bytes(c) * n


def vgrad_rect(x0, y0, x1, y1, c_top, c_bot):
    """Vertical gradient rectangle, one row-span per row."""
    for y in range(max(0, y0), min(H, y1 + 1)):
        t = (y - y0) / max(1, (y1 - y0))
        c = (round(c_top[0] + (c_bot[0] - c_top[0]) * t),
             round(c_top[1] + (c_bot[1] - c_top[1]) * t),
             round(c_top[2] + (c_bot[2] - c_top[2]) * t))
        hspan(y, x0, x1, c)


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1 + 1)):
        hspan(y, x0, x1, c)


def circle(cx, cy, r, c):
    r2 = r * r
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        dy = y - cy
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        hspan(y, cx - dx, cx + dx, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / float(ry)
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        hspan(y, cx - dx, cx + dx, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    circle(x0 + r, y0 + r, r, c)
    circle(x1 - r, y0 + r, r, c)
    circle(x0 + r, y1 - r, r, c)
    circle(x1 - r, y1 - r, r, c)


def poly(points, c):
    """Scanline polygon fill."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0, y1 = max(0, min(ys)), min(H - 1, max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / float(y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(y, int(round(xs[i])), int(round(xs[i + 1])), c)


def thick_line(x0, y0, x1, y1, w, c):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    r = max(1, w // 2)
    for i in range(steps + 1):
        t = i / float(steps)
        circle(int(round(x0 + (x1 - x0) * t)),
               int(round(y0 + (y1 - y0) * t)), r, c)


def blend_put(x, y, c, a):
    """Alpha-blend one pixel (a in 0..1)."""
    if 0 <= x < W and 0 <= y < H:
        o = _off(x, y)
        px[o] = round(px[o] * (1 - a) + c[0] * a)
        px[o + 1] = round(px[o + 1] * (1 - a) + c[1] * a)
        px[o + 2] = round(px[o + 2] * (1 - a) + c[2] * a)


def draw_background():
    """Night-blue back wall with warm radial glow from the bulb."""
    bx, by = W // 2, 66
    # precompute glow falloff table by distance
    glow_tab = []
    for d in range(0, 1200):
        f = max(0.0, 1.0 - d / 620.0)
        glow_tab.append(f * f)
    for y in range(H):
        # vertical base gradient: lighter near top, darkest at bottom
        t = y / float(H - 1)
        base = (round(NAVY[0] + (NAVY_DEEP[0] - NAVY[0]) * t),
                round(NAVY[1] + (NAVY_DEEP[1] - NAVY[1]) * t),
                round(NAVY[2] + (NAVY_DEEP[2] - NAVY[2]) * t))
        dy = y - by
        row = bytearray(W * 3)
        for x in range(W):
            dx = x - bx
            d = int(math.sqrt(dx * dx + dy * dy))
            g = glow_tab[d] if d < 1200 else 0.0
            # vignette: darken toward the corners
            vx = (x - W / 2) / (W / 2)
            vy = (y - H / 2) / (H / 2)
            vig = max(0.55, 1.0 - 0.45 * (vx * vx + vy * vy))
            r = min(255, round((base[0] + 235 * g) * vig))
            gg = min(255, round((base[1] + 165 * g) * vig))
            b = min(255, round((base[2] + 70 * g) * vig))
            o = x * 3
            row[o] = r
            row[o + 1] = gg
            row[o + 2] = b
        px[y * W * 3:(y + 1) * W * 3] = row
    # side walls + ceiling strip (fridge interior frame)
    vgrad_rect(0, 0, 58, H - 1, WALL_L, (8, 14, 30))
    vgrad_rect(W - 60, 0, W - 1, H - 1, WALL_R, (7, 12, 28))
    rect(0, 0, W - 1, 26, (9, 16, 34))
    # door seal hint on the right edge
    rect(W - 14, 0, W - 1, H - 1, (6, 11, 24))


def draw_bulb():
    # fixture + glowing bulb at top centre
    rrect(W // 2 - 46, 26, W // 2 + 46, 52, 10, (52, 60, 72))
    circle(W // 2, 66, 30, (255, 240, 200))
    circle(W // 2, 66, 20, WARM_HOT)
    circle(W // 2, 66, 12, (255, 250, 225))


def draw_upper_shelf():
    # crescent-moon magnet on the back wall: the silent "3 a.m." cue
    pts = []
    for i in range(25):
        a = math.pi * (0.15 + 1.7 * i / 24)
        pts.append((int(128 + 26 * math.cos(a)), int(118 + 26 * math.sin(a))))
    for i in range(24, -1, -1):
        a = math.pi * (0.15 + 1.7 * i / 24)
        pts.append((int(138 + 21 * math.cos(a)), int(112 + 21 * math.sin(a))))
    poly(pts, (255, 232, 160))
    # dim shelf with a bottle and a jar, small and out of focus of the joke
    rect(70, 296, 698, 310, SHELF)
    rect(70, 296, 698, 299, SHELF_TOP)
    # green bottle
    rrect(150, 214, 188, 296, 8, (46, 92, 58))
    rrect(162, 196, 176, 216, 4, (46, 92, 58))
    rect(164, 250, 174, 262, (210, 220, 190))
    # small jar
    rrect(596, 240, 648, 296, 8, (96, 72, 52))
    rrect(600, 228, 644, 244, 6, (150, 110, 70))
    # egg carton hint, far left, dim
    rrect(88, 268, 128, 296, 6, (120, 104, 78))


def face(cx, cy, eye_dx, eye_r, mouth, mouth_open=False):
    """Simple dot eyes + tiny mouth. mouth: 'smile' | 'o' | 'flat'."""
    circle(cx - eye_dx, cy, eye_r, INK)
    circle(cx + eye_dx, cy, eye_r, INK)
    # eye shine
    put(cx - eye_dx - 1, cy - 1, (255, 255, 255))
    put(cx + eye_dx - 1, cy - 1, (255, 255, 255))
    if mouth == "smile":
        thick_line(cx - 9, cy + 12, cx + 9, cy + 12, 3, INK)
        circle(cx - 9, cy + 10, 2, INK)
        circle(cx + 9, cy + 10, 2, INK)
    elif mouth == "o":
        ellipse(cx, cy + 14, 6, 8, INK)
    else:
        thick_line(cx - 7, cy + 13, cx + 7, cy + 13, 3, INK)


def tub(cx, base_y, w, h, body, lid, lid_h=22, face_mouth="smile",
        eye_dx=16, flip=False):
    """A round tupperware tub sitting on the shelf, with a face."""
    x0, x1 = cx - w // 2, cx + w // 2
    y0 = base_y - h
    # soft shadow on the shelf
    ellipse(cx, base_y + 4, w // 2 + 8, 7, (6, 10, 22))
    # body
    rrect(x0, y0 + lid_h - 6, x1, base_y, 14, body)
    # lid
    rrect(x0 - 6, y0, x1 + 6, y0 + lid_h, 10, lid)
    # thin darker lid seam
    rect(x0 - 6, y0 + lid_h - 3, x1 + 6, y0 + lid_h, (0, 0, 0))
    rect(x0 - 6, y0 + lid_h - 3, x1 + 6, y0 + lid_h - 1, lid)
    # glossy highlight stripe down the body (soft white, low alpha)
    for yy in range(y0 + lid_h + 8, base_y - 10):
        for xx in range(x0 + 8, x0 + 16):
            blend_put(xx, yy, (255, 255, 255), 0.18)
    # face on the body
    face(cx, y0 + lid_h + h // 2 - 8, eye_dx, 6, face_mouth)


def draw_meeting():
    # meeting shelf slab
    rect(70, 560, 698, 578, SHELF)
    rect(70, 560, 698, 564, SHELF_TOP)
    # table: round wooden top + legs, centre of the shelf
    ellipse(384, 512, 168, 30, TABLE)
    ellipse(384, 506, 168, 26, (176, 126, 76))
    rect(330, 528, 342, 560, TABLE_DK)
    rect(426, 528, 438, 560, TABLE_DK)
    # back-left: green pickle jar, listening
    ellipse(272, 556, 52, 7, (6, 10, 22))
    rrect(236, 430, 308, 556, 12, (94, 140, 84))
    rrect(242, 412, 302, 434, 8, (180, 120, 60))
    face(272, 486, 15, 6, "smile")
    # back-right: blue-lid tub, listening
    tub(508, 556, 96, 96, (52, 130, 168), (30, 90, 140), face_mouth="flat",
        eye_dx=15)
    # left-front: big orange tub, leaning in
    tub(180, 560, 118, 108, (232, 122, 52), (196, 84, 32),
        face_mouth="smile", eye_dx=19)
    # right-front: takeout box, listening
    x0, x1, y0, y1 = 544, 656, 452, 560
    ellipse(600, 562, 62, 7, (6, 10, 22))
    poly([(x0, y0 + 26), (x1, y0 + 26), (x1 - 8, y1), (x0 + 8, y1)],
         (238, 236, 228))
    rect(x0, y0, x1, y0 + 26, (214, 52, 44))
    rect(x0, y0 + 26, x1, y0 + 32, (180, 40, 34))
    face(600, 512, 17, 6, "o")
    # presenter: small tub standing on a butter dish ON the table,
    # one arm raised, addressing the circle
    ellipse(384, 500, 52, 8, (96, 62, 30))
    rrect(348, 484, 420, 500, 8, BUTTER)
    # presenter body
    rrect(360, 408, 408, 486, 10, (240, 200, 80))
    rrect(356, 396, 412, 416, 8, (214, 48, 48))
    # raised gesturing arm
    thick_line(408, 440, 446, 402, 9, (240, 200, 80))
    circle(446, 400, 6, (240, 200, 80))
    # listening arm resting on the table
    thick_line(360, 452, 336, 478, 9, (240, 200, 80))
    face(384, 448, 13, 6, "o")


def draw_beam():
    """The milk carton's flashlight beam. Drawn BEFORE the meeting so the
    containers occlude it where they overlap, instead of it crossing faces."""
    poly([(648, 466), (556, 434), (556, 452), (648, 478)],
         (255, 232, 150))
    poly([(648, 470), (580, 440), (580, 452), (648, 474)],
         (255, 244, 190))


def draw_milk_guard():
    """Milk carton standing guard by the door, tiny flashlight in hand."""
    cx, base_y = 668, 560
    ellipse(668, 562, 34, 6, (6, 10, 22))
    # carton body
    rrect(644, 452, 692, 560, 4, (238, 242, 246))
    poly([(644, 452), (692, 452), (682, 428), (654, 428)], (214, 226, 234))
    rect(654, 420, 682, 430, (52, 110, 180))
    # blue stripe + face (wide awake, on duty)
    rect(644, 500, 692, 522, (52, 110, 180))
    circle(660, 478, 6, INK)
    circle(682, 478, 6, INK)
    thick_line(664, 492, 678, 492, 3, INK)
    # tiny flashlight in its hand
    rrect(636, 462, 652, 478, 3, (40, 40, 44))
    circle(636, 470, 5, (255, 246, 200))


def draw_floor():
    rect(58, 640, 710, H - 1, (9, 15, 30))
    rect(58, 640, 710, 646, (20, 34, 58))


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    draw_background()
    draw_bulb()
    draw_upper_shelf()
    draw_beam()
    draw_meeting()
    draw_milk_guard()
    draw_floor()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(png_bytes())


if __name__ == "__main__":
    main()
