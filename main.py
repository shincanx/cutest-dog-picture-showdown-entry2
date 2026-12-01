#!/usr/bin/env python3
"""Ta-Da! Basket Corgi - entry 2 for Cutest Dog Picture Showdown.

Stdlib-only procedural renderer (binascii, math, os, struct, zlib).
Draws a corgi puppy peeking out of a wicker basket, paws up over the rim,
with a soft blanket and a ball of yarn. No PIL, no network, no file reads.
Deterministic: two runs produce byte-identical PNGs.

Writes one 768x768 PNG to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output when the variable is unset).
"""

import binascii
import math
import os
import struct
import zlib

W = 768
H = 768

# ---------------------------------------------------------------- helpers

def clamp(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def sstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# Pixel buffer: flat RGB bytearray.
buf = bytearray(W * H * 3)


def blend(px, py, r, g, b, a):
    """Blend colour (r,g,b) with alpha a (0..255) onto pixel (px,py)."""
    if a <= 0 or px < 0 or px >= W or py < 0 or py >= H:
        return
    if a >= 255:
        i = (py * W + px) * 3
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b
        return
    i = (py * W + px) * 3
    ia = 255 - a
    buf[i] = (r * a + buf[i] * ia) // 255
    buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
    buf[i + 2] = (b * a + buf[i + 2] * ia) // 255


def ellipse(cx, cy, rx, ry, rgb, alpha=255, rot=0.0, edge=2.0):
    """Fill an ellipse (optionally rotated) with soft anti-aliased edge."""
    r, g, b = rgb
    cosr = math.cos(rot)
    sinr = math.sin(rot)
    rmin = rx if rx < ry else ry
    x0 = int(max(0, cx - rx - 3))
    x1 = int(min(W - 1, cx + rx + 3))
    y0 = int(max(0, cy - ry - 3))
    y1 = int(min(H - 1, cy + ry + 3))
    for y in range(y0, y1 + 1):
        dy = y - cy
        row = y * W * 3
        for x in range(x0, x1 + 1):
            dx = x - cx
            lx = (dx * cosr + dy * sinr) / rx
            ly = (-dx * sinr + dy * cosr) / ry
            d2 = lx * lx + ly * ly
            if d2 >= 1.04:
                continue
            if d2 <= 0.94:
                a = alpha
            else:
                t = math.sqrt(d2)
                a = int(alpha * clamp((1.0 - t) * rmin / edge, 0.0, 1.0))
                if a <= 0:
                    continue
            i = row + x * 3
            if a >= 255:
                buf[i] = r
                buf[i + 1] = g
                buf[i + 2] = b
            else:
                ia = 255 - a
                buf[i] = (r * a + buf[i] * ia) // 255
                buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
                buf[i + 2] = (b * a + buf[i + 2] * ia) // 255


def superellipse(cx, cy, rx, ry, rgb, alpha=255, n=4.0, edge=2.0):
    """Fill a superellipse (|x|^n + |y|^n <= 1). n=4 gives a rounded box."""
    r, g, b = rgb
    rmin = rx if rx < ry else ry
    x0 = int(max(0, cx - rx - 3))
    x1 = int(min(W - 1, cx + rx + 3))
    y0 = int(max(0, cy - ry - 3))
    y1 = int(min(H - 1, cy + ry + 3))
    for y in range(y0, y1 + 1):
        ly = (y - cy) / ry
        ay = abs(ly) ** n
        row = y * W * 3
        for x in range(x0, x1 + 1):
            lx = (x - cx) / rx
            d = (abs(lx) ** n + ay) ** (1.0 / n)
            if d >= 1.03:
                continue
            if d <= 0.94:
                a = alpha
            else:
                a = int(alpha * clamp((1.0 - d) * rmin / edge, 0.0, 1.0))
                if a <= 0:
                    continue
            i = row + x * 3
            if a >= 255:
                buf[i] = r
                buf[i + 1] = g
                buf[i + 2] = b
            else:
                ia = 255 - a
                buf[i] = (r * a + buf[i] * ia) // 255
                buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
                buf[i + 2] = (b * a + buf[i + 2] * ia) // 255


def arc(cx, cy, rad, a0, a1, width, rgb, alpha=255):
    """Draw a thick arc (angles in radians, y-down screen coords)."""
    r, g, b = rgb
    hw = width / 2.0
    x0 = int(max(0, cx - rad - width))
    x1 = int(min(W - 1, cx + rad + width))
    y0 = int(max(0, cy - rad - width))
    y1 = int(min(H - 1, cy + rad + width))
    for y in range(y0, y1 + 1):
        dy = y - cy
        row = y * W * 3
        for x in range(x0, x1 + 1):
            dx = x - cx
            dist = math.sqrt(dx * dx + dy * dy)
            if abs(dist - rad) > hw + 1.5:
                continue
            ang = math.atan2(dy, dx)
            if ang < 0:
                ang += 2.0 * math.pi
            if not (a0 <= ang <= a1):
                continue
            a = int(alpha * clamp((hw + 1.5 - abs(dist - rad)) / 3.0, 0.0, 1.0))
            if a <= 0:
                continue
            i = row + x * 3
            if a >= 255:
                buf[i] = r
                buf[i + 1] = g
                buf[i + 2] = b
            else:
                ia = 255 - a
                buf[i] = (r * a + buf[i] * ia) // 255
                buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
                buf[i + 2] = (b * a + buf[i + 2] * ia) // 255


def line(x0, y0, x1, y1, rgb, alpha=200, width=2.0):
    """Draw a soft anti-aliased line segment."""
    r, g, b = rgb
    dx = x1 - x0
    dy = y1 - y0
    length = math.sqrt(dx * dx + dy * dy)
    if length < 1e-6:
        return
    steps = int(length) + 2
    for s in range(steps + 1):
        t = s / steps
        cx = x0 + dx * t
        cy = y0 + dy * t
        rad = int(width) + 2
        for yy in range(int(cy) - rad, int(cy) + rad + 1):
            for xx in range(int(cx) - rad, int(cx) + rad + 1):
                if 0 <= xx < W and 0 <= yy < H:
                    d = math.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
                    a = int(alpha * clamp((width / 2.0 + 1.0 - d) / 2.0, 0.0, 1.0))
                    if a > 0:
                        blend(xx, yy, r, g, b, a)


def rot_pt(x, y, cx, cy, ang):
    """Rotate point (x,y) around (cx,cy) by ang radians."""
    dx = x - cx
    dy = y - cy
    c = math.cos(ang)
    s = math.sin(ang)
    return (cx + dx * c - dy * s, cy + dx * s + dy * c)


def det_hash(x, y):
    """Deterministic integer hash for texture speckles."""
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h ^= (h >> 13) & 0xFFFFFFFF
    h = (h * 1274126177) & 0xFFFFFFFF
    h ^= (h >> 16) & 0xFFFFFFFF
    return h


# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 233, 202)
CREAM_BOT = (255, 213, 166)
SUN = (255, 248, 224)
FLOOR = (233, 206, 166)
FLOOR_DARK = (214, 182, 138)
WICKER = (178, 126, 74)
WICKER_DARK = (146, 98, 52)
WICKER_LIGHT = (206, 156, 96)
RIM = (122, 80, 42)
BLANKET = (233, 170, 180)
BLANKET_DARK = (214, 140, 152)
BLANKET_LIGHT = (246, 198, 205)
FUR = (216, 154, 86)
FUR_LIGHT = (234, 180, 112)
FUR_DARK = (186, 124, 62)
CREAM_FUR = (250, 238, 214)
INNER_EAR = (241, 180, 170)
EYE = (46, 28, 18)
NOSE = (40, 25, 18)
TONGUE = (244, 140, 160)
TONGUE_DARK = (214, 100, 120)
BLUSH = (248, 160, 150)
YARN = (240, 170, 180)
YARN_DARK = (214, 132, 146)
SHADOW = (120, 84, 52)

HEAD_C = (384.0, 385.0)
HEAD_ANG = math.radians(-6.0)  # slight head tilt for charm


def head_pt(x, y):
    """Head-local point -> canvas point (applies the head tilt)."""
    return rot_pt(x, y, HEAD_C[0], HEAD_C[1], HEAD_ANG)


# ---------------------------------------------------------------- background
def paint_background():
    # Warm cream gradient + sun glow top-right.
    for y in range(H):
        t = y / (H - 1)
        br = lerp(CREAM_TOP[0], CREAM_BOT[0], t)
        bg = lerp(CREAM_TOP[1], CREAM_BOT[1], t)
        bb = lerp(CREAM_TOP[2], CREAM_BOT[2], t)
        row = y * W * 3
        for x in range(W):
            dx = (x - 610) / 420.0
            dy = (y - 110) / 420.0
            glow = math.exp(-(dx * dx + dy * dy) * 1.6)
            buf[row + x * 3] = int(clamp(lerp(br, SUN[0], glow * 0.55), 0, 255))
            buf[row + x * 3 + 1] = int(clamp(lerp(bg, SUN[1], glow * 0.55), 0, 255))
            buf[row + x * 3 + 2] = int(clamp(lerp(bb, SUN[2], glow * 0.55), 0, 255))
    # Soft bokeh circles, kept away from the face.
    bokeh = [
        (90, 130, 46, (255, 250, 230), 42),
        (150, 300, 30, (255, 236, 200), 36),
        (690, 260, 55, (255, 244, 214), 40),
        (660, 90, 26, (255, 250, 235), 44),
        (60, 560, 38, (246, 214, 190), 34),
        (720, 560, 30, (250, 224, 200), 32),
        (330, 90, 22, (255, 246, 220), 38),
    ]
    for (bx, by, brad, col, al) in bokeh:
        ellipse(bx, by, brad, brad, col, alpha=al, edge=14.0)


def paint_floor():
    # Warm wooden floor strip along the bottom.
    for y in range(688, H):
        t = (y - 688) / (H - 688)
        r = int(lerp(FLOOR[0], FLOOR_DARK[0], t))
        g = int(lerp(FLOOR[1], FLOOR_DARK[1], t))
        b = int(lerp(FLOOR[2], FLOOR_DARK[2], t))
        row = y * W * 3
        for x in range(W):
            buf[row + x * 3] = r
            buf[row + x * 3 + 1] = g
            buf[row + x * 3 + 2] = b
    # Soft shadow under the basket.
    ellipse(384, 706, 250, 26, SHADOW, alpha=52, edge=16.0)


# ---------------------------------------------------------------- basket
def paint_basket():
    # Basket body: rounded box.
    superellipse(384, 585, 252, 138, WICKER, n=4.0)
    # Weave: horizontal bands + vertical slats, clipped to the body.
    cx, cy, rx, ry = 384.0, 585.0, 252.0, 138.0
    for y in range(455, 724):
        ly = (y - cy) / ry
        ay = abs(ly) ** 4.0
        row = y * W * 3
        for x in range(140, 630):
            lx = (x - cx) / rx
            d = (abs(lx) ** 4.0 + ay) ** 0.25
            if d >= 0.99:
                continue
            band = (y // 17) % 2 == 0
            slat = (x // 30) % 2 == 0
            if band and slat:
                col = WICKER_DARK
                a = 110
            elif band:
                col = WICKER_DARK
                a = 70
            elif slat:
                col = WICKER_LIGHT
                a = 60
            else:
                continue
            i = row + x * 3
            ia = 255 - a
            buf[i] = (col[0] * a + buf[i] * ia) // 255
            buf[i + 1] = (col[1] * a + buf[i + 1] * ia) // 255
            buf[i + 2] = (col[2] * a + buf[i + 2] * ia) // 255
    # Rim: thick rounded bar across the top.
    superellipse(384, 468, 268, 30, RIM, n=3.0)
    superellipse(384, 462, 268, 22, WICKER_LIGHT, n=3.0)
    # Rim highlight line.
    for x in range(130, 640):
        lx = (x - 384) / 268.0
        if abs(lx) < 0.995:
            blend(x, 448, 232, 190, 130, 90)


def paint_blanket():
    # Dusty-rose blanket draped over the basket's left rim, hanging down
    # the basket's front-left, clear of the face.
    ellipse(172, 540, 62, 105, BLANKET, rot=math.radians(6), edge=3.0)
    ellipse(172, 520, 62, 84, BLANKET_LIGHT, rot=math.radians(6), edge=3.0)
    # Fold of blanket lying over the rim itself.
    ellipse(172, 458, 58, 22, BLANKET, rot=math.radians(6), edge=3.0)
    # Scalloped bottom edge of the blanket.
    ellipse(140, 622, 22, 20, BLANKET, edge=3.0)
    ellipse(172, 634, 22, 20, BLANKET, edge=3.0)
    ellipse(204, 622, 22, 20, BLANKET, edge=3.0)
    # Fold lines.
    line(150, 478, 158, 610, BLANKET_DARK, alpha=110, width=3.0)
    line(192, 478, 186, 610, BLANKET_DARK, alpha=90, width=3.0)
    # Tiny daisy pinned on the blanket.
    daisy(200, 548, 12)


def daisy(cx, cy, r):
    for k in range(6):
        ang = k * math.pi / 3.0
        px = cx + math.cos(ang) * r * 0.62
        py = cy + math.sin(ang) * r * 0.62
        ellipse(px, py, r * 0.42, r * 0.42, (255, 252, 246), edge=1.5)
    ellipse(cx, cy, r * 0.42, r * 0.42, (250, 196, 80), edge=1.5)


def paint_yarn():
    # Ball of yarn at the basket's foot: diagonal wrapped-thread arcs
    # so it reads as yarn, not a face.
    ellipse(616, 692, 36, 36, YARN, edge=3.0)
    arc(616, 692, 27, math.radians(250), math.radians(110), 4.0, YARN_DARK, 170)
    arc(616, 692, 27, math.radians(70), math.radians(190), 4.0, YARN_DARK, 170)
    arc(616, 692, 17, math.radians(300), math.radians(60), 4.0, YARN_DARK, 170)
    arc(616, 692, 17, math.radians(130), math.radians(250), 4.0, YARN_DARK, 170)
    arc(616, 692, 34, math.radians(120), math.radians(200), 3.0, YARN_DARK, 120)
    # Loose strand curving toward the basket.
    arc(566, 700, 34, math.radians(300), math.radians(30), 3.0, YARN_DARK, 150)


# ---------------------------------------------------------------- corgi
def paint_corgi():
    # Ears first (behind the head): tall upright corgi ears.
    for (ex, ey, rot) in [(268, 262, math.radians(-24)),
                          (500, 262, math.radians(24))]:
        px, py = head_pt(ex, ey)
        ellipse(px, py, 50, 102, FUR_DARK, rot=rot + HEAD_ANG, edge=3.0)
        ix, iy = head_pt(ex, ey + 12)
        ellipse(ix, iy, 28, 68, INNER_EAR, rot=rot + HEAD_ANG, edge=3.0)

    # Head: big round face.
    hx, hy = head_pt(384, 385)
    ellipse(hx, hy, 178, 158, FUR, rot=HEAD_ANG, edge=3.0)
    # Soft lighter glow high on the forehead (no hard edge).
    fx, fy = head_pt(384, 300)
    ellipse(fx, fy, 110, 84, FUR_LIGHT, rot=HEAD_ANG, alpha=70, edge=40.0)
    # White blaze down the forehead.
    bx, by = head_pt(384, 318)
    ellipse(bx, by, 40, 62, CREAM_FUR, rot=HEAD_ANG, edge=4.0)

    # Muzzle: cream patch, smaller so the smile shows.
    mx, my = head_pt(384, 458)
    ellipse(mx, my, 102, 66, CREAM_FUR, rot=HEAD_ANG, edge=4.0)

    # Blush cheeks.
    for (cx, cy) in [(278, 470), (490, 470)]:
        px, py = head_pt(cx, cy)
        ellipse(px, py, 32, 20, BLUSH, alpha=120, rot=HEAD_ANG, edge=10.0)

    # Eyes: big dark ovals with sparkling highlights.
    for (ex, ey) in [(316, 362), (452, 362)]:
        px, py = head_pt(ex, ey)
        ellipse(px, py, 31, 37, EYE, rot=HEAD_ANG, edge=2.5)
        # Big upper-left catchlight.
        hx2, hy2 = head_pt(ex - 11, ey - 13)
        ellipse(hx2, hy2, 10, 12, (255, 255, 255), rot=HEAD_ANG, edge=1.5)
        # Small lower-right sparkle.
        hx3, hy3 = head_pt(ex + 11, ey + 12)
        ellipse(hx3, hy3, 5, 5, (255, 255, 255), alpha=220, rot=HEAD_ANG,
                edge=1.0)
        # Upper eyelid line.
        ex0, ey0 = head_pt(ex - 30, ey - 26)
        ex1, ey1 = head_pt(ex + 30, ey - 26)
        line(ex0, ey0, ex1, ey1, FUR_DARK, alpha=110, width=3.0)

    # Nose: glossy rounded triangle.
    nx, ny = head_pt(384, 442)
    ellipse(nx, ny, 34, 24, NOSE, rot=HEAD_ANG, edge=2.0)
    ellipse(nx, ny - 6, 26, 14, NOSE, rot=HEAD_ANG, edge=2.0)
    hx4, hy4 = head_pt(372, 428)
    ellipse(hx4, hy4, 8, 5, (255, 255, 255), alpha=200, rot=HEAD_ANG,
            edge=1.0)
    # Philtrum line down from the nose.
    px0, py0 = head_pt(384, 462)
    px1, py1 = head_pt(384, 480)
    line(px0, py0, px1, py1, NOSE, alpha=200, width=3.0)

    # Smile: wide happy curve under the nose.
    sx, sy = head_pt(384, 446)
    arc(sx, sy, 50, math.radians(25), math.radians(155), 6.0,
        (120, 70, 40), 230)

    # Tongue: pink, hanging out of the middle of the smile.
    tx, ty = head_pt(384, 512)
    ellipse(tx, ty, 33, 44, TONGUE, rot=HEAD_ANG + math.radians(4),
            edge=3.0)
    lx0, ly0 = head_pt(384, 486)
    lx1, ly1 = head_pt(388, 542)
    line(lx0, ly0, lx1, ly1, TONGUE_DARK, alpha=150, width=3.0)

    # Whisker dots on the muzzle.
    for (wx, wy) in [(296, 452), (300, 470), (472, 452), (468, 470)]:
        px, py = head_pt(wx, wy)
        ellipse(px, py, 3, 3, (150, 100, 60), alpha=160, edge=1.0)

    # Fur speckles on the head: subtle deterministic texture.
    hx0, hy0 = head_pt(384, 385)
    for y in range(int(hy0) - 150, int(hy0) + 150, 3):
        for x in range(int(hx0) - 170, int(hx0) + 170, 3):
            dx = (x - hx0) / 178.0
            dy = (y - hy0) / 158.0
            if dx * dx + dy * dy > 0.92:
                continue
            h = det_hash(x, y)
            if h % 53 == 0:
                blend(x, y, 190, 128, 64, 46)
            elif h % 53 == 27:
                blend(x, y, 246, 200, 140, 40)

    # Paws draped over the basket rim (drawn last, in front of the rim).
    for (px, py) in [(292, 496), (476, 496)]:
        qx, qy = head_pt(px, py)
        ellipse(qx, qy, 56, 36, FUR, rot=HEAD_ANG, edge=3.0)
        ellipse(qx, qy - 8, 56, 26, FUR_LIGHT, rot=HEAD_ANG, edge=3.0)
        # Toe lines.
        for off in (-18, 0, 18):
            tx0, ty0 = head_pt(px + off, py - 6)
            tx1, ty1 = head_pt(px + off, py + 22)
            line(tx0, ty0, tx1, ty1, FUR_DARK, alpha=120, width=2.0)


# ---------------------------------------------------------------- finish
def paint_vignette():
    cx, cy = W / 2.0, H / 2.0
    for y in range(H):
        dy = (y - cy) / cy
        row = y * W * 3
        for x in range(W):
            dx = (x - cx) / cx
            r = math.sqrt(dx * dx + dy * dy)
            f = 1.0 - 0.10 * sstep(0.62, 1.05, r)
            if f < 1.0:
                i = row + x * 3
                buf[i] = int(buf[i] * f)
                buf[i + 1] = int(buf[i + 1] * f)
                buf[i + 2] = int(buf[i + 2] * f)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)

    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(
            ">I", binascii.crc32(c) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    paint_background()
    paint_floor()
    paint_basket()
    paint_blanket()
    paint_yarn()
    paint_corgi()
    paint_vignette()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    size = write_png(out_path)
    print("wrote %s (%d bytes)" % (out_path, size))


if __name__ == "__main__":
    main()
