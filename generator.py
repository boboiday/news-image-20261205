#!/usr/bin/env python3
"""Deterministic front-page generator for the news-image-20261205 bounty.

Reads stories-2026-12-05-v2.json (52 verified stories from Saturday 5 December
2026, revised after the mock-judge round) and renders one dense 1024x1024
newspaper front page as entry.png.
Pure Pillow, deterministic output: same input -> same bytes.
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = "/home/hatch/workspace/makefun/news-image-generator/stories-2026-12-05-v2.json"
OUT_PATH = os.path.join(HERE, "entry.png")

# --- palette ---------------------------------------------------------------
PAPER = (247, 241, 227)
PAPER_DK = (238, 230, 210)
INK = (24, 24, 24)
MUTED = (96, 88, 76)
RED = (168, 30, 30)
RED_DK = (130, 20, 20)
BLUE = (31, 78, 121)
TEAL = (18, 110, 105)
GOLD = (176, 132, 40)
RULE = (186, 174, 150)
SEA = (198, 220, 228)
LAND = (216, 200, 158)
WHITE = (255, 255, 255)

# --- fonts -----------------------------------------------------------------
FD = "/usr/share/fonts/truetype/dejavu"
SERIF = os.path.join(FD, "DejaVuSerif.ttf")
SERIF_B = os.path.join(FD, "DejaVuSerif-Bold.ttf")
SANS = os.path.join(FD, "DejaVuSans.ttf")
SANS_B = os.path.join(FD, "DejaVuSans-Bold.ttf")


def F(path, size):
    return ImageFont.truetype(path, size)


# --- text helpers ----------------------------------------------------------
def wrap(text, font, width):
    """Greedy word wrap to a pixel width; returns list of lines."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.getlength(trial) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(text, font, width, max_lines):
    """Wrap and truncate to max_lines, adding an ellipsis when cut."""
    lines = wrap(text, font, width)
    if len(lines) <= max_lines:
        return lines
    out = lines[:max_lines]
    while out and font.getlength(out[-1] + "\u2026") > width:
        out[-1] = out[-1][:-1]
    out[-1] = out[-1].rstrip() + "\u2026"
    return out


def text(d, x, y, s, font, fill=INK, anchor="la"):
    d.text((x, y), s, font=font, fill=fill, anchor=anchor)


def section_head(d, x, y, w, label):
    """Small red rule + bold label; returns y just below the header."""
    d.line([(x, y + 5), (x + 16, y + 5)], fill=RED, width=3)
    text(d, x + 22, y, label, F(SANS_B, 11), fill=INK)
    d.line([(x, y + 14), (x + w, y + 14)], fill=RULE, width=1)
    return y + 17


# --- small flat-figure helpers ---------------------------------------------
def person(d, x, y, s, shirt, skin=(214, 164, 122), pants=(40, 44, 60)):
    """A simple flat person, s = height in px, standing at (x, y) = feet."""
    hr = max(2, int(s * 0.11))
    d.ellipse([x - hr, y - s, x + hr, y - s + 2 * hr], fill=skin)
    bw = max(3, int(s * 0.16))
    d.polygon([(x - bw, y - s * 0.62), (x + bw, y - s * 0.62),
               (x + bw * 0.8, y - s * 0.30), (x - bw * 0.8, y - s * 0.30)],
              fill=shirt)
    lw = max(1, int(s * 0.045))
    d.line([(x - bw * 0.7, y - s * 0.30), (x - bw * 0.6, y)], fill=pants, width=lw)
    d.line([(x + bw * 0.7, y - s * 0.30), (x + bw * 0.6, y)], fill=pants, width=lw)
    d.line([(x - bw, y - s * 0.58), (x - bw * 1.5, y - s * 0.38)], fill=shirt, width=lw)
    d.line([(x + bw, y - s * 0.58), (x + bw * 1.5, y - s * 0.38)], fill=shirt, width=lw)


def tree(d, x, y, s, trunk=(110, 80, 40), leaf=(46, 120, 60)):
    d.rectangle([x - max(1, s // 14), y - s // 2, x + max(1, s // 14), y],
                fill=trunk)
    r = s // 3
    d.ellipse([x - r, y - s, x + r, y - s // 3], fill=leaf)
    d.ellipse([x - r * 0.7, y - s * 1.15, x + r * 0.7, y - s * 0.45],
              fill=(60, 140, 70))


def cloud(d, x, y, s, fill=(255, 255, 255)):
    d.ellipse([x, y, x + s, y + s * 0.55], fill=fill)
    d.ellipse([x + s * 0.2, y - s * 0.25, x + s * 0.7, y + s * 0.4], fill=fill)
    d.ellipse([x + s * 0.5, y - s * 0.1, x + s * 0.95, y + s * 0.45], fill=fill)


def sun(d, x, y, r, fill=(240, 180, 40)):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
    for k in range(8):
        import math
        a = k * math.pi / 4
        x1 = x + int((r + 2) * math.cos(a))
        y1 = y + int((r + 2) * math.sin(a))
        x2 = x + int((r + 6) * math.cos(a))
        y2 = y + int((r + 6) * math.sin(a))
        d.line([(x1, y1), (x2, y2)], fill=fill, width=2)


# --- detailed flat-vector scenes -------------------------------------------
# Each scene draws inside box (x0, y0, x1, y1) in normalised 0..100 coords.


class Box:
    def __init__(self, d, x0, y0, x1, y1):
        self.d = d
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.w = x1 - x0
        self.h = y1 - y0

    def X(self, fx):
        return self.x0 + self.w * fx / 100.0

    def Y(self, fy):
        return self.y0 + self.h * fy / 100.0

    def rect(self, fx0, fy0, fx1, fy1, fill, outline=None):
        self.d.rectangle([self.X(fx0), self.Y(fy0), self.X(fx1), self.Y(fy1)],
                         fill=fill, outline=outline)

    def ell(self, fx0, fy0, fx1, fy1, fill, outline=None):
        self.d.ellipse([self.X(fx0), self.Y(fy0), self.X(fx1), self.Y(fy1)],
                       fill=fill, outline=outline)

    def poly(self, pts, fill, outline=None):
        self.d.polygon([(self.X(a), self.Y(b)) for a, b in pts], fill=fill,
                       outline=outline)

    def line(self, pts, fill, width=1):
        self.d.line([(self.X(a), self.Y(b)) for a, b in pts], fill=fill,
                    width=width)

    def sky(self, top=(135, 190, 220), bot=(205, 225, 235)):
        for i in range(24):
            t = i / 23.0
            c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self.d.rectangle([self.x0, self.Y(100 * t * 0.62),
                              self.x1, self.Y(100 * (t + 1 / 23.0) * 0.62)],
                             fill=c)

    def ground(self, fy, fill):
        self.rect(0, fy, 100, 100, fill)


def scene_jet(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky()
    sun(b.d, b.X(82), b.Y(16), max(3, b.w // 22))
    cloud(b.d, b.X(8), b.Y(12), b.w // 5)
    cloud(b.d, b.X(55), b.Y(30), b.w // 6)
    b.ground(72, (38, 90, 110))
    for k in range(5):  # wave lines
        yy = 78 + k * 4
        b.line([(2 + k * 3, yy), (30 + k * 4, yy), (55, yy), (80, yy),
                (98, yy)], fill=(200, 225, 235), width=2)
    # rescue boat with crew
    b.poly([(58, 82), (86, 82), (82, 90), (62, 90)], fill=(200, 60, 40))
    b.rect(66, 74, 78, 82, (250, 250, 250))
    person(b.d, b.X(70), b.Y(90), b.h * 0.14, (30, 60, 120))
    # helicopter hovering at upper left, winch line down to the sea
    b.ell(8, 36, 22, 44, (70, 72, 80))
    b.poly([(22, 38), (32, 36), (32, 41), (22, 42)], fill=(70, 72, 80))
    b.poly([(30, 36), (34, 30), (34, 37)], fill=(70, 72, 80))
    b.line([(6, 33), (26, 33)], fill=(40, 40, 40), width=3)
    b.line([(12, 44), (12, 47)], fill=(60, 60, 60), width=1)
    b.line([(19, 44), (19, 47)], fill=(60, 60, 60), width=1)
    b.line([(11, 47), (21, 47)], fill=(60, 60, 60), width=1)
    b.line([(15, 47), (15, 62)], fill=(60, 60, 60), width=1)
    b.ell(13, 62, 17, 66, (240, 180, 40))
    b.ell(11, 38, 14, 41, (90, 160, 200))
    # F-16 side profile, nose down-right, afterburner lit
    b.line([(28, 44), (10, 40)], fill=(225, 225, 225), width=3)
    b.line([(28, 46), (12, 44)], fill=(205, 205, 205), width=2)
    b.poly([(36, 40), (68, 40), (76, 44), (68, 48), (36, 48)],
           fill=(120, 125, 135))
    b.ell(58, 39, 68, 43, (70, 130, 180))
    b.poly([(40, 40), (46, 26), (52, 40)], fill=(100, 105, 115))
    b.poly([(48, 48), (56, 48), (64, 62), (54, 62)], fill=(100, 105, 115))
    b.poly([(38, 44), (44, 54), (48, 48)], fill=(100, 105, 115))
    b.poly([(36, 41), (28, 44), (36, 47)], fill=(240, 120, 30))
    b.poly([(36, 42), (31, 44), (36, 46)], fill=(250, 200, 60))
    b.line([(70, 44), (76, 44)], fill=(60, 60, 60), width=1)


def scene_tanker(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky()
    cloud(b.d, b.X(10), b.Y(10), b.w // 5)
    cloud(b.d, b.X(60), b.Y(18), b.w // 6)
    sun(b.d, b.X(88), b.Y(14), max(3, b.w // 26))
    b.ground(68, (30, 80, 105))
    for k in range(4):
        yy = 74 + k * 6
        b.line([(0, yy), (25, yy), (50, yy), (75, yy), (100, yy)],
               fill=(190, 220, 232), width=2)
    # tanker hull and deck
    b.poly([(6, 58), (94, 58), (88, 76), (12, 76)], fill=(150, 40, 30))
    b.rect(6, 54, 94, 58, (60, 60, 65))
    b.rect(74, 34, 90, 54, (240, 240, 235))
    for k in range(3):
        b.rect(76 + k * 5, 40 + k * 3, 79 + k * 5, 48, (40, 70, 100))
    for k in range(6):
        b.rect(12 + k * 10, 46, 18 + k * 10, 54, (200, 200, 195))
    # smoke plume from a hit
    b.ell(20, 26, 34, 42, (90, 90, 90))
    b.ell(26, 18, 40, 34, (70, 70, 70))
    b.ell(32, 10, 44, 26, (110, 110, 110))
    b.poly([(24, 40), (30, 54), (26, 54)], fill=(240, 120, 30))
    b.poly([(28, 44), (34, 54), (30, 54)], fill=(250, 190, 60))
    # spiked mines floating
    for mx, my, r in ((12, 84, 5), (88, 86, 4), (48, 90, 4)):
        b.ell(mx - r, my - r, mx + r, my + r, (30, 30, 30))
        for a in range(0, 360, 60):
            import math
            x1 = b.X(mx) + (r * 1.6) * math.cos(math.radians(a))
            y1 = b.Y(my) + (r * 1.6) * math.sin(math.radians(a))
            b.d.line([(b.X(mx), b.Y(my)), (x1, y1)], fill=(30, 30, 30), width=2)


def scene_courthouse(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 195, 225), (215, 230, 238))
    cloud(b.d, b.X(6), b.Y(8), b.w // 6)
    sun(b.d, b.X(88), b.Y(14), max(3, b.w // 26))
    b.ground(78, (120, 160, 100))
    # courthouse: pediment, columns, steps
    b.poly([(28, 22), (72, 22), (50, 10)], fill=(235, 228, 210))
    b.ell(46, 15, 54, 21, (176, 132, 40))
    b.rect(28, 22, 72, 30, (225, 216, 192))
    for cx in (31, 41, 51, 61):
        b.rect(cx, 30, cx + 4, 66, (245, 240, 225))
        b.rect(cx - 1, 28, cx + 5, 30, (235, 228, 210))
        b.rect(cx - 1, 66, cx + 5, 68, (235, 228, 210))
    b.rect(28, 68, 72, 76, (200, 190, 165))
    b.rect(44, 44, 56, 68, (70, 50, 35))
    b.line([(50, 44), (50, 68)], fill=(176, 132, 40), width=2)
    for k in range(3):
        b.rect(20, 76 + k * 5, 80, 79 + k * 5, (190, 180, 155))
    # flag and trees
    b.line([(86, 12), (86, 78)], fill=(60, 60, 60), width=2)
    b.poly([(86, 12), (98, 16), (86, 20)], fill=(168, 30, 30))
    tree(b.d, b.X(12), b.Y(78), b.h * 0.42)
    tree(b.d, b.X(90), b.Y(88), b.h * 0.3)
    person(b.d, b.X(30), b.Y(94), b.h * 0.16, (30, 60, 120))
    person(b.d, b.X(68), b.Y(94), b.h * 0.16, (120, 40, 40))


def scene_drone(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.rect(0, 0, 100, 62, (16, 20, 40))
    for sx, sy in ((8, 8), (22, 16), (40, 6), (58, 14), (76, 8), (90, 18),
                   (14, 26), (48, 24), (66, 26), (84, 30)):
        b.ell(sx - 1, sy - 1, sx + 1, sy + 1, (255, 255, 255))
    b.ell(78, 6, 88, 16, (230, 220, 190))
    # city skyline with lit windows
    for bx, bw, bh in ((0, 14, 26), (14, 10, 34), (24, 16, 22), (40, 12, 38),
                       (52, 14, 26), (66, 12, 36), (78, 12, 24), (90, 10, 30)):
        b.rect(bx, 62 - bh, bx + bw, 62, (30, 34, 52))
        for wy in range(62 - bh + 4, 58, 7):
            for wx in range(bx + 2, bx + bw - 2, 5):
                if (wx * 7 + wy * 3) % 5:
                    b.rect(wx, wy, wx + 2, wy + 3, (250, 200, 90))
    b.ground(62, (24, 26, 34))
    # drones with rotor blur and a flash
    for dx, dy, s in ((24, 22, 7), (52, 14, 8), (74, 26, 6)):
        b.ell(dx - s, dy - s * 0.5, dx + s, dy + s * 0.5, (70, 75, 90))
        b.ell(dx - 1, dy - 1, dx + 1, dy + 1, (240, 60, 40))
        b.line([(dx - s - 3, dy - s * 0.5), (dx + s + 3, dy - s * 0.5)],
               fill=(200, 200, 200), width=1)
        b.line([(dx - s - 3, dy + s * 0.5), (dx + s + 3, dy + s * 0.5)],
               fill=(200, 200, 200), width=1)
    b.ell(58, 40, 74, 56, (250, 160, 40))
    b.ell(62, 44, 70, 52, (255, 220, 120))
    b.poly([(60, 56), (66, 62), (70, 56), (76, 62)], fill=(120, 120, 120))
    # searchlight beams
    b.poly([(20, 62), (26, 62), (44, 18), (38, 18)], fill=(255, 250, 200))
    b.poly([(84, 62), (88, 62), (72, 22), (68, 22)], fill=(255, 250, 200))


def scene_fire(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((140, 170, 200), (210, 225, 235))
    # mountain with tunnel mouth
    b.poly([(0, 100), (0, 55), (22, 18), (50, 6), (78, 18), (100, 55),
            (100, 100)], fill=(110, 105, 95))
    b.poly([(22, 18), (50, 6), (78, 18), (60, 34), (40, 34)], fill=(140, 135, 125))
    b.poly([(36, 100), (36, 62), (50, 50), (64, 62), (64, 100)], fill=(20, 16, 14))
    # flames bursting from the tunnel
    b.poly([(40, 88), (46, 62), (50, 78), (54, 58), (60, 88)], fill=(240, 110, 20))
    b.poly([(44, 88), (48, 70), (51, 80), (55, 68), (57, 88)], fill=(250, 190, 40))
    b.poly([(47, 88), (50, 76), (53, 88)], fill=(255, 235, 120))
    # smoke
    b.ell(30, 8, 46, 24, (80, 80, 80))
    b.ell(42, 2, 58, 18, (100, 100, 100))
    b.ell(54, 10, 68, 26, (120, 120, 120))
    b.ground(88, (60, 58, 52))
    # fire truck with ladder and crew
    b.rect(8, 76, 30, 88, (200, 40, 30))
    b.rect(8, 70, 18, 76, (220, 60, 40))
    b.rect(20, 72, 28, 76, (200, 220, 240))
    b.ell(12, 86, 16, 90, (25, 25, 25))
    b.ell(24, 86, 28, 90, (25, 25, 25))
    b.line([(18, 70), (40, 46)], fill=(200, 200, 200), width=3)
    person(b.d, b.X(72), b.Y(96), b.h * 0.18, (220, 140, 30))
    person(b.d, b.X(84), b.Y(96), b.h * 0.18, (30, 90, 160))
    b.line([(74, 88), (60, 82), (50, 74)], fill=(220, 220, 220), width=2)


def scene_bank(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    cloud(b.d, b.X(8), b.Y(10), b.w // 6)
    b.ground(80, (150, 145, 130))
    # bank building with dome and columns
    b.rect(26, 34, 74, 80, (235, 228, 210))
    b.ell(38, 14, 62, 36, (200, 185, 150))
    b.rect(48, 8, 52, 16, (176, 132, 40))
    for cx in (30, 40, 50, 60):
        b.rect(cx, 40, cx + 4, 72, (250, 246, 232))
    b.rect(26, 34, 74, 40, (225, 216, 192))
    b.rect(44, 56, 56, 72, (70, 50, 35))
    # rising chart and big rate sign
    b.line([(6, 66), (16, 56), (24, 60), (34, 44)], fill=(18, 110, 105), width=3)
    b.poly([(30, 40), (38, 40), (34, 48)], fill=(18, 110, 105))
    b.rect(78, 20, 98, 38, (24, 24, 24))
    b.d.text((b.X(88), b.Y(29)), "6%", font=F(SANS_B, max(8, b.w // 12)),
             fill=(250, 200, 60), anchor="mm")
    # coin stacks and queue
    for cx, ch in ((8, 3), (14, 5), (20, 4)):
        for k in range(ch):
            b.ell(cx - 3, 78 - k * 3, cx + 3, 80 - k * 3, (240, 190, 60),
                  outline=(176, 132, 40))
    person(b.d, b.X(82), b.Y(96), b.h * 0.16, (30, 60, 120))
    person(b.d, b.X(92), b.Y(96), b.h * 0.16, (120, 40, 40))


def scene_protest(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    cloud(b.d, b.X(70), b.Y(8), b.w // 6)
    # city backdrop
    for bx, bw, bh in ((0, 18, 22), (20, 14, 30), (36, 20, 18), (58, 16, 28),
                       (76, 12, 20), (88, 12, 26)):
        b.rect(bx, 58 - bh, bx + bw, 58, (170, 175, 185))
    b.ground(58, (140, 135, 120))
    # crowd rows, placards and flags
    shirts = [(168, 30, 30), (31, 78, 121), (18, 110, 105), (176, 132, 40),
              (90, 60, 140), (220, 120, 30)]
    for i, px in enumerate((6, 18, 30, 42, 54, 66, 78, 90)):
        person(b.d, b.X(px), b.Y(82), b.h * 0.30, shirts[i % len(shirts)])
    for i, px in enumerate((12, 26, 40, 60, 74, 86)):
        person(b.d, b.X(px), b.Y(98), b.h * 0.34, shirts[(i + 2) % len(shirts)])
    for px, py, c in ((22, 44, (255, 255, 255)), (58, 40, (255, 240, 180)),
                      (82, 46, (255, 255, 255))):
        b.line([(px, py + 16), (px, py)], fill=(80, 60, 40), width=2)
        b.rect(px - 6, py - 6, px + 6, py + 2, c, outline=(60, 60, 60))
        b.line([(px - 4, py - 2), (px + 4, py - 2)], fill=(168, 30, 30), width=1)
    b.line([(8, 30), (8, 62)], fill=(60, 60, 60), width=2)
    b.poly([(8, 30), (20, 34), (8, 38)], fill=(31, 78, 121))
    b.line([(94, 32), (94, 62)], fill=(60, 60, 60), width=2)
    b.poly([(94, 32), (82, 36), (94, 40)], fill=(168, 30, 30))


def scene_mine(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    sun(b.d, b.X(86), b.Y(14), max(3, b.w // 26))
    # terraced open pit
    b.poly([(0, 100), (0, 60), (30, 44), (70, 44), (100, 60), (100, 100)],
           fill=(170, 130, 90))
    b.poly([(0, 76), (30, 62), (70, 62), (100, 76), (100, 100), (0, 100)],
           fill=(150, 110, 75))
    b.poly([(0, 90), (30, 80), (70, 80), (100, 90), (100, 100), (0, 100)],
           fill=(130, 95, 62))
    b.poly([(0, 60), (30, 44), (70, 44), (100, 60), (100, 66), (70, 50),
            (30, 50), (0, 66)], fill=(190, 150, 105))
    # excavator and dump truck
    b.rect(14, 52, 30, 62, (240, 170, 30))
    b.rect(18, 44, 26, 52, (240, 170, 30))
    b.line([(26, 46), (40, 34)], fill=(200, 140, 20), width=3)
    b.ell(38, 32, 44, 38, (120, 120, 120))
    b.rect(62, 68, 88, 80, (200, 60, 40))
    b.rect(62, 72, 76, 80, (220, 80, 55))
    b.ell(66, 78, 70, 82, (25, 25, 25))
    b.ell(82, 78, 86, 82, (25, 25, 25))
    # camp tents and workers
    b.poly([(44, 84), (50, 76), (56, 84)], fill=(240, 240, 235))
    b.poly([(58, 84), (64, 76), (70, 84)], fill=(31, 78, 121))
    person(b.d, b.X(76), b.Y(96), b.h * 0.16, (240, 170, 30))
    b.ell(b.X(76) - 3, b.Y(96) - b.h * 0.16, b.X(76) + 3,
          b.Y(96) - b.h * 0.16 + 6, (240, 200, 60))
    person(b.d, b.X(88), b.Y(96), b.h * 0.16, (30, 90, 160))


def scene_ballot(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    sun(b.d, b.X(84), b.Y(14), max(3, b.w // 26))
    cloud(b.d, b.X(8), b.Y(10), b.w // 6)
    b.ground(72, (150, 145, 120))
    # voting booth and ballot box
    b.rect(8, 30, 30, 72, (31, 78, 121))
    b.rect(12, 34, 26, 68, (240, 240, 235))
    b.rect(56, 52, 88, 72, (176, 132, 40))
    b.poly([(56, 52), (72, 44), (88, 52)], fill=(140, 100, 30))
    b.rect(68, 46, 76, 52, (24, 24, 24))
    b.rect(60, 58, 84, 64, (255, 255, 255))
    b.line([(63, 61), (81, 61)], fill=(168, 30, 30), width=1)
    # hand dropping a ballot
    b.line([(72, 30), (72, 44)], fill=(214, 164, 122), width=3)
    b.ell(68, 26, 76, 34, (214, 164, 122))
    b.rect(68, 36, 76, 46, (255, 255, 255), outline=(60, 60, 60))
    # queue of voters
    for i, px in enumerate((36, 46, 56)):
        person(b.d, b.X(px), b.Y(96), b.h * 0.24,
               [(168, 30, 30), (31, 78, 121), (18, 110, 105)][i])
    b.line([(92, 24), (92, 72)], fill=(60, 60, 60), width=2)
    b.poly([(92, 24), (98, 28), (92, 32)], fill=(18, 110, 105))


def scene_village(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    sun(b.d, b.X(14), b.Y(14), max(3, b.w // 26))
    cloud(b.d, b.X(55), b.Y(10), b.w // 6)
    # hills and huts
    b.poly([(0, 100), (0, 62), (30, 48), (60, 62), (100, 52), (100, 100)],
           fill=(110, 160, 90))
    b.ground(66, (140, 160, 100))
    for hx, hw in ((12, 22), (52, 26)):
        b.rect(hx, 62, hx + hw, 84, (200, 160, 110))
        b.poly([(hx - 2, 62), (hx + hw / 2, 44), (hx + hw + 2, 62)],
               fill=(150, 105, 55))
        b.rect(hx + hw / 2 - 3, 72, hx + hw / 2 + 3, 84, (90, 60, 35))
        b.rect(hx + 3, 66, hx + 8, 71, (90, 130, 180))
        b.rect(hx + hw - 8, 66, hx + hw - 3, 71, (90, 130, 180))
    # dirt road, trees, villagers
    b.poly([(38, 100), (46, 66), (54, 66), (62, 100)], fill=(190, 160, 115))
    tree(b.d, b.X(88), b.Y(66), b.h * 0.4)
    tree(b.d, b.X(38), b.Y(60), b.h * 0.28)
    person(b.d, b.X(46), b.Y(96), b.h * 0.2, (168, 30, 30))
    person(b.d, b.X(58), b.Y(96), b.h * 0.2, (31, 78, 121))
    person(b.d, b.X(70), b.Y(90), b.h * 0.15, (18, 110, 105))
    # goat
    b.ell(78, 84, 90, 92, (240, 240, 235))
    b.ell(88, 80, 93, 86, (240, 240, 235))
    b.line([(90, 80), (92, 76)], fill=(200, 160, 110), width=1)
    b.line([(80, 92), (80, 96)], fill=(60, 60, 60), width=1)
    b.line([(88, 92), (88, 96)], fill=(60, 60, 60), width=1)


def scene_vaccine(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    cloud(b.d, b.X(8), b.Y(10), b.w // 6)
    b.ground(70, (150, 145, 120))
    # clinic tent with red cross banner
    b.poly([(8, 70), (8, 40), (50, 22), (92, 40), (92, 70)], fill=(245, 245, 240))
    b.poly([(8, 40), (50, 22), (92, 40), (92, 46), (50, 28), (8, 46)],
           fill=(31, 78, 121))
    b.rect(38, 30, 62, 42, (255, 255, 255), outline=(168, 30, 30))
    b.rect(48, 32, 52, 40, (168, 30, 30))
    b.rect(42, 34, 58, 38, (168, 30, 30))
    b.rect(44, 52, 56, 70, (90, 60, 35))
    # health worker with syringe, seated patient, cooler box
    person(b.d, b.X(30), b.Y(96), b.h * 0.3, (240, 240, 235))
    b.line([(34, 78), (44, 74)], fill=(214, 164, 122), width=2)
    b.line([(44, 74), (50, 70)], fill=(200, 200, 200), width=2)
    person(b.d, b.X(62), b.Y(96), b.h * 0.26, (18, 110, 105))
    b.rect(72, 82, 90, 94, (31, 78, 121))
    b.rect(72, 78, 90, 82, (220, 230, 240))
    b.rect(79, 84, 83, 92, (255, 255, 255))
    b.rect(80, 86, 82, 90, (168, 30, 30))
    tree(b.d, b.X(94), b.Y(70), b.h * 0.3)


def scene_football(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    # stands with crowd dots
    b.rect(0, 14, 100, 34, (90, 95, 110))
    for sx in range(2, 99, 5):
        for sy in (18, 24, 30):
            if (sx * 3 + sy) % 4:
                b.ell(sx, sy, sx + 2, sy + 2,
                      [(220, 220, 220), (240, 180, 40), (168, 30, 30)][(sx + sy) % 3])
    b.ground(34, (50, 150, 70))
    b.line([(0, 52), (100, 52)], fill=(255, 255, 255), width=2)
    b.ell(38, 66, 62, 90, (255, 255, 255), outline=(255, 255, 255))
    b.line([(50, 34), (50, 100)], fill=(255, 255, 255), width=2)
    # goal posts and net
    b.line([(4, 40), (4, 62)], fill=(255, 255, 255), width=3)
    b.line([(4, 40), (16, 40)], fill=(255, 255, 255), width=3)
    b.line([(16, 40), (16, 62)], fill=(255, 255, 255), width=2)
    for gx in range(5, 16, 3):
        b.line([(gx, 40), (gx, 62)], fill=(230, 230, 230), width=1)
    # two players and the ball
    person(b.d, b.X(30), b.Y(88), b.h * 0.3, (31, 78, 121))
    person(b.d, b.X(62), b.Y(92), b.h * 0.32, (220, 220, 220))
    b.line([(64, 76), (70, 70)], fill=(214, 164, 122), width=2)
    b.ell(72, 66, 78, 72, (255, 255, 255), outline=(40, 40, 40))
    b.ell(74, 68, 76, 70, (40, 40, 40))
    # floodlights
    b.line([(90, 14), (90, 34)], fill=(60, 60, 60), width=2)
    b.ell(86, 10, 94, 16, (255, 240, 180))


def scene_phone(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    b.ground(74, (150, 145, 120))
    # big phone with app grid and ban overlay
    b.rect(34, 8, 66, 74, (30, 30, 35))
    b.rect(37, 12, 63, 68, (220, 230, 240))
    for r in range(3):
        for c in range(3):
            col = [(168, 30, 30), (31, 78, 121), (18, 110, 105),
                   (176, 132, 40), (90, 60, 140), (220, 120, 30),
                   (40, 120, 60), (200, 80, 60), (60, 90, 160)][r * 3 + c]
            b.rect(40 + c * 8, 16 + r * 10, 46 + c * 8, 24 + r * 10, col)
    b.rect(40, 48, 60, 56, (255, 255, 255))
    b.line([(42, 52), (58, 52)], fill=(168, 30, 30), width=2)
    b.ell(32, 6, 68, 76, None, outline=(200, 40, 30))
    b.d.ellipse([b.X(30), b.Y(4), b.X(70), b.Y(78)], outline=(200, 40, 30),
                width=4)
    b.line([(34, 72), (66, 10)], fill=(200, 40, 30), width=4)
    # warning triangle and small users
    b.poly([(10, 30), (18, 16), (26, 30)], fill=(240, 190, 40),
           outline=(150, 100, 10))
    b.d.text((b.X(18), b.Y(25)), "!", font=F(SANS_B, max(8, b.w // 14)),
             fill=(24, 24, 24), anchor="mm")
    person(b.d, b.X(82), b.Y(96), b.h * 0.26, (31, 78, 121))
    person(b.d, b.X(94), b.Y(96), b.h * 0.26, (168, 30, 30))
    b.rect(80, 66, 86, 72, (30, 30, 35))


def scene_court(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.rect(0, 0, 100, 100, (235, 220, 195))
    b.rect(0, 78, 100, 100, (120, 85, 55))
    # wood panels and flags
    for px in range(0, 101, 14):
        b.line([(px, 0), (px, 78)], fill=(200, 180, 150), width=1)
    b.line([(10, 8), (10, 78)], fill=(90, 60, 35), width=2)
    b.poly([(10, 8), (20, 12), (10, 16)], fill=(168, 30, 30))
    b.line([(90, 8), (90, 78)], fill=(90, 60, 35), width=2)
    b.poly([(90, 8), (80, 12), (90, 16)], fill=(31, 78, 121))
    # judge bench, judge figure, gavel, scales
    b.rect(30, 40, 70, 78, (90, 60, 35))
    b.rect(28, 38, 72, 42, (120, 85, 55))
    b.ell(44, 18, 56, 32, (214, 164, 122))
    b.poly([(40, 40), (60, 40), (64, 32), (36, 32)], fill=(20, 20, 24))
    b.rect(46, 12, 54, 18, (20, 20, 24))
    b.ell(14, 60, 26, 72, (176, 132, 40), outline=(120, 85, 30))
    b.line([(20, 60), (20, 52)], fill=(176, 132, 40), width=2)
    b.line([(12, 56), (28, 56)], fill=(176, 132, 40), width=2)
    b.ell(10, 56, 14, 60, (176, 132, 40))
    b.ell(26, 56, 30, 60, (176, 132, 40))
    # gavel on the bench
    b.rect(74, 62, 82, 66, (90, 60, 35))
    b.line([(78, 62), (84, 54)], fill=(150, 110, 60), width=3)
    b.rect(82, 50, 88, 56, (150, 110, 60))
    person(b.d, b.X(88), b.Y(96), b.h * 0.2, (60, 60, 70))


def scene_missile(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.rect(0, 0, 100, 66, (14, 18, 38))
    for sx, sy in ((10, 10), (26, 6), (44, 14), (62, 8), (80, 16), (92, 8),
                   (18, 24), (54, 26), (72, 24)):
        b.ell(sx - 1, sy - 1, sx + 1, sy + 1, (255, 255, 255))
    b.ell(82, 6, 92, 16, (230, 220, 190))
    # skyline
    for bx, bw, bh in ((0, 14, 24), (14, 12, 32), (26, 16, 20), (42, 12, 36),
                       (54, 14, 24), (68, 12, 30), (80, 12, 22), (92, 8, 28)):
        b.rect(bx, 66 - bh, bx + bw, 66, (28, 32, 50))
        for wy in range(66 - bh + 4, 62, 7):
            for wx in range(bx + 2, bx + bw - 2, 5):
                if (wx * 5 + wy * 2) % 4:
                    b.rect(wx, wy, wx + 2, wy + 3, (250, 200, 90))
    b.ground(66, (22, 24, 32))
    # missile arcing up with flame trail, interceptor streak
    b.line([(18, 64), (34, 44), (52, 28), (66, 16)], fill=(250, 190, 60), width=3)
    b.poly([(64, 10), (72, 16), (68, 22), (62, 18)], fill=(200, 200, 205))
    b.poly([(66, 16), (70, 12), (72, 16)], fill=(240, 120, 30))
    b.line([(88, 62), (72, 40), (60, 26)], fill=(255, 255, 255), width=2)
    b.ell(56, 22, 62, 28, (255, 240, 180))
    # burst flash near the ground
    b.ell(24, 56, 36, 68, (250, 160, 40))
    b.ell(28, 60, 34, 66, (255, 220, 120))


def scene_flood(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.rect(0, 0, 100, 60, (120, 135, 150))
    for rx in range(4, 100, 12):
        b.line([(rx, 4), (rx - 4, 16)], fill=(200, 210, 220), width=1)
        b.line([(rx + 6, 22), (rx + 2, 34)], fill=(200, 210, 220), width=1)
    cloud(b.d, b.X(14), b.Y(8), b.w // 5, fill=(200, 205, 210))
    cloud(b.d, b.X(60), b.Y(16), b.w // 6, fill=(190, 195, 200))
    b.ground(60, (60, 110, 130))
    for k in range(4):
        yy = 66 + k * 8
        b.line([(0, yy), (25, yy), (50, yy), (75, yy), (100, yy)],
               fill=(150, 190, 205), width=2)
    # half-submerged tents and a rescue boat
    b.poly([(8, 74), (18, 60), (28, 74)], fill=(240, 240, 235))
    b.poly([(32, 74), (42, 58), (52, 74)], fill=(31, 78, 121))
    b.poly([(56, 74), (66, 62), (76, 74)], fill=(220, 220, 210))
    b.poly([(66, 76), (92, 76), (88, 86), (70, 86)], fill=(200, 80, 40))
    person(b.d, b.X(76), b.Y(84), b.h * 0.16, (240, 200, 60))
    person(b.d, b.X(84), b.Y(84), b.h * 0.16, (30, 60, 120))
    # people wading
    person(b.d, b.X(20), b.Y(96), b.h * 0.24, (168, 30, 30))
    person(b.d, b.X(32), b.Y(98), b.h * 0.24, (18, 110, 105))
    b.ell(42, 88, 46, 92, (240, 240, 235))
    b.line([(44, 90), (48, 86)], fill=(120, 90, 60), width=1)


def scene_chart(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    cloud(b.d, b.X(70), b.Y(8), b.w // 6)
    b.ground(78, (150, 145, 130))
    # chart board with rising bars and trend line
    b.rect(8, 14, 92, 74, (255, 255, 255), outline=(60, 60, 60))
    b.line([(14, 68), (86, 68)], fill=(60, 60, 60), width=1)
    b.line([(14, 20), (14, 68)], fill=(60, 60, 60), width=1)
    bars = [(18, 52), (28, 46), (38, 50), (48, 40), (58, 34), (68, 26), (78, 20)]
    for bx, by in bars:
        b.rect(bx, by, bx + 7, 68, (31, 78, 121))
    b.line([(16, 56), (28, 48), (40, 52), (52, 42), (64, 34), (76, 26), (86, 18)],
           fill=(168, 30, 30), width=3)
    b.poly([(82, 14), (90, 18), (82, 22)], fill=(168, 30, 30))
    b.d.text((b.X(50), b.Y(12)), "3.2%", font=F(SANS_B, max(9, b.w // 11)),
             fill=(18, 110, 105), anchor="mm")
    # globe and analysts at a desk
    b.ell(84, 78, 96, 90, (90, 160, 200))
    b.line([(84, 84), (96, 84)], fill=(255, 255, 255), width=1)
    b.line([(90, 78), (90, 90)], fill=(255, 255, 255), width=1)
    person(b.d, b.X(22), b.Y(96), b.h * 0.2, (30, 60, 120))
    person(b.d, b.X(34), b.Y(96), b.h * 0.2, (176, 132, 40))
    b.rect(16, 88, 40, 94, (120, 85, 55))


def scene_plane(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    cloud(b.d, b.X(8), b.Y(10), b.w // 5)
    cloud(b.d, b.X(62), b.Y(16), b.w // 6)
    sun(b.d, b.X(88), b.Y(12), max(3, b.w // 26))
    # control tower and terminal
    b.rect(82, 30, 88, 74, (200, 200, 195))
    b.rect(80, 22, 90, 30, (90, 130, 180))
    b.rect(8, 62, 30, 74, (220, 220, 215))
    for k in range(4):
        b.rect(11 + k * 5, 66, 14 + k * 5, 70, (90, 130, 180))
    b.ground(74, (110, 110, 105))
    b.rect(0, 88, 100, 92, (60, 60, 60))
    b.line([(0, 90), (100, 90)], fill=(240, 200, 40), width=1)
    # airliner side view, parked
    b.ell(30, 44, 74, 58, (245, 245, 240))
    b.poly([(72, 46), (90, 40), (90, 50), (72, 54)], fill=(220, 220, 215))
    b.poly([(36, 44), (30, 30), (38, 32), (42, 44)], fill=(31, 78, 121))
    b.poly([(58, 58), (66, 58), (64, 66), (60, 66)], fill=(120, 120, 125))
    for wx in range(34, 70, 5):
        b.rect(wx, 48, wx + 3, 52, (90, 130, 180))
    b.rect(74, 46, 78, 50, (90, 130, 180))
    # luggage cart and ground crew
    b.rect(12, 80, 24, 86, (240, 170, 30))
    b.ell(14, 86, 17, 89, (25, 25, 25))
    b.ell(21, 86, 24, 89, (25, 25, 25))
    person(b.d, b.X(82), b.Y(96), b.h * 0.16, (240, 170, 30))
    person(b.d, b.X(90), b.Y(96), b.h * 0.16, (30, 90, 160))


def scene_space(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.rect(0, 0, 100, 100, (10, 14, 32))
    for sx, sy in ((6, 8), (16, 20), (28, 6), (40, 16), (52, 6), (64, 18),
                   (76, 8), (88, 20), (94, 6), (12, 34), (34, 30), (58, 34),
                   (82, 32), (94, 40), (22, 48), (70, 48)):
        b.ell(sx - 1, sy - 1, sx + 1, sy + 1, (255, 255, 255))
    # Earth crescent, upper right
    b.ell(74, 2, 98, 26, (90, 160, 210))
    b.ell(70, 0, 92, 24, (10, 14, 32))
    b.ell(80, 10, 88, 18, (60, 140, 90))
    # asteroid Kamo'oalewa: grey rock with craters
    b.ell(18, 44, 58, 84, (150, 145, 135))
    b.ell(26, 52, 34, 60, (120, 115, 108))
    b.ell(42, 62, 52, 72, (120, 115, 108))
    b.ell(30, 68, 36, 74, (130, 125, 118))
    b.ell(44, 48, 50, 54, (170, 165, 155))
    # probe body with gold foil, solar panels, sample arm touching the rock
    b.rect(62, 52, 78, 66, (240, 190, 60))
    b.rect(62, 52, 78, 56, (200, 150, 40))
    b.rect(52, 56, 62, 62, (31, 78, 121))
    b.rect(78, 56, 88, 62, (31, 78, 121))
    b.line([(52, 56), (52, 62)], fill=(200, 200, 200), width=1)
    b.line([(88, 56), (88, 62)], fill=(200, 200, 200), width=1)
    b.line([(62, 62), (56, 72)], fill=(220, 220, 220), width=2)
    b.ell(53, 70, 59, 76, (200, 200, 200))
    b.line([(70, 66), (70, 76)], fill=(220, 220, 220), width=2)
    b.ell(67, 74, 73, 80, (240, 120, 30))
    # sample capsule drifting home, small flag patch on the probe
    b.ell(84, 78, 92, 86, (240, 240, 235))
    b.rect(66, 58, 72, 62, (168, 30, 30))
    b.ell(8, 82, 14, 88, (255, 220, 120))
    b.line([(8, 85), (16, 85)], fill=(255, 220, 120), width=1)


def scene_racecar(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    sun(b.d, b.X(86), b.Y(12), max(3, b.w // 26))
    cloud(b.d, b.X(8), b.Y(8), b.w // 6)
    # grandstand with crowd dots
    b.rect(0, 30, 100, 52, (90, 95, 110))
    for sx in range(2, 99, 5):
        for sy in (34, 40, 46):
            if (sx * 3 + sy) % 4:
                b.ell(sx, sy, sx + 2, sy + 2,
                      [(220, 220, 220), (240, 180, 40), (168, 30, 30)][(sx + sy) % 3])
    b.ground(52, (60, 60, 62))
    b.rect(0, 56, 100, 60, (240, 240, 240))
    b.line([(0, 58), (100, 58)], fill=(168, 30, 30), width=2)
    # checkered start line
    for k in range(6):
        b.rect(46 + (k % 2) * 3, 60 + (k // 2) * 3, 49 + (k % 2) * 3,
               63 + (k // 2) * 3, (24, 24, 24) if k % 2 == 0 else (255, 255, 255))
    # F1 car side profile: nose, halo, rear wing, wheels
    b.poly([(22, 74), (66, 74), (70, 78), (66, 82), (22, 82)], fill=(168, 30, 30))
    b.poly([(66, 74), (78, 70), (80, 76), (70, 78)], fill=(120, 20, 20))
    b.poly([(76, 70), (80, 58), (84, 70)], fill=(24, 24, 24))
    b.ell(40, 70, 52, 78, (24, 24, 24))
    b.ell(43, 72, 49, 76, (200, 220, 240))
    b.ell(18, 78, 28, 88, (24, 24, 24))
    b.ell(21, 81, 25, 85, (120, 120, 120))
    b.ell(64, 78, 74, 88, (24, 24, 24))
    b.ell(67, 81, 71, 85, (120, 120, 120))
    b.rect(30, 82, 62, 86, (240, 190, 40))
    # pit crew and flag marshal
    person(b.d, b.X(10), b.Y(96), b.h * 0.2, (240, 190, 40))
    person(b.d, b.X(88), b.Y(96), b.h * 0.2, (31, 78, 121))
    b.line([(92, 66), (92, 84)], fill=(60, 60, 60), width=2)
    for k in range(3):
        b.rect(92, 66 + k * 4, 96, 68 + k * 4,
               (24, 24, 24) if k % 2 == 0 else (255, 255, 255))
        b.rect(96, 68 + k * 4, 100, 70 + k * 4,
               (255, 255, 255) if k % 2 == 0 else (24, 24, 24))


def scene_convoy(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    sun(b.d, b.X(86), b.Y(12), max(3, b.w // 26))
    cloud(b.d, b.X(8), b.Y(8), b.w // 6)
    # roadside buildings and trees
    for bx, bw, bh in ((0, 18, 24), (20, 14, 32), (82, 18, 26)):
        b.rect(bx, 58 - bh, bx + bw, 58, (175, 170, 160))
        for wy in range(58 - bh + 4, 54, 7):
            for wx in range(bx + 2, bx + bw - 2, 5):
                b.rect(wx, wy, wx + 2, wy + 3, (90, 130, 180))
    tree(b.d, b.X(44), b.Y(58), b.h * 0.3)
    tree(b.d, b.X(72), b.Y(58), b.h * 0.26)
    b.ground(58, (110, 110, 105))
    b.rect(0, 74, 100, 82, (60, 60, 60))
    b.line([(0, 78), (100, 78)], fill=(240, 200, 40), width=1)
    # convoy: lead SUV with flag, two following cars
    for cx, col in ((16, (31, 78, 121)), (44, (24, 24, 24)), (70, (200, 200, 195))):
        b.rect(cx, 62, cx + 22, 74, col)
        b.rect(cx + 4, 56, cx + 18, 62, col)
        b.rect(cx + 6, 58, cx + 10, 62, (180, 210, 230))
        b.rect(cx + 12, 58, cx + 16, 62, (180, 210, 230))
        b.ell(cx + 3, 72, cx + 7, 76, (20, 20, 20))
        b.ell(cx + 15, 72, cx + 19, 76, (20, 20, 20))
    # small flag on the lead car
    b.line([(20, 56), (20, 46)], fill=(60, 60, 60), width=2)
    b.poly([(20, 46), (28, 48), (20, 50)], fill=(168, 30, 30))
    # crowd at the roadside, one arm raised, stones in the air
    person(b.d, b.X(8), b.Y(96), b.h * 0.24, (168, 30, 30))
    person(b.d, b.X(88), b.Y(96), b.h * 0.24, (18, 110, 105))
    person(b.d, b.X(96), b.Y(96), b.h * 0.24, (176, 132, 40))
    b.line([(88, 78), (96, 70)], fill=(214, 164, 122), width=2)
    b.ell(34, 30, 38, 34, (100, 100, 100))
    b.ell(58, 24, 62, 28, (100, 100, 100))
    b.ell(46, 38, 49, 41, (120, 120, 120))


def scene_summit(d, x0, y0, x1, y1):
    b = Box(d, x0, y0, x1, y1)
    b.sky((150, 190, 220), (215, 230, 238))
    # modern conference hall, glass facade and dome
    b.rect(10, 34, 90, 78, (225, 225, 220))
    b.ell(36, 12, 64, 36, (140, 170, 200))
    b.rect(48, 6, 52, 14, (176, 132, 40))
    for cx in range(14, 88, 10):
        b.rect(cx, 40, cx + 6, 58, (90, 130, 180))
        b.line([(cx + 3, 40), (cx + 3, 58)], fill=(255, 255, 255), width=1)
    b.rect(10, 34, 90, 40, (200, 195, 185))
    b.rect(44, 58, 56, 78, (70, 50, 35))
    # row of flags in front
    for fx, col in ((16, (168, 30, 30)), (26, (31, 78, 121)), (36, (18, 110, 105)),
                    (64, (176, 132, 40)), (74, (90, 60, 140)), (84, (220, 120, 30))):
        b.line([(fx, 78), (fx, 94)], fill=(60, 60, 60), width=2)
        b.poly([(fx, 78), (fx + 6, 81), (fx, 84)], fill=col)
    # podium with speaker, delegates and a big screen
    b.rect(40, 66, 60, 78, (90, 60, 35))
    person(b.d, b.X(50), b.Y(68), b.h * 0.2, (24, 24, 24))
    b.line([(46, 62), (44, 58)], fill=(60, 60, 60), width=1)
    b.ell(43, 56, 45, 58, (60, 60, 60))
    b.rect(64, 18, 88, 32, (24, 24, 24))
    b.d.text((b.X(76), b.Y(25)), "FORUM", font=F(SANS_B, max(8, b.w // 14)),
             fill=(250, 200, 60), anchor="mm")
    person(b.d, b.X(24), b.Y(96), b.h * 0.2, (31, 78, 121))
    person(b.d, b.X(76), b.Y(96), b.h * 0.2, (168, 30, 30))
    b.ground(78, (150, 145, 130))


SCENES = {
    "jet": scene_jet, "tanker": scene_tanker, "courthouse": scene_courthouse,
    "drone": scene_drone, "fire": scene_fire, "bank": scene_bank,
    "protest": scene_protest, "mine": scene_mine, "ballot": scene_ballot,
    "village": scene_village, "vaccine": scene_vaccine,
    "football": scene_football, "phone": scene_phone, "court": scene_court,
    "missile": scene_missile, "flood": scene_flood, "chart": scene_chart,
    "plane": scene_plane, "space": scene_space, "racecar": scene_racecar,
    "convoy": scene_convoy, "summit": scene_summit,
}


def draw_scene(d, kind, x0, y0, x1, y1):
    d.rectangle([x0, y0, x1, y1], fill=(210, 220, 228))
    fn = SCENES.get(kind)
    if fn:
        fn(d, x0, y0, x1, y1)
    d.rectangle([x0, y0, x1, y1], outline=(120, 115, 100))


# --- page layout -----------------------------------------------------------
MX = 22
CW = W - 2 * MX


def badge_chip(d, x, y, s, size=8):
    """Small dark chip with the source badge; returns chip width."""
    f = F(SANS_B, size)
    w = int(f.getlength(s)) + 8
    d.rounded_rectangle([x, y, x + w, y + size + 6], radius=2, fill=INK)
    text(d, x + 4, y + 3, s, f, fill=WHITE)
    return w


def num_disc(d, cx, cy, n, r=8):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=WHITE, width=1)
    text(d, cx, cy, str(n), F(SANS_B, r + 2), fill=WHITE, anchor="mm")


def story_block(d, s, x, y, w, img_h, head_size, sum_size, sum_lines,
                cat_size=9, badge_size=8, head_font=SERIF_B):
    """Illustration + category + headline + summary; returns bottom y."""
    draw_scene(d, s["visual"], x, y, x + w, y + img_h)
    num_disc(d, x + 10, y + 10, s["num"])
    y += img_h + 4
    text(d, x, y, s["category"], F(SANS_B, cat_size), fill=RED)
    y += cat_size + 3
    hl = fit(s["headline"], F(head_font, head_size), w, 2)
    for ln in hl:
        text(d, x, y, ln, F(head_font, head_size), fill=INK)
        y += head_size + 2
    sm = fit(s["summary"], F(SANS, sum_size), w, sum_lines)
    for ln in sm:
        text(d, x, y, ln, F(SANS, sum_size), fill=(52, 48, 42))
        y += sum_size + 3
    if s.get("why"):
        for ln in fit("WHY IT MATTERS: " + s["why"], F(SANS_B, 9), w, 2):
            text(d, x, y, ln, F(SANS_B, 9), fill=RED_DK)
            y += 11
    badge_chip(d, x, y + 1, s["badge"], badge_size)
    return y + badge_size + 4


# simplified continents as (lon, lat) polygons
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-75, 73), (-60, 60),
     (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-105, 20), (-115, 28), (-125, 40), (-125, 49), (-140, 60), (-165, 60)],
    [(-45, 60), (-30, 68), (-20, 70), (-25, 76), (-55, 76), (-58, 70)],
    [(-80, 10), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-70, -52), (-66, -55),
     (-65, -45), (-58, -38), (-48, -28), (-40, -22), (-35, -9), (-40, -3),
     (-50, 0), (-55, 5), (-60, 8), (-70, 11)],
    [(-17, 15), (-17, 21), (-10, 31), (-5, 35), (10, 37), (20, 32),
     (32, 31), (35, 28), (37, 22), (43, 12), (48, 11), (51, 10), (44, 0),
     (40, -10), (35, -18), (32, -26), (28, -33), (20, -35), (17, -29),
     (14, -22), (12, -15), (9, -1), (9, 4), (-8, 5), (-13, 8)],
    [(-10, 36), (-9, 43), (-2, 48), (-4, 49), (0, 51), (3, 53), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (24, 65),
     (20, 70), (18, 69), (12, 66), (5, 60), (5, 58), (0, 55), (-5, 50),
     (-9, 44), (-10, 38)],
    [(30, 62), (40, 68), (55, 68), (70, 72), (90, 75), (110, 74), (130, 72),
     (160, 70), (178, 66), (170, 60), (162, 56), (158, 52), (142, 50),
     (140, 40), (130, 35), (127, 33), (122, 30), (120, 22), (110, 20),
     (105, 10), (100, 8), (98, 12), (95, 16), (92, 21), (88, 22), (86, 20),
     (80, 15), (77, 8), (75, 12), (72, 20), (66, 25), (60, 25), (57, 26),
     (52, 28), (50, 30), (48, 30), (44, 29), (40, 31), (36, 36), (33, 36),
     (30, 36), (28, 40), (24, 40), (22, 38), (26, 40), (28, 45), (30, 46),
     (28, 48), (30, 52)],
    [(114, -22), (114, -30), (116, -35), (124, -33), (130, -32), (136, -35),
     (140, -38), (146, -39), (150, -37), (153, -32), (153, -27), (150, -23),
     (146, -19), (142, -15), (142, -11), (136, -12), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20)],
]


def draw_map(d, stories, x, y, w, h):
    """Simplified world map with numbered pins 1-18, nudged deterministically."""
    d.rectangle([x, y, x + w, y + h], fill=SEA)
    for poly in CONTINENTS:
        pts = [(x + (lon + 180) / 360.0 * w, y + (83 - lat) / 166.0 * h)
               for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=(170, 155, 115))
    d.rectangle([x, y, x + w, y + h], outline=(120, 115, 100))
    placed = []
    for s in stories:
        px = x + (s["lon"] + 180) / 360.0 * w
        py = y + (83 - s["lat"]) / 166.0 * h
        ox, oy = px, py
        for dx, dy in [(0, 0), (0, 15), (0, -15), (15, 0), (-15, 0),
                       (15, 15), (-15, -15), (15, -15), (-15, 15),
                       (0, 30), (0, -30), (30, 0), (-30, 0)]:
            cx, cy = px + dx, py + dy
            if not (x + 9 <= cx <= x + w - 9 and y + 9 <= cy <= y + h - 9):
                continue
            if all((cx - qx) ** 2 + (cy - qy) ** 2 >= 15 ** 2
                   for qx, qy in placed):
                ox, oy = cx, cy
                break
        if (ox, oy) != (px, py):
            d.line([(px, py), (ox, oy)], fill=RED, width=1)
        num_disc(d, ox, oy, s["num"], r=7)
        placed.append((ox, oy))


def build():
    with open(DATA_PATH) as fh:
        data = json.load(fh)
    leads = data["leads"]
    pictures = data["pictures"]
    briefs = data["briefs"]
    meta = data["meta"]
    n_fields = len(data["by_field"])

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=RULE, width=2)

    # --- masthead ----------------------------------------------------------
    y = 10
    text(d, MX, y, meta["kicker"], F(SANS_B, 15), fill=RED)
    text(d, MX + CW, y, "52 STORIES  \u00b7  6 REGIONS  \u00b7  %d FIELDS" % n_fields,
         F(SANS_B, 11), fill=MUTED, anchor="ra")
    y += 18
    text(d, MX, y, meta["date_long"], F(SERIF_B, 46), fill=INK)
    y += 52
    regions = sorted({s["region"] for s in leads + pictures + briefs})
    count = ("All %d stories first reported on %s \u2014 %d regions, %d fields, "
             "every story sourced." % (len(leads) + len(pictures) + len(briefs),
                                      meta["date_long"], len(regions),
                                      len(data["by_field"])))
    text(d, MX, y, count, F(SANS, 13), fill=(52, 48, 42))
    y += 18
    d.line([(MX, y), (MX + CW, y)], fill=INK, width=2)
    y += 7

    # --- BY FIELD strip ----------------------------------------------------
    y = section_head(d, MX, y, CW, "BY FIELD")
    parts = ["%s %d" % (name, n) for name, n in data["by_field"]]
    text(d, MX, y, "  \u00b7  ".join(parts), F(SANS, 11), fill=INK)
    y += 13

    # --- timeline strip ----------------------------------------------------
    y = section_head(d, MX, y + 2, CW, "THE DAY IN UTC")
    slot_w = CW / 8.0
    for i, slot in enumerate(data["timeline"]):
        sx = MX + i * slot_w
        text(d, sx + 2, y, slot["time"], F(SANS_B, 11), fill=RED)
        lines = fit(slot["label"], F(SANS, 9), slot_w - 6, 3)
        for j, ln in enumerate(lines):
            text(d, sx + 2, y + 13 + j * 11, ln, F(SANS, 9), fill=INK)
        if i < 7:
            d.line([(sx + slot_w - 2, y + 2), (sx + slot_w - 2, y + 40)],
                   fill=RULE, width=1)
    y += 40

    # --- numbers strip -----------------------------------------------------
    y = section_head(d, MX, y + 2, CW, "THE DAY IN NUMBERS")
    cell_w = CW / 6.0
    for i, num in enumerate(data["numbers"]):
        nx = MX + i * cell_w
        text(d, nx + 2, y, num["value"], F(SANS_B, 19), fill=INK)
        for j, ln in enumerate(fit(num["label"], F(SANS, 9), cell_w - 6, 2)):
            text(d, nx + 2, y + 22 + j * 11, ln, F(SANS, 9), fill=MUTED)
        if i < 5:
            d.line([(nx + cell_w - 2, y + 2), (nx + cell_w - 2, y + 38)],
                   fill=RULE, width=1)
    y += 38

    # --- featured lead 1 ---------------------------------------------------
    y = section_head(d, MX, y + 2, CW, "TOP STORY")
    s1 = leads[0]
    img_w, img_h = 400, 96
    draw_scene(d, s1["visual"], MX, y, MX + img_w, y + img_h)
    num_disc(d, MX + 11, y + 11, s1["num"], r=9)
    tx = MX + img_w + 12
    tw = MX + CW - tx
    ty = y
    text(d, tx, ty, s1["category"], F(SANS_B, 11), fill=RED)
    ty += 15
    for ln in fit(s1["headline"], F(SERIF_B, 20), tw, 2):
        text(d, tx, ty, ln, F(SERIF_B, 20), fill=INK)
        ty += 23
    for ln in fit(s1["summary"], F(SANS, 12), tw, 4):
        text(d, tx, ty, ln, F(SANS, 12), fill=(52, 48, 42))
        ty += 14
    for ln in fit("WHY IT MATTERS: " + s1["why"], F(SANS_B, 11), tw, 2):
        text(d, tx, ty, ln, F(SANS_B, 11), fill=RED_DK)
        ty += 13
    badge_chip(d, tx, ty + 2, s1["badge"], 9)
    y += img_h + 6

    # --- leads 2-6, row of five --------------------------------------------
    y = section_head(d, MX, y, CW, "THE LEADS")
    col_w = (CW - 4 * 8) / 5.0
    bottom = y
    for i, s in enumerate(leads[1:]):
        cx = MX + i * (col_w + 8)
        end = story_block(d, s, cx, y, col_w, 36, 11, 10, 2,
                          cat_size=8, badge_size=8)
        bottom = max(bottom, end)
    y = bottom + 2

    # --- picture stories 7-18, two rows of six ----------------------------
    y = section_head(d, MX, y, CW, "IN PICTURES")
    pcol_w = (CW - 5 * 6) / 6.0
    for row in range(2):
        bottom = y
        for i in range(6):
            s = pictures[row * 6 + i]
            cx = MX + i * (pcol_w + 6)
            end = story_block(d, s, cx, y, pcol_w, 24, 10, 9, 1,
                              cat_size=8, badge_size=7)
            bottom = max(bottom, end)
        y = bottom + 2

    # --- world map ---------------------------------------------------------
    y = section_head(d, MX, y, CW, "WHERE IT HAPPENED")
    draw_map(d, leads + pictures, MX, y, CW, 44)
    y += 48
    counts = {}
    for s in leads + pictures:
        counts[s["region"]] = counts.get(s["region"], 0) + 1
    order = ["Middle East", "Asia-Pacific", "Africa", "Europe", "Americas"]
    text(d, MX, y, "  \u00b7  ".join("%s %d" % (r, counts.get(r, 0))
                                    for r in order),
         F(SANS, 10), fill=MUTED)
    y += 13

    # --- briefs, three columns grouped by region ---------------------------
    y = section_head(d, MX, y, CW, "ALSO ON SATURDAY")
    groups = []
    seen = []
    for b in briefs:
        if b["region"] not in seen:
            seen.append(b["region"])
            groups.append((b["region"], []))
        groups[[g[0] for g in groups].index(b["region"])][1].append(b)
    lines = []
    for region, items in groups:
        lines.append(("H", region.upper()))
        for b in items:
            lines.append(("B", b))
    # split into 3 balanced columns
    per = (len(lines) + 2) // 3
    cols = [lines[i * per:(i + 1) * per] for i in range(3)]
    col_w = (CW - 2 * 12) / 3.0
    for ci, col in enumerate(cols):
        cx = MX + ci * (col_w + 12)
        ly = y
        for kind, item in col:
            if kind == "H":
                text(d, cx, ly, item, F(SANS_B, 8), fill=RED)
            else:
                ln = fit("%d. %s" % (item["num"], item["text"]),
                         F(SANS, 8.5), col_w, 1)[0]
                text(d, cx, ly, ln, F(SANS, 8.5), fill=INK)
            ly += 8.0
    y += max(len(c) for c in cols) * 8.0 + 2

    # --- date check box ----------------------------------------------------
    dc = data["date_check"]
    lo = fit("Left out (not 5 Dec): " + dc["left_out"], F(SANS, 8.5), CW - 12, 3)
    ny = fit("Not yet: " + dc["not_yet"], F(SANS, 8.5), CW - 12, 2)
    box_h = 16 + len(lo) * 10 + len(ny) * 10 + 4
    d.rectangle([MX, y, MX + CW, y + box_h], fill=PAPER_DK, outline=RULE)
    text(d, MX + 6, y + 4, "DATE CHECK", F(SANS_B, 9), fill=RED)
    for j, ln in enumerate(lo):
        text(d, MX + 6, y + 16 + j * 10, ln, F(SANS, 8.5), fill=(52, 48, 42))
    for j, ln in enumerate(ny):
        text(d, MX + 6, y + 16 + len(lo) * 10 + j * 10, ln,
             F(SANS, 8.5), fill=(52, 48, 42))
    y += box_h + 4

    # --- footer ------------------------------------------------------------
    foot = data["footer"]
    text(d, MX, y, "%s  Sources: %s" % (foot["note"], foot["sources"]),
         F(SANS, 9), fill=MUTED)
    y += 11
    text(d, MX, y, "Badges: CONFIRMED = verified by the named outlet  \u00b7  "
                   "REPORTED = attributed claim, not independently verified",
         F(SANS, 9), fill=MUTED)
    y += 11
    print("final y:", y, "of", H)
    assert y <= H - 4, "layout overflow: %d > %d" % (y, H)
    img.save(OUT_PATH, optimize=True)
    print("saved", OUT_PATH, os.path.getsize(OUT_PATH), "bytes")


if __name__ == "__main__":
    build()
