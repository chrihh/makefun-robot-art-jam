"""Tiny Robot Coffee Buddy Art Jam entry.

Draws one square picture of a tiny robot buddy holding a cup of coffee,
using only the Python standard library, and writes it to
/output/entry.png (1024x1024, under the 1 MiB gate).
"""

import math
import os
import struct
import zlib

SS = 2                      # supersampling factor for anti-aliasing
W = H = 1024
RW, RH = W * SS, H * SS
PX = bytearray(RW * RH * 3)


def _blend(x, y, c, a):
    if 0 <= x < RW and 0 <= y < RH:
        i = (y * RW + x) * 3
        if a >= 1.0:
            PX[i] = c[0]
            PX[i + 1] = c[1]
            PX[i + 2] = c[2]
        else:
            ia = 1.0 - a
            PX[i] = int(PX[i] * ia + c[0] * a)
            PX[i + 1] = int(PX[i + 1] * ia + c[1] * a)
            PX[i + 2] = int(PX[i + 2] * ia + c[2] * a)


def _span(y, x0, x1, c, a):
    if y < 0 or y >= RH:
        return
    x0 = max(0, int(x0))
    x1 = min(RW - 1, int(x1))
    if x1 < x0:
        return
    if a >= 1.0:
        row = bytes(c) * (x1 - x0 + 1)
        i = (y * RW + x0) * 3
        PX[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            _blend(x, y, c, a)


def vgrad(top, bot):
    for y in range(RH):
        t = y / (RH - 1)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        _span(y, 0, RW - 1, c, 1.0)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0 = max(0, int(cy - ry))
    y1 = min(RH - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        _span(y, cx - dx, cx + dx, c, a)


def ellipse_rot(cx, cy, rx, ry, deg, c, a=1.0):
    th = math.radians(deg)
    co, si = math.cos(th), math.sin(th)
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    r = max(rx, ry)
    x0 = max(0, int(cx - r))
    x1 = min(RW - 1, int(cx + r))
    y0 = max(0, int(cy - r))
    y1 = min(RH - 1, int(cy + r))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx, dy = x - cx, y - cy
            u = (dx * co + dy * si) / rx
            v = (-dx * si + dy * co) / ry
            if u * u + v * v <= 1.0:
                _blend(x, y, c, a)


def rrect(cx, cy, w, h, r, c, a=1.0):
    cx, cy, w, h, r = cx * SS, cy * SS, w * SS, h * SS, r * SS
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - h / 2, cy + h / 2
    yi0 = max(0, int(y0))
    yi1 = min(RH - 1, int(y1))
    for y in range(yi0, yi1 + 1):
        if y < y0 + r:
            t = (y - (y0 + r)) / r
            dx = r * math.sqrt(max(0.0, 1 - t * t))
            _span(y, x0 + r - dx, x1 - r + dx, c, a)
        elif y > y1 - r:
            t = (y - (y1 - r)) / r
            dx = r * math.sqrt(max(0.0, 1 - t * t))
            _span(y, x0 + r - dx, x1 - r + dx, c, a)
        else:
            _span(y, x0, x1, c, a)


def poly(pts, c, a=1.0):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(min(ys)))
    y1 = min(RH - 1, int(max(ys)))
    n = len(p)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            xa, ya = p[i]
            xb, yb = p[(i + 1) % n]
            if (ya <= y < yb) or (yb <= y < ya):
                xs.append(xa + (y - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], c, a)


def disc(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)


def stroke(pts, wdt, c, a=1.0):
    r = wdt / 2.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(d / (r * 0.6)))
        for s in range(steps + 1):
            t = s / steps
            disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c, a)


def bez(p0, p1, p2, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def heart(cx, cy, s, c, a=1.0):
    disc(cx - 0.42 * s, cy - 0.18 * s, 0.52 * s, c, a)
    disc(cx + 0.42 * s, cy - 0.18 * s, 0.52 * s, c, a)
    poly([(cx - 0.88 * s, cy + 0.05 * s), (cx + 0.88 * s, cy + 0.05 * s),
          (cx, cy + 1.05 * s)], c, a)


def save_png(path):
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * RW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += PX[i]
                    g += PX[i + 1]
                    b += PX[i + 2]
            n = SS * SS
            o = (y * W + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# Palette
WALL_TOP = (255, 228, 190)
WALL_BOT = (243, 183, 141)
ARCH = (255, 242, 216)
SHELL = (250, 246, 238)
SHELL_SHADE = (232, 224, 210)
MINT = (140, 205, 185)
MINT_DARK = (94, 168, 148)
MINT_SOFT = (198, 234, 222)
SCREEN = (56, 64, 70)
CORAL = (240, 118, 102)
AMBER = (255, 178, 105)
PINK = (247, 168, 184)
COFFEE = (122, 78, 50)


def draw_robot():
    vgrad(WALL_TOP, WALL_BOT)
    # cafe arch behind the robot
    rrect(512, 470, 560, 700, 260, ARCH, 1.0)
    rrect(512, 470, 500, 640, 230, (255, 236, 200), 1.0)
    # bokeh
    for bx, by, br, ba in ((128, 300, 26, 0.20), (896, 260, 32, 0.18),
                           (852, 560, 20, 0.16), (150, 620, 18, 0.15),
                           (90, 130, 16, 0.18), (940, 110, 15, 0.16)):
        disc(bx, by, br, (255, 255, 255), ba)
    # string lights across the top corners
    for side, x0, x1 in ((-1, 30, 300), (1, 724, 994)):
        cord = bez((x0, 26), ((x0 + x1) / 2, 108), (x1, 26))
        stroke(cord, 5, (150, 100, 80), 0.7)
        for t in (0.18, 0.5, 0.82):
            i = int(t * (len(cord) - 1))
            bx, by = cord[i]
            disc(bx, by + 16, 17, (255, 205, 110), 0.35)
            disc(bx, by + 16, 10, (255, 214, 130), 1.0)
            disc(bx - 3, by + 12, 3, (255, 255, 255), 0.9)
            rrect(bx, by + 2, 10, 10, 3, (120, 84, 66), 1.0)
    # floor and rug
    ellipse(512, 1058, 760, 240, (232, 158, 116), 1.0)
    ellipse(512, 886, 330, 56, (238, 176, 138), 1.0)
    ellipse(512, 886, 250, 42, (244, 192, 156), 1.0)
    # shadow
    for i in range(5, 0, -1):
        ellipse(512, 872, 225 + i * 9, 34 + i * 4, (120, 70, 50), 0.05)

    # feet
    rrect(436, 842, 96, 42, 19, MINT_DARK, 1.0)
    rrect(588, 842, 96, 42, 19, MINT_DARK, 1.0)

    # body with a mint belly panel and a tiny heart
    rrect(512, 692, 302, 246, 92, SHELL, 1.0)
    rrect(512, 692, 302, 246, 92, SHELL_SHADE, 0.18)
    rrect(512, 712, 192, 128, 56, MINT_SOFT, 1.0)
    heart(512, 736, 17, CORAL, 0.9)

    # arms reaching in to hold the cup
    stroke(bez((378, 668), (408, 716), (452, 700)), 46, MINT, 1.0)
    stroke(bez((646, 668), (616, 716), (572, 700)), 46, MINT, 1.0)

    # the coffee cup: handle, body, sleeve, coffee, steam
    stroke(bez((560, 618), (606, 626), (604, 664)) +
           bez((604, 664), (602, 692), (552, 690)), 11, (255, 255, 255), 1.0)
    poly([(460, 598), (564, 598), (550, 694), (474, 694)], (255, 255, 255), 1.0)
    rrect(512, 650, 94, 48, 12, CORAL, 1.0)
    heart(512, 640, 13, (255, 255, 255), 0.95)
    ellipse(512, 598, 52, 13, COFFEE, 1.0)
    ellipse(500, 596, 20, 5, (168, 116, 78), 0.8)
    for sx, ph in ((488, 0), (536, 1)):
        pts = []
        for k in range(17):
            t = k / 16
            pts.append((sx + 7 * math.sin(t * 4.6 + ph * 2.1),
                        586 - t * 34))
        stroke(pts, 8, (255, 255, 255), 0.85)
    # hands over the cup
    disc(456, 668, 25, MINT, 1.0)
    disc(568, 668, 25, MINT, 1.0)
    disc(456, 668, 12, MINT_SOFT, 0.7)
    disc(568, 668, 12, MINT_SOFT, 0.7)

    # ear knobs
    disc(306, 392, 31, MINT, 1.0)
    disc(718, 392, 31, MINT, 1.0)
    disc(306, 392, 14, CORAL, 1.0)
    disc(718, 392, 14, CORAL, 1.0)

    # head and face screen
    rrect(512, 384, 384, 302, 112, SHELL, 1.0)
    rrect(512, 390, 302, 218, 86, SCREEN, 1.0)
    ellipse_rot(440, 330, 74, 30, -24, (255, 255, 255), 0.10)
    # glowing heart eyes and a happy smile
    heart(438, 372, 30, AMBER, 1.0)
    heart(586, 372, 30, AMBER, 1.0)
    disc(430, 366, 5, (255, 255, 255), 0.85)
    disc(578, 366, 5, (255, 255, 255), 0.85)
    stroke(bez((480, 428), (512, 452), (544, 428)), 9, (255, 200, 150), 1.0)
    ellipse(392, 428, 24, 13, PINK, 0.55)
    ellipse(632, 428, 24, 13, PINK, 0.55)

    # antenna with a heart
    stroke([(512, 238), (512, 182)], 12, MINT_DARK, 1.0)
    disc(512, 240, 13, MINT, 1.0)
    heart(512, 138, 30, CORAL, 1.0)
    disc(500, 130, 6, (255, 255, 255), 0.7)

    # scattered coffee beans and tiny hearts on the floor
    for bx, by, br_ in ((238, 858, -30), (792, 866, 24), (852, 820, -12)):
        ellipse_rot(bx, by, 15, 10, br_, (146, 96, 62), 0.85)
        stroke(bez((bx - 8, by - 4), (bx, by), (bx + 8, by + 4)), 3,
               (110, 70, 44), 0.8)
    heart(176, 742, 15, CORAL, 0.5)
    heart(862, 706, 12, CORAL, 0.45)


def main():
    draw_robot()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = save_png(os.path.join(out_dir, "entry.png"))
    print("wrote entry.png:", size, "bytes")


if __name__ == "__main__":
    main()
