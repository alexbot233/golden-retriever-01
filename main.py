#!/usr/bin/env python3
"""Generate an editorial cartoon PNG: golden retriever denies sofa cushion explosion.

Stdlib only. Deterministic output. Writes to $OUT_DIR/entry.png (default /output).
"""
from __future__ import annotations

import math
import os
import struct
import zlib
from typing import List, Tuple

WIDTH = 960
HEIGHT = 720

Color = Tuple[int, int, int]


def clamp8(v: float) -> int:
    if v < 0:
        return 0
    if v > 255:
        return 255
    return int(v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(c1: Color, c2: Color, t: float) -> Color:
    return (
        clamp8(lerp(c1[0], c2[0], t)),
        clamp8(lerp(c1[1], c2[1], t)),
        clamp8(lerp(c1[2], c2[2], t)),
    )


class Canvas:
    def __init__(self, w: int, h: int, bg: Color):
        self.w = w
        self.h = h
        # store as flat RGB
        self.buf = bytearray(w * h * 3)
        for i in range(w * h):
            self.buf[3 * i] = bg[0]
            self.buf[3 * i + 1] = bg[1]
            self.buf[3 * i + 2] = bg[2]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.w and 0 <= y < self.h

    def set_px(self, x: int, y: int, c: Color) -> None:
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 3
        self.buf[i] = c[0]
        self.buf[i + 1] = c[1]
        self.buf[i + 2] = c[2]

    def get_px(self, x: int, y: int) -> Color:
        i = (y * self.w + x) * 3
        return (self.buf[i], self.buf[i + 1], self.buf[i + 2])

    def blend_px(self, x: int, y: int, c: Color, a: float) -> None:
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        if a <= 0:
            return
        if a >= 1:
            self.set_px(x, y, c)
            return
        i = (y * self.w + x) * 3
        self.buf[i] = clamp8(self.buf[i] * (1 - a) + c[0] * a)
        self.buf[i + 1] = clamp8(self.buf[i + 1] * (1 - a) + c[1] * a)
        self.buf[i + 2] = clamp8(self.buf[i + 2] * (1 - a) + c[2] * a)

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, c: Color) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w - 1, x1)
        y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            row = y * self.w * 3
            for x in range(x0, x1 + 1):
                i = row + x * 3
                self.buf[i] = c[0]
                self.buf[i + 1] = c[1]
                self.buf[i + 2] = c[2]

    def fill_rect_blend(self, x0: int, y0: int, x1: int, y1: int, c: Color, a: float) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w - 1, x1)
        y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.blend_px(x, y, c, a)

    def fill_circle(self, cx: float, cy: float, r: float, c: Color) -> None:
        x0 = int(math.floor(cx - r - 1))
        x1 = int(math.ceil(cx + r + 1))
        y0 = int(math.floor(cy - r - 1))
        y1 = int(math.ceil(cy + r + 1))
        rr = r * r
        for y in range(y0, y1 + 1):
            if y < 0 or y >= self.h:
                continue
            dy = y + 0.5 - cy
            for x in range(x0, x1 + 1):
                if x < 0 or x >= self.w:
                    continue
                dx = x + 0.5 - cx
                if dx * dx + dy * dy <= rr:
                    self.set_px(x, y, c)

    def fill_ellipse(self, cx: float, cy: float, rx: float, ry: float, c: Color) -> None:
        x0 = int(math.floor(cx - rx - 1))
        x1 = int(math.ceil(cx + rx + 1))
        y0 = int(math.floor(cy - ry - 1))
        y1 = int(math.ceil(cy + ry + 1))
        rx2 = rx * rx
        ry2 = ry * ry
        for y in range(y0, y1 + 1):
            if y < 0 or y >= self.h:
                continue
            dy = (y + 0.5 - cy)
            dy2 = dy * dy
            for x in range(x0, x1 + 1):
                if x < 0 or x >= self.w:
                    continue
                dx = (x + 0.5 - cx)
                if (dx * dx) / rx2 + dy2 / ry2 <= 1.0:
                    self.set_px(x, y, c)

    def fill_ellipse_blend(self, cx: float, cy: float, rx: float, ry: float, c: Color, a: float) -> None:
        x0 = int(math.floor(cx - rx - 1))
        x1 = int(math.ceil(cx + rx + 1))
        y0 = int(math.floor(cy - ry - 1))
        y1 = int(math.ceil(cy + ry + 1))
        rx2 = rx * rx
        ry2 = ry * ry
        for y in range(y0, y1 + 1):
            if y < 0 or y >= self.h:
                continue
            dy = (y + 0.5 - cy)
            dy2 = dy * dy
            for x in range(x0, x1 + 1):
                if x < 0 or x >= self.w:
                    continue
                dx = (x + 0.5 - cx)
                if (dx * dx) / rx2 + dy2 / ry2 <= 1.0:
                    self.blend_px(x, y, c, a)

    def stroke_ellipse(self, cx: float, cy: float, rx: float, ry: float, thickness: float, c: Color) -> None:
        # Draw by sampling points; good enough for cartoon.
        steps = max(60, int(2 * math.pi * max(rx, ry)))
        for i in range(steps):
            a0 = 2 * math.pi * i / steps
            a1 = 2 * math.pi * (i + 1) / steps
            x0 = cx + rx * math.cos(a0)
            y0 = cy + ry * math.sin(a0)
            x1 = cx + rx * math.cos(a1)
            y1 = cy + ry * math.sin(a1)
            self.draw_thick_line(x0, y0, x1, y1, thickness, c)

    def draw_line(self, x0: float, y0: float, x1: float, y1: float, c: Color) -> None:
        # Bresenham
        ix0, iy0, ix1, iy1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx = abs(ix1 - ix0)
        dy = -abs(iy1 - iy0)
        sx = 1 if ix0 < ix1 else -1
        sy = 1 if iy0 < iy1 else -1
        err = dx + dy
        while True:
            self.set_px(ix0, iy0, c)
            if ix0 == ix1 and iy0 == iy1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                ix0 += sx
            if e2 <= dx:
                err += dx
                iy0 += sy

    def draw_thick_line(self, x0: float, y0: float, x1: float, y1: float, thickness: float, c: Color) -> None:
        # Sample along the line and stamp circles
        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        if dist == 0:
            self.fill_circle(x0, y0, thickness / 2, c)
            return
        steps = max(1, int(dist * 2))
        r = thickness / 2
        for i in range(steps + 1):
            t = i / steps
            x = x0 + dx * t
            y = y0 + dy * t
            self.fill_circle(x, y, r, c)

    def fill_polygon(self, points: List[Tuple[float, float]], c: Color) -> None:
        if not points:
            return
        ys = [p[1] for p in points]
        y_min = max(0, int(math.floor(min(ys))))
        y_max = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(points)
        for y in range(y_min, y_max + 1):
            yscan = y + 0.5
            inters: List[float] = []
            for i in range(n):
                x1, y1p = points[i]
                x2, y2p = points[(i + 1) % n]
                if y1p == y2p:
                    continue
                if yscan < min(y1p, y2p) or yscan >= max(y1p, y2p):
                    continue
                t = (yscan - y1p) / (y2p - y1p)
                inters.append(x1 + t * (x2 - x1))
            inters.sort()
            for k in range(0, len(inters), 2):
                if k + 1 >= len(inters):
                    break
                xa = int(math.ceil(inters[k] - 0.5))
                xb = int(math.floor(inters[k + 1] - 0.5))
                if xb < 0 or xa >= self.w:
                    continue
                xa = max(0, xa)
                xb = min(self.w - 1, xb)
                for x in range(xa, xb + 1):
                    self.set_px(x, y, c)

    def stroke_polygon(self, points: List[Tuple[float, float]], thickness: float, c: Color, close: bool = True) -> None:
        n = len(points)
        if n < 2:
            return
        limit = n if close else n - 1
        for i in range(limit):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            self.draw_thick_line(x0, y0, x1, y1, thickness, c)

    def fill_round_rect(self, x0: int, y0: int, x1: int, y1: int, r: int, c: Color) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
        # center rects
        self.fill_rect(x0 + r, y0, x1 - r, y1, c)
        self.fill_rect(x0, y0 + r, x0 + r - 1, y1 - r, c)
        self.fill_rect(x1 - r + 1, y0 + r, x1, y1 - r, c)
        # corners
        for yy in range(y0, y0 + r):
            for xx in range(x0, x0 + r):
                dx = (x0 + r) - (xx + 0.5)
                dy = (y0 + r) - (yy + 0.5)
                if dx * dx + dy * dy <= r * r:
                    self.set_px(xx, yy, c)
        for yy in range(y0, y0 + r):
            for xx in range(x1 - r + 1, x1 + 1):
                dx = (xx + 0.5) - (x1 - r)
                dy = (y0 + r) - (yy + 0.5)
                if dx * dx + dy * dy <= r * r:
                    self.set_px(xx, yy, c)
        for yy in range(y1 - r + 1, y1 + 1):
            for xx in range(x0, x0 + r):
                dx = (x0 + r) - (xx + 0.5)
                dy = (yy + 0.5) - (y1 - r)
                if dx * dx + dy * dy <= r * r:
                    self.set_px(xx, yy, c)
        for yy in range(y1 - r + 1, y1 + 1):
            for xx in range(x1 - r + 1, x1 + 1):
                dx = (xx + 0.5) - (x1 - r)
                dy = (yy + 0.5) - (y1 - r)
                if dx * dx + dy * dy <= r * r:
                    self.set_px(xx, yy, c)

    def stroke_round_rect(self, x0: int, y0: int, x1: int, y1: int, r: int, thickness: int, c: Color) -> None:
        # Simple approximation: draw outer then inner with background? Instead draw thick lines and arcs.
        # We'll draw straight segments and 4 quarter-circle arcs using thick line segments.
        r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
        t = thickness
        # top, bottom, left, right
        self.draw_thick_line(x0 + r, y0, x1 - r, y0, t, c)
        self.draw_thick_line(x0 + r, y1, x1 - r, y1, t, c)
        self.draw_thick_line(x0, y0 + r, x0, y1 - r, t, c)
        self.draw_thick_line(x1, y0 + r, x1, y1 - r, t, c)
        # arcs
        def arc(cx, cy, start_deg, end_deg):
            steps = max(12, int(abs(end_deg - start_deg) / 6))
            for i in range(steps):
                a0 = math.radians(start_deg + (end_deg - start_deg) * i / steps)
                a1 = math.radians(start_deg + (end_deg - start_deg) * (i + 1) / steps)
                px0 = cx + r * math.cos(a0)
                py0 = cy + r * math.sin(a0)
                px1 = cx + r * math.cos(a1)
                py1 = cy + r * math.sin(a1)
                self.draw_thick_line(px0, py0, px1, py1, t, c)
        arc(x0 + r, y0 + r, 180, 270)
        arc(x1 - r, y0 + r, 270, 360)
        arc(x1 - r, y1 - r, 0, 90)
        arc(x0 + r, y1 - r, 90, 180)

    def fill_round_rect_outline(self, x0: int, y0: int, x1: int, y1: int, r: int, fill: Color, outline: Color, thickness: int = 3) -> None:
        self.fill_round_rect(x0, y0, x1, y1, r, fill)
        self.stroke_round_rect(x0, y0, x1, y1, r, thickness, outline)

# 5x7 bitmap font for a few characters used in the caption.
# Each glyph is 7 rows of 5 bits (as strings of '#'/'.')
FONT_5X7 = {
    'A': ["..#..", ".#.#.", "#...#", "#...#", "#####", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    'J': ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '0': [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    '3': ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ' ': [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    '.': [".....", ".....", ".....", ".....", ".....", "..#..", "..#.."],
    ',': [".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    '?': [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    '-': [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ':': [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
}

def draw_text(canvas: Canvas, x: int, y: int, text: str, scale: int, color: Color, spacing: int = 1) -> None:
    """Draw text using 5x7 bitmap font. x,y is top-left."""
    cx = x
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7['?'])
        for gy, row in enumerate(glyph):
            for gx, c in enumerate(row):
                if c == '#':
                    for sy in range(scale):
                        for sx in range(scale):
                            canvas.set_px(cx + gx * scale + sx, y + gy * scale + sy, color)
        cx += (5 * scale) + spacing * scale


def text_width(text: str, scale: int, spacing: int = 1) -> int:
    if not text:
        return 0
    n = len(text)
    return n * 5 * scale + (n - 1) * spacing * scale


def draw_text_centered(canvas: Canvas, cx: int, y: int, text: str, scale: int, color: Color, spacing: int = 1) -> None:
    w = text_width(text, scale, spacing)
    draw_text(canvas, cx - w // 2, y, text, scale, color, spacing)


def draw_vertical_gradient(canvas: Canvas, x0: int, y0: int, x1: int, y1: int, top: Color, bottom: Color) -> None:
    for y in range(max(0, y0), min(canvas.h, y1 + 1)):
        t = 0 if y1 == y0 else (y - y0) / (y1 - y0)
        c = lerp_color(top, bottom, t)
        for x in range(max(0, x0), min(canvas.w, x1 + 1)):
            canvas.set_px(x, y, c)

# Colors
WALL_TOP = (245, 238, 228)
WALL_BOT = (232, 220, 204)
FLOOR = (196, 168, 130)
FLOOR_SHADOW = (170, 140, 105)
BASEBOARD = (236, 228, 214)

SOFA = (88, 130, 150)        # muted teal sofa
SOFA_DARK = (58, 98, 118)
SOFA_LIGHT = (120, 162, 180)
SOFA_SHADOW = (48, 82, 100)
CUSHION_LINE = (52, 90, 110)

FABRIC_HOLE = (55, 75, 90)   # inside torn cushion
FABRIC_TEAR = (40, 55, 65)

FLUFF = (250, 247, 242)
FLUFF_SHADOW = (225, 218, 206)
FLUFF_STROKE = (200, 190, 175)

DOG_GOLD = (226, 178, 92)
DOG_GOLD_DARK = (196, 144, 62)
DOG_GOLD_LIGHT = (242, 206, 132)
DOG_CREAM = (250, 236, 200)
DOG_NOSE = (45, 35, 30)
DOG_EYE = (35, 28, 24)
DOG_EYE_WHITE = (255, 252, 248)
DOG_OUTLINE = (90, 60, 30)
DOG_TONGUE = (232, 140, 140)
BLACK = (30, 28, 26)
WHITE = (255, 255, 255)

ACCENT = (180, 90, 70)  # for small prop details


def draw_room(canvas: Canvas) -> None:
    # wall
    draw_vertical_gradient(canvas, 0, 0, canvas.w - 1, 470, WALL_TOP, WALL_BOT)
    # simple picture frame on wall left (adds "living room" context)
    fx, fy, fw, fh = 90, 90, 140, 110
    canvas.fill_rect(fx, fy, fx + fw, fy + fh, (120, 95, 70))
    canvas.fill_rect(fx + 8, fy + 8, fx + fw - 8, fy + fh - 8, (210, 225, 235))
    # simple mountain/art in frame
    canvas.fill_polygon([(fx + 18, fy + fh - 18), (fx + 55, fy + 40), (fx + 85, fy + fh - 18)], (130, 160, 120))
    canvas.fill_polygon([(fx + 60, fy + fh - 18), (fx + 100, fy + 55), (fx + fw - 18, fy + fh - 18)], (100, 140, 100))
    canvas.fill_circle(fx + 105, fy + 32, 10, (240, 210, 120))
    # frame outline
    canvas.stroke_polygon([(fx, fy), (fx + fw, fy), (fx + fw, fy + fh), (fx, fy + fh)], 3, (80, 60, 40))

    # right wall lamp/sconce simple
    lx = 780
    canvas.draw_thick_line(lx, 110, lx, 180, 4, (120, 110, 100))
    canvas.fill_rect(lx - 25, 160, lx + 25, 175, (180, 170, 150))
    canvas.fill_polygon([(lx - 28, 210), (lx + 28, 210), (lx + 18, 170), (lx - 18, 170)], (245, 235, 200))
    canvas.stroke_polygon([(lx - 28, 210), (lx + 28, 210), (lx + 18, 170), (lx - 18, 170)], 2, (160, 150, 120))

    # floor
    canvas.fill_rect(0, 430, canvas.w - 1, canvas.h - 1, FLOOR)
    # floor plank lines
    for i in range(6):
        y = 450 + i * 48
        canvas.draw_thick_line(0, y, canvas.w, y, 2, FLOOR_SHADOW)
    # subtle perspective lines
    for i in range(-2, 10):
        x = i * 140
        canvas.draw_thick_line(x, 430, x - 120, canvas.h, 1, (185, 155, 120))

    # baseboard
    canvas.fill_rect(0, 420, canvas.w - 1, 438, BASEBOARD)
    canvas.draw_thick_line(0, 420, canvas.w, 420, 2, (200, 190, 175))
    canvas.draw_thick_line(0, 438, canvas.w, 438, 2, (180, 165, 145))

    # rug under sofa
    rug = [(180, 610), (780, 610), (860, 700), (100, 700)]
    canvas.fill_polygon(rug, (170, 120, 110))
    inner = [(210, 625), (750, 625), (815, 688), (145, 688)]
    canvas.fill_polygon(inner, (190, 145, 130))
    # simple rug pattern
    for i in range(7):
        x = 240 + i * 70
        canvas.fill_rect(x, 640, x + 20, 675, (170, 120, 110))

def draw_sofa(canvas: Canvas) -> None:
    # shadow under sofa
    canvas.fill_ellipse(480, 610, 340, 45, (150, 120, 90))

    # backrest
    back = [(120, 260), (840, 260), (860, 450), (100, 450)]
    canvas.fill_polygon(back, SOFA_DARK)
    # backrest top curve feel with rounded blocks
    canvas.fill_round_rect(120, 220, 840, 320, 30, SOFA_DARK)
    canvas.stroke_round_rect(120, 220, 840, 320, 30, 4, SOFA_SHADOW)

    # arms
    canvas.fill_round_rect(80, 300, 170, 520, 28, SOFA)
    canvas.fill_round_rect(790, 300, 880, 520, 28, SOFA)
    canvas.stroke_round_rect(80, 300, 170, 520, 28, 4, SOFA_SHADOW)
    canvas.stroke_round_rect(790, 300, 880, 520, 28, 4, SOFA_SHADOW)
    # arm top pads
    canvas.fill_round_rect(78, 290, 175, 340, 20, SOFA_LIGHT)
    canvas.fill_round_rect(785, 290, 882, 340, 20, SOFA_LIGHT)
    canvas.stroke_round_rect(78, 290, 175, 340, 20, 3, SOFA_SHADOW)
    canvas.stroke_round_rect(785, 290, 882, 340, 20, 3, SOFA_SHADOW)

    # sofa base / seat deck
    canvas.fill_round_rect(140, 430, 820, 560, 20, SOFA)
    canvas.stroke_round_rect(140, 430, 820, 560, 20, 4, SOFA_SHADOW)

    # front skirt
    canvas.fill_rect(150, 540, 810, 585, SOFA_DARK)
    canvas.draw_thick_line(150, 540, 810, 540, 3, SOFA_SHADOW)
    # legs
    for lx in (190, 360, 600, 770):
        canvas.fill_rect(lx, 585, lx + 18, 620, (90, 60, 35))
        canvas.fill_rect(lx, 585, lx + 18, 592, (120, 85, 55))

    # seat cushions (three)
    # left cushion
    canvas.fill_round_rect(165, 360, 365, 500, 18, SOFA_LIGHT)
    canvas.stroke_round_rect(165, 360, 365, 500, 18, 3, CUSHION_LINE)
    # right cushion
    canvas.fill_round_rect(595, 360, 795, 500, 18, SOFA_LIGHT)
    canvas.stroke_round_rect(595, 360, 795, 500, 18, 3, CUSHION_LINE)

    # middle cushion - intact base but will be torn
    canvas.fill_round_rect(365, 360, 595, 500, 18, SOFA_LIGHT)
    canvas.stroke_round_rect(365, 360, 595, 500, 18, 3, CUSHION_LINE)

    # cushion tuft lines (subtle)
    for (x0, x1) in [(200, 330), (630, 760)]:
        canvas.draw_thick_line((x0 + x1)//2, 385, (x0 + x1)//2, 475, 2, (100, 145, 165))
    # a small button on left/right
    canvas.fill_circle(265, 430, 5, (100, 145, 165))
    canvas.fill_circle(695, 430, 5, (100, 145, 165))

    # back cushions
    canvas.fill_round_rect(190, 300, 380, 390, 20, (105, 150, 168))
    canvas.stroke_round_rect(190, 300, 380, 390, 20, 3, CUSHION_LINE)
    canvas.fill_round_rect(390, 295, 570, 390, 20, (100, 145, 165))
    canvas.stroke_round_rect(390, 295, 570, 390, 20, 3, CUSHION_LINE)
    canvas.fill_round_rect(580, 300, 770, 390, 20, (105, 150, 168))
    canvas.stroke_round_rect(580, 300, 770, 390, 20, 3, CUSHION_LINE)

def draw_burst_hole(canvas: Canvas) -> None:
    # The middle cushion has exploded. Dark torn cavity behind the dog.
    cavity = [
        (385, 388), (420, 362), (455, 378), (492, 355), (525, 372),
        (558, 392), (570, 425), (548, 452), (510, 462), (472, 448),
        (438, 462), (402, 445), (388, 418)
    ]
    canvas.fill_polygon(cavity, FABRIC_HOLE)
    inner = [
        (412, 400), (442, 382), (480, 392), (520, 380), (545, 404),
        (538, 434), (505, 444), (472, 436), (438, 444), (414, 424)
    ]
    canvas.fill_polygon(inner, (40, 58, 72))
    # Depressed cushion rim around the hole
    canvas.stroke_ellipse(480, 418, 108, 60, 2, (70, 105, 125))
    # clearer torn seam line across cushion (asymmetric, jagged)
    seam = [(352, 402), (378, 392), (402, 404), (430, 390), (458, 405),
            (488, 388), (516, 404), (544, 392), (572, 402), (602, 394)]
    for i in range(len(seam) - 1):
        x0, y0 = seam[i]
        x1, y1 = seam[i + 1]
        canvas.draw_thick_line(x0, y0, x1, y1, 3, (245, 235, 220))
        canvas.draw_thick_line(x0, y0 + 2, x1, y1 + 2, 2, FABRIC_TEAR)
    # exposed fabric edge shading under seam
    canvas.draw_thick_line(360, 408, 600, 408, 2, CUSHION_LINE)


def draw_burst_flaps(canvas: Canvas) -> None:
    # Torn fabric flaps around the hole (drawn after dog so tear reads clearly)
    # Asymmetric top flaps (left larger, right smaller/sharper) to feel like a rip.
    top_flap_l = [(382, 406), (398, 358), (428, 386), (452, 348), (476, 392),
                  (456, 402), (432, 380), (406, 404)]
    top_flap_r = [(500, 392), (522, 356), (540, 384), (566, 368), (578, 408),
                  (552, 400), (532, 382), (514, 398)]
    canvas.fill_polygon(top_flap_l, SOFA_LIGHT)
    canvas.stroke_polygon(top_flap_l, 3, FABRIC_TEAR, close=True)
    canvas.fill_polygon(top_flap_r, SOFA_LIGHT)
    canvas.stroke_polygon(top_flap_r, 3, FABRIC_TEAR, close=True)

    # bottom flap (front lip) - jagged, uneven
    bot_flap = [(388, 424), (412, 452), (438, 434), (462, 460), (488, 438),
                (518, 458), (548, 436), (572, 450), (558, 468), (525, 478),
                (492, 462), (464, 480), (436, 462), (408, 474)]
    canvas.fill_polygon(bot_flap, SOFA)
    canvas.stroke_polygon(bot_flap, 3, FABRIC_TEAR, close=True)

    # ripped seam jagged edge highlight (clearer torn seam line)
    tear_line = [(386, 412), (408, 394), (432, 412), (456, 390), (482, 410),
                 (506, 392), (530, 410), (552, 396), (576, 410)]
    for i in range(len(tear_line) - 1):
        x0, y0 = tear_line[i]
        x1, y1 = tear_line[i + 1]
        canvas.draw_thick_line(x0, y0, x1, y1, 3, (245, 235, 220))  # exposed seam thread
        canvas.draw_thick_line(x0, y0 + 2, x1, y1 + 2, 2, FABRIC_TEAR)

    # loose threads (a few, varied)
    for (x0, y0, x1, y1) in [(430, 400, 420, 426), (505, 398, 518, 428), (472, 412, 468, 438),
                             (446, 358, 438, 338), (530, 366, 542, 344), (560, 402, 586, 418)]:
        canvas.draw_thick_line(x0, y0, x1, y1, 2, (235, 225, 210))

    # stuffing spilling over the cushion front edge (bursting out)
    for (cxp, cyp, rx, ry) in [(438, 476, 30, 19), (482, 486, 36, 22), (526, 476, 28, 18)]:
        canvas.fill_ellipse(cxp, cyp, rx, ry, FLUFF)
        canvas.stroke_ellipse(cxp, cyp, rx, ry, 2, FLUFF_STROKE)
    # extra stuffing pouring out from under dog area
    for (cxp, cyp, rx, ry) in [(398, 460, 24, 15), (566, 458, 24, 15), (482, 498, 40, 15)]:
        canvas.fill_ellipse(cxp, cyp, rx, ry, FLUFF)
        canvas.stroke_ellipse(cxp, cyp, rx, ry, 2, FLUFF_STROKE)
    # little fluff bits on seat front
    for (cxp, cyp, r) in [(418, 502, 10), (452, 508, 8), (500, 506, 9), (540, 500, 10), (388, 494, 7), (576, 492, 7)]:
        canvas.fill_circle(cxp, cyp, r, FLUFF)
        canvas.fill_circle(cxp - 2, cyp - 2, max(2, r - 4), (255, 252, 248))



def draw_fluff_cloud(canvas: Canvas, cx: float, cy: float, scale: float = 1.0, shade: bool = True) -> None:
    # A puffy cloud made of overlapping circles/ellipses
    blobs = [
        (0, 0, 26, 20),
        (-22, 4, 20, 16),
        (22, 4, 20, 16),
        (-10, -12, 18, 14),
        (12, -12, 18, 14),
        (0, 10, 22, 14),
    ]
    # shadow pass
    if shade:
        for dx, dy, rx, ry in blobs:
            canvas.fill_ellipse(cx + dx * scale + 3, cy + dy * scale + 3, rx * scale, ry * scale, FLUFF_SHADOW)
    # main
    for dx, dy, rx, ry in blobs:
        canvas.fill_ellipse(cx + dx * scale, cy + dy * scale, rx * scale, ry * scale, FLUFF)
    # highlights
    for dx, dy, rx, ry in blobs[:4]:
        canvas.fill_ellipse(cx + dx * scale - 3, cy + dy * scale - 3, rx * scale * 0.55, ry * scale * 0.55, (255, 253, 250))
    # outline suggestion (sparse) - use a few arcs by drawing slightly larger darker ellipses behind? 
    # Instead do a soft outline with strokes on select blobs
    for dx, dy, rx, ry in blobs:
        # draw dotted-ish outline by manual points
        rrx, rry = rx * scale, ry * scale
        steps = max(24, int(2 * math.pi * max(rrx, rry) / 2))
        for i in range(steps):
            if i % 3 == 0:  # sparse to keep it soft/cartoon
                a = 2 * math.pi * i / steps
                px = int(cx + dx * scale + rrx * math.cos(a))
                py = int(cy + dy * scale + rry * math.sin(a))
                canvas.blend_px(px, py, FLUFF_STROKE, 0.5)


def draw_small_fluff(canvas: Canvas, cx: float, cy: float, r: float) -> None:
    canvas.fill_circle(cx + 2, cy + 2, r, FLUFF_SHADOW)
    canvas.fill_circle(cx, cy, r, FLUFF)
    canvas.fill_circle(cx - r * 0.25, cy - r * 0.25, r * 0.55, (255, 253, 250))
    # tiny outline dots
    steps = max(12, int(2 * math.pi * r))
    for i in range(steps):
        if i % 4 == 0:
            a = 2 * math.pi * i / steps
            px = int(cx + r * math.cos(a))
            py = int(cy + r * math.sin(a))
            canvas.blend_px(px, py, FLUFF_STROKE, 0.6)


def draw_fluff_behind(canvas: Canvas) -> None:
    # Big burst clouds around the tear (behind dog). Asymmetric: a couple large, a few small.
    draw_fluff_cloud(canvas, 350, 330, 1.15)   # large left puff
    draw_fluff_cloud(canvas, 610, 325, 0.85)   # smaller right puff
    draw_fluff_cloud(canvas, 478, 255, 1.25)   # main plume above dog (big)
    draw_fluff_cloud(canvas, 405, 250, 0.60)   # small
    draw_fluff_cloud(canvas, 575, 245, 0.78)   # medium
    # extra burst puffs right at seam level (uneven sizes)
    draw_small_fluff(canvas, 332, 372, 14)
    draw_small_fluff(canvas, 628, 362, 9)
    draw_small_fluff(canvas, 445, 228, 8)
    draw_small_fluff(canvas, 520, 232, 12)

    # drifting puffs in air - implied drift outward/upward from seam
    positions = [
        (260, 275, 18), (705, 285, 14), (230, 360, 13), (740, 355, 16),
        (310, 210, 12), (650, 218, 15), (480, 188, 11), (170, 320, 10),
        (800, 315, 11), (140, 410, 12), (830, 405, 10),
        # light fill toward corners/edges so no big empty areas
        (90, 170, 9), (870, 175, 8), (110, 560, 9), (855, 560, 8),
        (60, 360, 7), (900, 345, 7),
    ]
    for cx, cy, r in positions:
        draw_small_fluff(canvas, cx, cy, r)


def draw_fluff_front(canvas: Canvas) -> None:
    # fluff on floor (foreground) - varied sizes, light corner fill
    floor_fluffs = [
        (250, 640, 16), (300, 662, 11), (360, 635, 9), (420, 658, 14),
        (540, 662, 12), (610, 640, 10), (670, 668, 15), (730, 645, 9),
        (200, 678, 8), (760, 682, 9), (480, 684, 7), (580, 692, 7),
        (340, 692, 6), (150, 652, 8), (820, 656, 8),
        (110, 700, 7), (860, 700, 7), (70, 620, 6), (900, 625, 6),
    ]
    for cx, cy, r in floor_fluffs:
        draw_small_fluff(canvas, cx, cy, r)

    # fluff stuck on sofa sides / front
    for cx, cy, r in [(165, 468, 10), (805, 462, 8), (350, 512, 8), (610, 510, 9)]:
        draw_small_fluff(canvas, cx, cy, r)

    # a couple of puffs drifting lower in front of sofa to sell motion
    draw_small_fluff(canvas, 295, 558, 9)
    draw_small_fluff(canvas, 665, 562, 10)

def draw_golden_retriever(canvas: Canvas) -> None:
    """
    Draw a golden retriever sitting proudly in the middle of the burst cushion.
    The pose: front paws together on cushion, chest out, head up, innocent.
    Coordinates are tuned for the 960x720 canvas.
    """
    # Anchor / center (dog scaled up to read clearly at small size)
    cx = 480
    seat_y = 486  # where paws rest
    S = 1.18  # size scale for a bigger, more central dog (~45% frame height)

    def sx(v: float) -> float:
        return cx + (v - 480) * S

    def sy(v: float) -> float:
        return seat_y + (v - 470) * S

    def ss(v: float) -> float:
        return v * S

    # --- Tail (behind body, mid wag) ---
    # Tail curves up-right with a visible wag arc (motion lines added later)
    tail_pts = []
    tail_base_x, tail_base_y = sx(480 + 85), sy(470 - 40)
    for i in range(20):
        t = i / 19.0
        ang = math.radians(-75 + 95 * t)  # higher wag arc
        length = ss(90) * (0.3 + 0.7 * t)
        tx = tail_base_x + math.cos(ang) * length * 0.55 + t * ss(60)
        ty = tail_base_y - math.sin(ang) * length - t * ss(28)
        tail_pts.append((tx, ty))
    # build a thick tail polygon by offsetting
    tail_poly = []
    for i, (px, py) in enumerate(tail_pts):
        t = i / max(1, len(tail_pts) - 1)
        w = ss(14) * (1 - t * 0.6)
        if i < len(tail_pts) - 1:
            nx = -(tail_pts[i + 1][1] - py)
            ny = (tail_pts[i + 1][0] - px)
        else:
            nx = -(py - tail_pts[i - 1][1])
            ny = (px - tail_pts[i - 1][0])
        nl = math.hypot(nx, ny) or 1
        nx, ny = nx / nl, ny / nl
        tail_poly.append((px + nx * w, py + ny * w))
    for i in range(len(tail_pts) - 1, -1, -1):
        px, py = tail_pts[i]
        t = i / max(1, len(tail_pts) - 1)
        w = ss(14) * (1 - t * 0.6)
        if i < len(tail_pts) - 1:
            nx = -(tail_pts[i + 1][1] - py)
            ny = (tail_pts[i + 1][0] - px)
        else:
            nx = -(py - tail_pts[i - 1][1])
            ny = (px - tail_pts[i - 1][0])
        nl = math.hypot(nx, ny) or 1
        nx, ny = nx / nl, ny / nl
        tail_poly.append((px - nx * w, py - ny * w))
    canvas.fill_polygon(tail_poly, DOG_GOLD)
    canvas.stroke_polygon(tail_poly, 2, DOG_OUTLINE)
    # feathery tail tip
    for dx, dy in [(8, -6), (14, -2), (10, 5)]:
        canvas.fill_ellipse(tail_pts[-1][0] + ss(dx), tail_pts[-1][1] + ss(dy), ss(10), ss(6), DOG_GOLD_LIGHT)
    # wag motion arc (small charm detail)
    wag_cx, wag_cy = tail_pts[-1][0] + ss(8), tail_pts[-1][1] - ss(2)
    for i in range(2):
        r = ss(18 + i * 10)
        arc_pts = []
        for k in range(12):
            a = math.radians(-70 + k * 10)
            arc_pts.append((wag_cx + r * math.cos(a), wag_cy + r * math.sin(a)))
        for k in range(len(arc_pts) - 1):
            canvas.draw_thick_line(arc_pts[k][0], arc_pts[k][1], arc_pts[k + 1][0], arc_pts[k + 1][1], 2, (120, 95, 70))

    # --- Body (sitting) ---
    # Lower body / haunches - big rounded shape sitting on cushion
    canvas.fill_ellipse(sx(480), sy(460), ss(95), ss(70), DOG_GOLD)
    canvas.stroke_ellipse(sx(480), sy(460), ss(95), ss(70), 3, DOG_OUTLINE)

    # Chest (upper body) - proud, puffed out
    canvas.fill_ellipse(sx(480), sy(385), ss(70), ss(75), DOG_GOLD)
    # chest highlight
    canvas.fill_ellipse(sx(480), sy(400), ss(45), ss(55), DOG_GOLD_LIGHT)
    canvas.fill_ellipse(sx(480), sy(410), ss(32), ss(42), DOG_CREAM)
    # belly fluff at bottom of chest
    canvas.fill_ellipse(sx(480), sy(445), ss(50), ss(25), DOG_CREAM)

    # shoulders/upper legs sides
    canvas.fill_ellipse(sx(422), sy(415), ss(28), ss(55), DOG_GOLD_DARK)
    canvas.fill_ellipse(sx(538), sy(415), ss(28), ss(55), DOG_GOLD_DARK)
    canvas.fill_ellipse(sx(425), sy(410), ss(24), ss(48), DOG_GOLD)
    canvas.fill_ellipse(sx(535), sy(410), ss(24), ss(48), DOG_GOLD)

    # --- Front legs/paws planted together ---
    # left leg
    canvas.fill_round_rect(int(sx(428)), int(sy(410)), int(sx(468)), int(sy(500)), int(ss(14)), DOG_GOLD)
    canvas.stroke_round_rect(int(sx(428)), int(sy(410)), int(sx(468)), int(sy(500)), int(ss(14)), 3, DOG_OUTLINE)
    # right leg
    canvas.fill_round_rect(int(sx(492)), int(sy(410)), int(sx(532)), int(sy(500)), int(ss(14)), DOG_GOLD)
    canvas.stroke_round_rect(int(sx(492)), int(sy(410)), int(sx(532)), int(sy(500)), int(ss(14)), 3, DOG_OUTLINE)
    # paws
    for px in (sx(448), sx(512)):
        canvas.fill_ellipse(px, sy(498), ss(28), ss(16), DOG_CREAM)
        canvas.stroke_ellipse(px, sy(498), ss(28), ss(16), 2, DOG_OUTLINE)
        for dx in (-10, 0, 10):
            canvas.fill_ellipse(px + ss(dx), sy(503), ss(5), ss(4), (220, 190, 160))
        canvas.fill_ellipse(px, sy(494), ss(7), ss(5), (210, 175, 145))

    # little fluff between paws
    canvas.fill_ellipse(sx(480), sy(480), ss(18), ss(12), DOG_GOLD_LIGHT)

    # --- Head ---
    head_cx, head_cy = sx(480), sy(295)
    # ear backs (droopy golden retriever ears) - drawn behind head
    ear_l = [(head_cx - ss(55), head_cy - ss(10)), (head_cx - ss(105), head_cy + ss(20)),
             (head_cx - ss(110), head_cy + ss(70)), (head_cx - ss(85), head_cy + ss(90)),
             (head_cx - ss(60), head_cy + ss(60)), (head_cx - ss(45), head_cy + ss(20))]
    canvas.fill_polygon(ear_l, DOG_GOLD_DARK)
    canvas.stroke_polygon(ear_l, 3, DOG_OUTLINE)
    for i in range(4):
        ex = head_cx - ss(105) + ss(i * 5)
        ey = head_cy + ss(35) + ss(i * 15)
        canvas.fill_ellipse(ex, ey, ss(8), ss(12), DOG_GOLD)

    ear_r = [(head_cx + ss(55), head_cy - ss(10)), (head_cx + ss(105), head_cy + ss(20)),
             (head_cx + ss(110), head_cy + ss(70)), (head_cx + ss(85), head_cy + ss(90)),
             (head_cx + ss(60), head_cy + ss(60)), (head_cx + ss(45), head_cy + ss(20))]
    canvas.fill_polygon(ear_r, DOG_GOLD_DARK)
    canvas.stroke_polygon(ear_r, 3, DOG_OUTLINE)
    for i in range(4):
        ex = head_cx + ss(105) - ss(i * 5)
        ey = head_cy + ss(35) + ss(i * 15)
        canvas.fill_ellipse(ex, ey, ss(8), ss(12), DOG_GOLD)

    # head main
    canvas.fill_ellipse(head_cx, head_cy, ss(68), ss(62), DOG_GOLD)
    canvas.stroke_ellipse(head_cx, head_cy, ss(68), ss(62), 3, DOG_OUTLINE)

    # forehead fluff (tuft)
    for dx, dy, rx, ry in [(-18, -55, 18, 14), (0, -60, 16, 14), (18, -55, 18, 14), (0, -48, 24, 12)]:
        canvas.fill_ellipse(head_cx + ss(dx), head_cy + ss(dy), ss(rx), ss(ry), DOG_GOLD_LIGHT)
    canvas.stroke_ellipse(head_cx, head_cy, ss(68), ss(62), 3, DOG_OUTLINE)

    # cheek fluff
    canvas.fill_ellipse(head_cx - ss(55), head_cy + ss(10), ss(18), ss(22), DOG_GOLD_LIGHT)
    canvas.fill_ellipse(head_cx + ss(55), head_cy + ss(10), ss(18), ss(22), DOG_GOLD_LIGHT)

    # muzzle/snout
    canvas.fill_ellipse(head_cx, head_cy + ss(22), ss(42), ss(34), DOG_CREAM)
    canvas.stroke_ellipse(head_cx, head_cy + ss(22), ss(42), ss(34), 2, (170, 140, 100))

    # nose
    nose_cx, nose_cy = head_cx, head_cy + ss(8)
    canvas.fill_ellipse(nose_cx, nose_cy, ss(16), ss(12), DOG_NOSE)
    canvas.fill_ellipse(nose_cx - ss(4), nose_cy - ss(3), ss(5), ss(3), (90, 80, 75))
    canvas.fill_ellipse(nose_cx - ss(6), nose_cy + ss(4), ss(3), ss(2), (20, 15, 12))
    canvas.fill_ellipse(nose_cx + ss(6), nose_cy + ss(4), ss(3), ss(2), (20, 15, 12))

    # mouth - tiny content smile (innocent, "who me?")
    canvas.draw_thick_line(nose_cx, nose_cy + ss(10), nose_cx, nose_cy + ss(18), 2, (80, 55, 40))
    canvas.draw_thick_line(nose_cx - ss(12), nose_cy + ss(24), nose_cx, nose_cy + ss(18), 2, (80, 55, 40))
    canvas.draw_thick_line(nose_cx, nose_cy + ss(18), nose_cx + ss(12), nose_cy + ss(24), 2, (80, 55, 40))
    # tiny tongue tip peek
    canvas.fill_ellipse(nose_cx + ss(4), nose_cy + ss(24), ss(5), ss(4), DOG_TONGUE)
    canvas.fill_ellipse(nose_cx + ss(4), nose_cy + ss(22), ss(5), ss(3), DOG_CREAM)

    # --- Eyes (wide innocent) ---
    ex_l, ey = head_cx - ss(28), head_cy - ss(10)
    canvas.fill_ellipse(ex_l, ey, ss(14), ss(15), DOG_EYE_WHITE)
    canvas.stroke_ellipse(ex_l, ey, ss(14), ss(15), 2, DOG_OUTLINE)
    canvas.fill_ellipse(ex_l + ss(2), ey + ss(2), ss(9), ss(10), (70, 45, 30))
    canvas.fill_ellipse(ex_l + ss(2), ey + ss(3), ss(7), ss(8), DOG_EYE)
    canvas.fill_circle(ex_l - ss(2), ey - ss(3), max(2, int(ss(3))), WHITE)
    canvas.fill_circle(ex_l + ss(5), ey + ss(2), max(1, int(ss(2))), WHITE)
    canvas.draw_thick_line(ex_l - ss(14), ey - ss(8), ex_l + ss(14), ey - ss(10), 2, DOG_OUTLINE)

    ex_r = head_cx + ss(28)
    canvas.fill_ellipse(ex_r, ey, ss(14), ss(15), DOG_EYE_WHITE)
    canvas.stroke_ellipse(ex_r, ey, ss(14), ss(15), 2, DOG_OUTLINE)
    canvas.fill_ellipse(ex_r - ss(2), ey + ss(2), ss(9), ss(10), (70, 45, 30))
    canvas.fill_ellipse(ex_r - ss(2), ey + ss(3), ss(7), ss(8), DOG_EYE)
    canvas.fill_circle(ex_r - ss(6), ey - ss(3), max(2, int(ss(3))), WHITE)
    canvas.fill_circle(ex_r + ss(1), ey + ss(2), max(1, int(ss(2))), WHITE)
    canvas.draw_thick_line(ex_r - ss(14), ey - ss(10), ex_r + ss(14), ey - ss(8), 2, DOG_OUTLINE)

    # single raised brow (charm detail) - innocent "who, me?"
    canvas.draw_thick_line(head_cx + ss(10), head_cy - ss(38), head_cx + ss(44), head_cy - ss(44), 2, (120, 85, 50))
    # the other brow stays relaxed/lower
    canvas.draw_thick_line(head_cx - ss(42), head_cy - ss(33), head_cx - ss(16), head_cy - ss(35), 2, (120, 85, 50))

    # muzzle whisker dots
    for dx, dy in [(-18, 18), (-24, 24), (-16, 28), (18, 18), (24, 24), (16, 28)]:
        canvas.fill_circle(head_cx + ss(dx), head_cy + ss(dy), 1, (140, 110, 80))

    # collar
    collar_y = head_cy + ss(70)
    canvas.fill_round_rect(int(head_cx - ss(40)), int(collar_y), int(head_cx + ss(40)), int(collar_y + ss(18)), int(ss(6)), (200, 50, 50))
    canvas.stroke_round_rect(int(head_cx - ss(40)), int(collar_y), int(head_cx + ss(40)), int(collar_y + ss(18)), int(ss(6)), 2, (140, 30, 30))
    canvas.fill_circle(head_cx, collar_y + ss(24), ss(8), (240, 200, 80))
    canvas.stroke_ellipse(head_cx, collar_y + ss(24), ss(8), ss(8), 2, (180, 140, 40))
    canvas.fill_circle(head_cx, collar_y + ss(24), ss(2), (180, 140, 40))

def draw_fluff_on_dog(canvas: Canvas) -> None:
    # Some fluff stuck on the dog's head and body to sell the "I was not involved" joke
    draw_small_fluff(canvas, 448, 240, 11)  # on head tuft (charm detail)
    draw_small_fluff(canvas, 540, 258, 8)
    draw_small_fluff(canvas, 418, 345, 9)   # on shoulder
    draw_small_fluff(canvas, 555, 340, 8)
    draw_small_fluff(canvas, 480, 415, 7)   # on chest
    # a little tuft on ear
    draw_small_fluff(canvas, 360, 315, 8)
    # fluff puffing up around where dog sits (he's planted in the burst)
    draw_small_fluff(canvas, 388, 462, 12)
    draw_small_fluff(canvas, 572, 458, 10)
    draw_small_fluff(canvas, 482, 512, 9)


def draw_caption(canvas: Canvas) -> None:
    # Hand-lettered caption at bottom. Short and readable.
    # A small banner strip for legibility
    banner_top = 650
    canvas.fill_rect(0, banner_top, canvas.w - 1, canvas.h - 1, (250, 245, 238))
    canvas.draw_thick_line(0, banner_top, canvas.w, banner_top, 3, (60, 50, 45))
    # Caption text
    text = "I HAVE NO IDEA WHAT HAPPENED."
    scale = 3
    draw_text_centered(canvas, canvas.w // 2, banner_top + 22, text, scale, (35, 30, 28), spacing=1)


def draw_signature(canvas: Canvas) -> None:
    # tiny artist mark, not a date
    draw_text(canvas, 900, 628, "MF", 1, (150, 135, 125), spacing=1)

def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    chunk = chunk_type + data
    crc = zlib.crc32(chunk) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk + struct.pack(">I", crc)


def write_png_rgb(path: str, width: int, height: int, rgb: bytes) -> None:
    # PNG signature
    sig = b"\x89PNG\r\n\x1a\n"
    # IHDR
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit, truecolor
    # IDAT: scanlines with filter 0
    raw = bytearray()
    row_bytes = width * 3
    for y in range(height):
        raw.append(0)  # filter type 0
        start = y * row_bytes
        raw.extend(rgb[start:start + row_bytes])
    # Use fixed compression settings for determinism
    compressor = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=15, memLevel=8, strategy=zlib.Z_DEFAULT_STRATEGY)
    compressed = compressor.compress(bytes(raw)) + compressor.flush()
    idat = compressed

    with open(path, 'wb') as f:
        f.write(sig)
        f.write(png_chunk(b'IHDR', ihdr))
        # Write IDAT in one chunk (deterministic)
        f.write(png_chunk(b'IDAT', idat))
        f.write(png_chunk(b'IEND', b''))

def render() -> Canvas:
    canvas = Canvas(WIDTH, HEIGHT, (255, 255, 255))
    draw_room(canvas)
    draw_sofa(canvas)
    # burst hole in cushion (behind dog)
    draw_burst_hole(canvas)
    # Fluff behind/around (some behind dog)
    draw_fluff_behind(canvas)
    # dog sits in the burst cushion (on top)
    draw_golden_retriever(canvas)
    # torn fabric edges in front of dog so the rip reads
    draw_burst_flaps(canvas)
    # foreground fluff and fluff on dog
    draw_fluff_front(canvas)
    draw_fluff_on_dog(canvas)
    # caption
    draw_caption(canvas)
    draw_signature(canvas)
    # border/frame line for editorial cartoon feel
    for t in range(4):
        # outer border
        # top
        for x in range(WIDTH):
            canvas.set_px(x, t, (40, 35, 30))
            canvas.set_px(x, HEIGHT - 1 - t, (40, 35, 30))
        for y in range(HEIGHT):
            canvas.set_px(t, y, (40, 35, 30))
            canvas.set_px(WIDTH - 1 - t, y, (40, 35, 30))
    return canvas


def main() -> None:
    out_dir = os.environ.get("OUT_DIR", "/output")
    # Also accept relative paths naturally; if it's relative, make it relative to cwd.
    # But we must be absolute-safe: default is /output.
    if not out_dir:
        out_dir = "/output"
    # Normalize: if user passes "out" (relative) we keep it relative to cwd.
    out_path = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)

    canvas = render()
    write_png_rgb(out_path, canvas.w, canvas.h, bytes(canvas.buf))

    # Self-checks (basic)
    size = os.path.getsize(out_path)
    if size > 1024 * 1024:
        raise SystemExit(f"ERROR: output too large: {size} bytes")
    # verify PNG signature
    with open(out_path, 'rb') as f:
        sig = f.read(8)
    if sig != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("ERROR: invalid PNG signature")
    print(f"Wrote {out_path} ({size} bytes, {canvas.w}x{canvas.h})")


if __name__ == "__main__":
    main()
