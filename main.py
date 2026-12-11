#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one image, drawn with the standard library only.

A slice of cake is tiptoeing away from the rest of the cake on the middle
shelf, leaving frosting footprints, while the milk and the pickles watch.
No text anywhere: the joke has to read at thumbnail size.

The picture is rasterised into a pixel buffer at twice the final size
(simple supersampling for smooth edges) and written as a PNG using only
zlib/struct, so it runs in a bare sandbox with no network and no PIL.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor
W = SIZE * SS
H = SIZE * SS

# Palette -----------------------------------------------------------------
NIGHT = (9, 14, 36)
INK = (32, 38, 66)          # cartoon outline
WALL_TOP = (214, 240, 242)
WALL_BOT = (158, 205, 220)
SHELF = (240, 250, 250)
SHELF_EDGE = (120, 165, 185)
BULB = (255, 226, 140)
GLOW = (255, 214, 120)
PINK = (244, 110, 158)
PINK_DARK = (214, 66, 118)
CREAM = (255, 241, 214)
SPONGE = (255, 216, 150)
JAM = (226, 64, 104)
CHERRY = (206, 30, 58)
MILK_BLUE = (84, 150, 220)
PICKLE = (92, 168, 84)
PICKLE_DARK = (58, 122, 58)
TEAL = (46, 160, 160)


class Canvas:
    """An RGB pixel buffer with a few filled-shape primitives."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def _span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[i:i + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            a = alpha / 255.0
            ia = 1.0 - a
            buf = self.buf
            for j in range(i, i + n * 3, 3):
                buf[j] = int(r * a + buf[j] * ia)
                buf[j + 1] = int(g * a + buf[j + 1] * ia)
                buf[j + 2] = int(b * a + buf[j + 2] * ia)

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        x0, y0, x1, y1 = (int(v * SS) for v in (x0, y0, x1, y1))
        for y in range(y0, y1 + 1):
            self._span(y, x0, x1, color, alpha)

    def gradient(self, x0, y0, x1, y1, top, bot):
        steps = max(1, int(y1 - y0))
        for i in range(steps + 1):
            t = i / steps
            color = tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(3))
            self.rect(x0, y0 + i, x1, y0 + i, color)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=255):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if y0 == y1:
                    continue
                if min(y0, y1) <= y < max(y0, y1):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i]), int(xs[i + 1]), color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * 2))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                         width / 2, width / 2, color, alpha)

    def outline_polygon(self, points, width, color):
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            self.line(x0, y0, x1, y1, width, color)

    def downsample(self):
        """Box-filter the supersampled buffer down to SIZE x SIZE."""
        out = bytearray(SIZE * SIZE * 3)
        buf = self.buf
        for y in range(SIZE):
            row0 = (y * SS) * W * 3
            row1 = (y * SS + 1) * W * 3
            base = y * SIZE * 3
            for x in range(SIZE):
                i0 = row0 + x * SS * 3
                i1 = row1 + x * SS * 3
                j = base + x * 3
                for c in range(3):
                    out[j + c] = (buf[i0 + c] + buf[i0 + 3 + c] +
                                  buf[i1 + c] + buf[i1 + 3 + c]) // 4
        return out


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# Scene pieces ------------------------------------------------------------

def draw_night(c):
    c.rect(0, 0, SIZE, SIZE, NIGHT)
    # stars in the dark border
    for x, y, r in ((40, 300, 4), (58, 520, 3), (34, 760, 4), (66, 900, 3),
                    (972, 340, 4), (958, 580, 3), (984, 800, 4), (500, 26, 3),
                    (240, 20, 3), (790, 24, 4)):
        c.ellipse(x, y, r, r, (255, 240, 190))
    # crescent moon, top left
    c.ellipse(56, 116, 36, 36, (255, 236, 170))
    c.ellipse(76, 104, 32, 32, NIGHT)
    # wall clock, top right, hands at three
    c.ellipse(966, 116, 44, 44, INK)
    c.ellipse(966, 116, 38, 38, (250, 248, 238))
    c.line(966, 116, 966, 88, 7, INK)
    c.line(966, 116, 992, 116, 7, INK)
    c.ellipse(966, 116, 6, 6, CHERRY)


def draw_fridge(c):
    c.rounded_rect(88, 44, 936, 980, 36, INK)
    c.rounded_rect(98, 54, 926, 970, 30, (232, 246, 248))
    c.gradient(124, 80, 900, 944, WALL_TOP, WALL_BOT)
    # side shading so the box feels deep
    c.rect(124, 80, 158, 944, (120, 175, 200), alpha=90)
    c.rect(866, 80, 900, 944, (120, 175, 200), alpha=90)
    # bulb and its glow
    for rx, ry, a in ((330, 265, 16), (275, 220, 18), (220, 178, 20),
                      (168, 138, 24), (120, 100, 30), (78, 66, 38)):
        c.ellipse(512, 150, rx, ry, GLOW, alpha=a)
    c.polygon([(512, 150), (238, 730), (786, 730)], GLOW, alpha=26)
    c.rect(488, 80, 536, 108, INK)
    c.ellipse(512, 140, 36, 42, BULB)
    c.ellipse(512, 140, 36, 42, (255, 244, 200), alpha=120)
    c.ellipse(500, 126, 12, 16, (255, 255, 240))


def shelf(c, y):
    c.rect(124, y + 18, 900, y + 34, (110, 160, 185), alpha=110)
    c.rect(124, y, 900, y + 18, SHELF)
    c.rect(124, y + 14, 900, y + 18, SHELF_EDGE)


def draw_top_shelf(c):
    shelf(c, 348)
    # milk carton, wide awake and watching the escape below
    c.polygon([(182, 238), (222, 196), (262, 238)], MILK_BLUE)
    c.rect(182, 238, 262, 348, (250, 252, 255))
    c.rect(182, 238, 262, 268, MILK_BLUE)
    c.line(182, 238, 182, 348, 6, INK)
    c.line(262, 238, 262, 348, 6, INK)
    c.line(182, 348, 262, 348, 6, INK)
    for ex in (206, 238):
        c.ellipse(ex, 300, 14, 17, INK)
        c.ellipse(ex, 300, 11, 14, (255, 255, 255))
        c.ellipse(ex + 4, 306, 6, 8, INK)
    c.ellipse(222, 332, 8, 10, INK)  # little O mouth
    # ketchup bottle
    c.rounded_rect(322, 252, 384, 348, 16, (206, 62, 58))
    c.polygon([(330, 256), (376, 256), (364, 222), (342, 222)], (206, 62, 58))
    c.rect(342, 204, 364, 224, (250, 240, 220))
    c.rect(334, 288, 372, 322, (250, 240, 220))
    # two soda cans
    for x, col in ((446, TEAL), (512, (240, 150, 60))):
        c.rounded_rect(x, 256, x + 54, 348, 10, col)
        c.ellipse(x + 27, 258, 27, 9, (210, 220, 226))
        c.rect(x, 292, x + 54, 306, (255, 255, 255), alpha=170)
    # jam jar
    c.rounded_rect(632, 258, 716, 348, 14, (150, 70, 170))
    c.rect(626, 238, 722, 262, (240, 190, 60))
    c.ellipse(662, 300, 16, 20, (190, 110, 210))
    c.ellipse(694, 318, 12, 15, (190, 110, 210))
    # eggs in a bowl
    for ex, ey in ((782, 306), (822, 296), (856, 308)):
        c.ellipse(ex, ey, 24, 30, (255, 248, 232))
    c.polygon([(742, 322), (896, 322), (866, 352), (772, 352)], MILK_BLUE)


def draw_crispers(c):
    for x0, x1 in ((150, 492), (532, 874)):
        c.rounded_rect(x0, 792, x1, 922, 18, (190, 228, 216), alpha=200)
        c.rounded_rect(x0, 792, x1, 922, 18, INK, alpha=0)
        c.rect(x0 + 90, 806, x1 - 90, 820, (120, 170, 190))
    # carrot silhouettes in the left drawer, broccoli in the right
    for x in (230, 320, 410):
        c.polygon([(x - 20, 848), (x + 20, 848), (x, 908)], (238, 130, 50))
        c.line(x, 848, x - 14, 824, 8, PICKLE)
        c.line(x, 848, x + 14, 824, 8, PICKLE)
    for x in (640, 740):
        c.rect(x - 10, 872, x + 10, 910, (150, 200, 130))
        c.ellipse(x, 852, 44, 32, PICKLE_DARK)
        c.ellipse(x - 30, 866, 26, 22, PICKLE)
        c.ellipse(x + 30, 866, 26, 22, PICKLE)


def draw_cake(c):
    # shadow and plate
    c.ellipse(322, 726, 210, 22, (90, 140, 165), alpha=120)
    c.ellipse(322, 714, 204, 28, (250, 252, 255))
    c.ellipse(322, 714, 204, 28, INK, alpha=0)
    c.line(130, 718, 514, 718, 6, SHELF_EDGE)
    # body
    c.rounded_rect(164, 452, 480, 712, 26, INK)
    c.rounded_rect(172, 460, 472, 704, 22, CREAM)
    # pink frosting cap with drips
    c.rect(172, 460, 472, 522, PINK)
    for x, d in ((196, 26), (248, 40), (302, 24), (356, 42), (410, 26), (452, 34)):
        c.ellipse(x, 522, 24, d, PINK)
    # jam stripe
    c.rect(172, 612, 472, 642, JAM)
    # the wedge that is missing: layered sponge interior on the right,
    # banded exactly like the runaway slice so the two shapes match
    notch = [(472, 486), (388, 580), (472, 678)]

    def notch_x(y):
        if y <= 580:
            return 472 + (388 - 472) * (y - 486) / 94
        return 388 + (472 - 388) * (y - 580) / 98

    for y0, y1, col in ((486, 536, SPONGE), (536, 562, JAM),
                        (562, 618, CREAM), (618, 644, JAM), (644, 678, SPONGE)):
        c.polygon([(472, y0), (notch_x(y0), y0),
                   (notch_x(y1), y1), (472, y1)], col)
    c.outline_polygon(notch, 7, INK)
    # top surface
    c.ellipse(322, 460, 158, 50, INK)
    c.ellipse(322, 458, 150, 44, PINK)
    c.ellipse(322, 452, 118, 32, (255, 150, 190))
    # cherries, with one bare dollop where the runaway's cherry sat
    for x, y in ((216, 448), (282, 434), (348, 434)):
        c.line(x, y - 16, x + 12, y - 34, 5, PICKLE_DARK)
        c.ellipse(x, y, 21, 21, CHERRY)
        c.ellipse(x - 7, y - 7, 6, 6, (255, 190, 200))
    c.ellipse(416, 448, 24, 14, (255, 255, 255))
    # shocked face, eyes tracking the slice
    for ex in (246, 312):
        c.ellipse(ex, 556, 27, 34, (255, 255, 255))
        c.ellipse(ex + 11, 562, 11, 15, INK)
        c.ellipse(ex + 15, 556, 4, 5, (255, 255, 255))
    c.line(224, 508, 266, 498, 8, INK)
    c.line(294, 498, 336, 508, 8, INK)
    c.ellipse(280, 592, 15, 19, INK)
    c.ellipse(280, 598, 8, 9, (150, 60, 80))
    # one little arm raised in alarm
    c.line(176, 640, 128, 586, 13, INK)
    c.ellipse(124, 580, 15, 15, PINK)


def draw_slice(c):
    tip = (556, 588)
    back_top = (764, 476)
    back_bot = (764, 684)

    def left_x(y):
        # x of the slanted edge (tip to back_top / tip to back_bot) at height y
        if y <= tip[1]:
            t = (y - back_top[1]) / (tip[1] - back_top[1])
            return back_top[0] + (tip[0] - back_top[0]) * t
        t = (y - tip[1]) / (back_bot[1] - tip[1])
        return tip[0] + (back_bot[0] - tip[0]) * t

    # shadow
    c.ellipse(672, 728, 130, 18, (90, 140, 165), alpha=120)
    # legs first, mid-tiptoe: one planted, one kicked back
    c.line(664, 652, 646, 704, 14, INK)
    c.ellipse(640, 714, 27, 11, INK)
    c.line(724, 674, 762, 700, 14, INK)
    c.line(762, 700, 754, 722, 14, INK)
    c.ellipse(766, 726, 24, 10, INK)
    # layered body, band by band
    bands = [(476, 528, SPONGE), (528, 556, JAM), (556, 616, CREAM),
             (616, 644, JAM), (644, 684, SPONGE)]
    for y0, y1, col in bands:
        c.polygon([(left_x(y0), y0), (764, y0), (764, y1), (left_x(y1), y1)], col)
    # frosting along the slanted top and down the back
    c.line(tip[0], tip[1], back_top[0], back_top[1], 26, PINK)
    c.rect(738, 476, 764, 684, PINK)
    for y in (530, 596, 656):
        c.ellipse(738, y, 15, 22, PINK)
    c.outline_polygon([tip, back_top, back_bot], 8, INK)
    # cherry worn like a hat
    c.line(724, 452, 742, 424, 6, PICKLE_DARK)
    c.ellipse(720, 468, 27, 27, CHERRY)
    c.ellipse(710, 458, 8, 8, (255, 190, 200))
    # face looking back over its shoulder
    c.ellipse(694, 566, 26, 33, (255, 255, 255))
    c.ellipse(682, 572, 11, 15, INK)
    c.ellipse(678, 566, 4, 5, (255, 255, 255))
    c.line(668, 524, 716, 514, 8, INK)
    c.ellipse(676, 620, 12, 15, INK)
    # arm windmilling for balance and sweat drops flying off
    c.line(714, 626, 772, 574, 13, INK)
    c.ellipse(778, 570, 15, 15, PINK)
    for x, y in ((800, 442), (764, 414)):
        c.polygon([(x, y - 18), (x - 11, y + 8), (x + 11, y + 8)], (110, 190, 240))
        c.ellipse(x, y + 8, 11, 11, (110, 190, 240))


def draw_pickle_jar(c):
    c.ellipse(844, 728, 62, 14, (90, 140, 165), alpha=120)
    c.rounded_rect(792, 506, 896, 724, 18, (205, 238, 240), alpha=170)
    # pickles inside
    for x, col in ((822, PICKLE), (850, PICKLE_DARK), (876, PICKLE)):
        c.rounded_rect(x - 15, 548, x + 15, 706, 15, col)
    for x, y in ((818, 590), (852, 640), (878, 586), (846, 688)):
        c.ellipse(x, y, 5, 7, (200, 235, 170))
    # the middle pickle has seen everything
    for ex in (838, 864):
        c.ellipse(ex, 592, 12, 15, (255, 255, 255))
        c.ellipse(ex - 4, 596, 5, 7, INK)
    c.ellipse(851, 626, 8, 10, INK)
    c.rounded_rect(792, 506, 896, 724, 18, INK, alpha=0)
    c.line(792, 524, 792, 706, 7, INK)
    c.line(896, 524, 896, 706, 7, INK)
    c.line(800, 724, 888, 724, 7, INK)
    c.rect(786, 476, 902, 510, TEAL)
    c.rect(786, 476, 902, 488, (30, 120, 120))
    # glass highlight
    c.line(812, 540, 812, 660, 9, (255, 255, 255), alpha=140)


def draw_footprints(c):
    # frosting footprints from the cake to the runaway
    for x, y in ((496, 722), (526, 736), (558, 720), (590, 734), (618, 720)):
        c.ellipse(x, y, 19, 8, PINK_DARK)
        c.ellipse(x + 13, y - 7, 7, 5, PINK_DARK)


def render():
    c = Canvas()
    draw_night(c)
    draw_fridge(c)
    draw_top_shelf(c)
    draw_crispers(c)
    shelf(c, 724)
    draw_footprints(c)
    draw_cake(c)
    draw_slice(c)
    draw_pickle_jar(c)
    return c.downsample()


def main():
    pixels = render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        write_png(os.path.join(out_dir, "entry.png"), pixels)
    except OSError:
        # Local run where /output is not writable: drop it next to main.py.
        write_png(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "entry.png"), pixels)


if __name__ == "__main__":
    main()
