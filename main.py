#!/usr/bin/env python3
"""The World in One Day -- Friday, 4 December 2026.

A program that draws one 1024x1024 picture summing up the world's news
of Friday 4 December 2026 and writes it to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png when that is set).

Everything here is drawn from scratch with the Python standard library
only: a hand-made 5x7 bitmap font, a small raster of rectangles, lines,
circles and triangles, and a hand-rolled PNG encoder. No network, no
randomness, no clock: running it twice writes the same bytes.

The six stories were checked against Reuters, AP, AFP, WMO and UN News
reporting of 4 December 2026:

  1. Venezuela -- Edmundo Gonzalez returns from 27 months in exile.
  2. Russia -- blast kills five at the Sarov nuclear arms centre.
  3. Europe -- Moscow summons UK and French envoys over a disputed
     "transcript" of a Macron-Burnham call; Kyiv is struck again.
  4. Haiti -- Haitian and Salvadoran forces retake a gang stronghold
     in Carrefour by sea, with boats, helicopters and a robot dog.
  5. Climate -- WMO: the strongest El Nino on record, set to last
     well into 2027; November first broke 2C above pre-industrial.
  6. United States -- payrolls unexpectedly fall by 6,000 in November.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---- palette ---------------------------------------------------------
PAPER = (246, 241, 229)   # warm newsprint cream
INK = (26, 26, 26)        # near-black ink
NAVY = (31, 56, 100)      # masthead blue
NAVY_DARK = (22, 40, 72)
RED = (179, 39, 30)       # accent red
GOLD = (212, 160, 60)
SKY = (135, 178, 214)
SKY_DARK = (70, 110, 150)
SEA = (38, 110, 150)
SEA_DARK = (24, 74, 110)
GREY = (110, 110, 104)
GREY_LIGHT = (210, 205, 190)
WHITE = (255, 255, 255)
CARD = (255, 253, 247)    # card white, a touch warmer than pure white
ORANGE = (224, 122, 40)
YELLOW = (240, 200, 60)
GREEN = (46, 125, 70)


class Canvas:
    """A plain RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = color[0]
                self.px[i + 1] = color[1]
                self.px[i + 2] = color[2]

    def hline(self, x0, x1, y, color):
        if x0 > x1:
            x0, x1 = x1, x0
        self.rect(x0, y, x1 - x0 + 1, 1, color)

    def vline(self, x, y0, y1, color):
        if y0 > y1:
            y0, y1 = y1, y0
        self.rect(x, y0, 1, y1 - y0 + 1, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        """Filled circle."""
        for yy in range(cy - r, cy + r + 1):
            half = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
            self.hline(cx - half, cx + half, yy, color)

    def ring(self, cx, cy, r, thick, color):
        for k in range(thick):
            rr = r - k
            for yy in range(cy - rr, cy + rr + 1):
                half = int(math.sqrt(max(0, rr * rr - (yy - cy) ** 2)))
                self.set(cx - half, yy, color)
                self.set(cx + half, yy, color)

    def triangle(self, ax, ay, bx, by, cx, cy, color):
        """Filled triangle, scanline fill."""
        pts = sorted([(ax, ay), (bx, by), (cx, cy)], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        def edge_x(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(max(0, y0), min(self.h, y2 + 1)):
            if y < y1:
                xa = edge_x(x0, y0, x1, y1, y)
                xb = edge_x(x0, y0, x2, y2, y)
            else:
                xa = edge_x(x1, y1, x2, y2, y)
                xb = edge_x(x0, y0, x2, y2, y)
            self.hline(int(min(xa, xb)), int(max(xa, xb)), y, color)

    def border(self, x, y, w, h, color, t=2):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

# ---- bitmap font -----------------------------------------------------
# A hand-drawn 5x7 pixel font. Each glyph is 7 rows of 5 cells,
# "1" = ink, "0" = blank. Designed for this picture only.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("00100", "00100", "11110", "00100", "00100", "00100", "00010"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "10001", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "\u00b0": ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
    "\u00e1": ("00010", "00100", "01110", "00001", "01111", "10001", "01111"),
    "\u00e9": ("00010", "00100", "01110", "10001", "11111", "10000", "01110"),
    "\u00ed": ("00010", "00100", "00000", "01100", "00100", "00100", "01110"),
    "\u00f3": ("00010", "00100", "01110", "10001", "10001", "10001", "01110"),
    "\u00fa": ("00010", "00100", "10001", "10001", "10001", "10011", "01101"),
    "\u00f1": ("00110", "01001", "00000", "11110", "10001", "10001", "10001"),
    "\u00c1": ("00010", "00100", "01110", "10001", "10001", "11111", "10001"),
    "\u00c9": ("00010", "00100", "11111", "10000", "11110", "10000", "11111"),
    "\u00d1": ("01010", "10101", "10001", "11001", "10101", "10011", "10001"),
}

UNKNOWN_GLYPH = ("01110", "10001", "10001", "10001", "10001", "10001", "01110")


def text_width(text, scale):
    """Advance width in pixels of one line at a scale."""
    return len(text) * 6 * scale


def draw_glyph(cv, x, y, glyph, scale, color):
    for row in range(7):
        bits = glyph[row]
        for col in range(5):
            if bits[col] == "1":
                cv.rect(x + col * scale, y + row * scale, scale, scale, color)


def draw_text(cv, x, y, text, scale, color):
    """Draw one line, no wrapping. Returns the y just below the line."""
    cx = x
    for ch in text:
        draw_glyph(cv, cx, y, FONT.get(ch, UNKNOWN_GLYPH), scale, color)
        cx += 6 * scale
    return y + 7 * scale


def draw_text_centered(cv, cx, y, text, scale, color):
    draw_text(cv, cx - text_width(text, scale) // 2, y, text, scale, color)


def wrap_text(text, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            add = w if not cur else cur + " " + w
            if len(add) <= max_chars:
                cur = add
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


def draw_paragraph(cv, x, y, text, scale, color, max_width, line_gap=4):
    """Draw wrapped text. Returns the y just below the last line."""
    max_chars = max(1, max_width // (6 * scale))
    for line in wrap_text(text, max_chars):
        y = draw_text(cv, x, y, line, scale, color)
        y += line_gap
    return y

# ---- png encoder ------------------------------------------------------
def encode_png(rgb, w, h):
    """Encode an RGB bytearray as a PNG. No ancillary chunks, so the
    output is a pure function of the pixels: deterministic."""
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = w * 3
    for yy in range(h):
        raw.append(0)  # filter: none
        raw += rgb[yy * stride:(yy + 1) * stride]
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


# ---- little pictures --------------------------------------------------
def pic_lead(cv, x, y, w, h):
    """Dawn over Caracas: striped sky, sun, skyline, Venezuelan flag."""
    band = h // 3
    cv.rect(x, y, w, band, (232, 126, 58))
    cv.rect(x, y + band, w, band, (240, 178, 90))
    cv.rect(x, y + 2 * band, w, h - 2 * band, (248, 220, 160))
    cv.disc(x + w - 70, y + 52, 30, (255, 236, 170))
    cv.ring(x + w - 70, y + 52, 38, 3, (255, 220, 130))
    base = y + h - 14
    heights = [46, 70, 56, 88, 62, 96, 74, 58, 84, 66]
    bw = w // len(heights)
    for i, bh in enumerate(heights):
        bx = x + i * bw + 2
        cv.rect(bx, base - bh, bw - 4, bh, (52, 52, 66))
        for wy in range(base - bh + 8, base - 6, 14):
            cv.rect(bx + 4, wy, 4, 6, (240, 200, 110))
    # flag on the tallest tower
    pole_x = x + 5 * bw + bw // 2
    cv.vline(pole_x, base - 96 - 34, base - 96, INK)
    fx, fy = pole_x + 1, base - 96 - 32
    cv.rect(fx, fy, 44, 10, (252, 210, 0))
    cv.rect(fx, fy + 10, 44, 10, (0, 60, 160))
    cv.rect(fx, fy + 20, 44, 10, (200, 30, 30))
    for sx in (8, 20, 32):
        cv.disc(fx + sx, fy + 15, 2, WHITE)


def pic_sarov(cv, x, y, w, h):
    """Night plant, blast starburst, drifting smoke. Drawn for a
    short wide band: nothing leaves the given rectangle."""
    cv.rect(x, y, w, h, NAVY_DARK)
    base = y + h - 4
    for bx, bh, bw in ((x + 10, 22, 52), (x + 70, 30, 40),
                       (x + 118, 18, 60), (x + w - 66, 26, 56)):
        cv.rect(bx, base - bh, bw, bh, (90, 96, 110))
        for wy in range(base - bh + 5, base - 4, 9):
            cv.rect(bx + 5, wy, 6, 4, (255, 220, 120))
    cx, cy = x + int(w * 0.60), y + h // 2 + 2
    for k in range(10):
        ang = k * math.pi / 5
        ex = int(cx + math.cos(ang) * 15)
        ey = int(cy + math.sin(ang) * 15)
        cv.triangle(cx, cy, ex, ey,
                    int(cx + math.cos(ang + 0.3) * 7),
                    int(cy + math.sin(ang + 0.3) * 7), ORANGE)
    cv.disc(cx, cy, 7, YELLOW)
    cv.disc(cx, cy, 4, WHITE)
    for sx, sy, sr in ((x + 26, y + 10, 6), (x + 44, y + 6, 4),
                       (x + w - 30, y + 9, 6)):
        cv.disc(sx, sy, sr, (150, 150, 160))


def pic_transcript(cv, x, y, w, h):
    """A document crossed out in red and a FAKE stamp, fitted to a
    short wide band."""
    cv.rect(x, y, w, h, (228, 222, 206))
    doc_w = w - 108
    cv.rect(x + 8, y + 6, doc_w, h - 12, WHITE)
    cv.border(x + 8, y + 6, doc_w, h - 12, GREY, 1)
    for i in range(3):
        ly = y + 14 + i * 11
        cv.rect(x + 16, ly, doc_w - 20 - (i % 2) * 30, 4, (160, 158, 148))
    cv.line(x + 12, y + 8, x + 8 + doc_w - 4, y + h - 8, RED)
    cv.line(x + 8 + doc_w - 4, y + 8, x + 12, y + h - 8, RED)
    sx, sy = x + w - 92, y + (h - 24) // 2
    cv.rect(sx, sy, 68, 24, RED)
    draw_text(cv, sx + 10, sy + 5, "FAKE", 2, WHITE)


def pic_haiti(cv, x, y, w, h):
    """Sea raid: boat below, helicopter above, morning sun. Fitted
    to a short band: nothing leaves the given rectangle."""
    cv.rect(x, y, w, h, (168, 208, 232))
    cv.disc(x + w - 26, y + 16, 10, (255, 226, 140))
    # helicopter
    hx, hy = x + 12, y + 10
    cv.rect(hx, hy + 5, 30, 9, (60, 60, 70))
    cv.rect(hx + 28, hy + 8, 16, 3, (60, 60, 70))
    cv.hline(hx - 4, hx + 36, hy + 1, INK)
    cv.disc(hx + 8, hy + 9, 3, SKY)
    # sea
    cv.rect(x, y + h - 30, w, 30, SEA)
    cv.rect(x, y + h - 30, w, 3, (120, 190, 220))
    for wx in range(x + 6, x + w - 10, 24):
        cv.hline(wx, wx + 10, y + h - 20, (140, 200, 230))
        cv.hline(wx + 8, wx + 18, y + h - 10, (140, 200, 230))
    # boat
    bx, by = x + w // 2 - 36, y + h - 42
    cv.vline(bx + 34, by - 20, by, INK)
    cv.triangle(bx + 36, by - 20, bx + 36, by - 6, bx + 60, by - 6, WHITE)
    cv.rect(bx, by, 70, 12, (120, 72, 40))
    cv.triangle(bx, by, bx + 10, by + 12, bx, by + 12, (120, 72, 40))
    cv.triangle(bx + 70, by, bx + 60, by + 12, bx + 70, by + 12,
                (120, 72, 40))
    cv.rect(bx + 8, by - 8, 26, 8, (90, 54, 30))
    # robot dog on the shore strip
    dx, dy = x + 10, y + h - 16
    cv.rect(dx, dy, 18, 6, (70, 70, 78))
    cv.rect(dx + 2, dy + 6, 3, 6, (70, 70, 78))
    cv.rect(dx + 13, dy + 6, 3, 6, (70, 70, 78))
    cv.rect(dx + 16, dy - 1, 6, 4, (70, 70, 78))
    cv.vline(dx + 19, dy - 8, dy - 1, (70, 70, 78))


def pic_elnino(cv, x, y, w, h):
    """Blazing sun over a warming ocean, with a thermometer. Fitted
    to a short band: nothing leaves the given rectangle."""
    cv.rect(x, y, w, h, (250, 226, 180))
    cx, cy = x + w // 2 - 16, y + 32
    for k in range(10):
        ang = k * math.pi / 5
        ex = int(cx + math.cos(ang) * 30)
        ey = int(cy + math.sin(ang) * 30)
        cv.triangle(cx, cy, ex, ey,
                    int(cx + math.cos(ang + 0.28) * 12),
                    int(cy + math.sin(ang + 0.28) * 12), ORANGE)
    cv.disc(cx, cy, 20, (232, 110, 40))
    cv.disc(cx, cy, 14, YELLOW)
    # waves
    for row, col in ((0, SEA), (1, SEA_DARK), (2, (20, 90, 140))):
        wy = y + h - 26 + row * 8
        prev = None
        for px in range(x, x + w + 1, 4):
            py = wy + int(3 * math.sin((px - x) / 14.0 + row * 1.7))
            if prev is not None:
                cv.line(prev[0], prev[1], px, py, col)
            prev = (px, py)
    cv.rect(x, y + h - 6, w, 6, (20, 90, 140))
    # thermometer
    tx = x + w - 30
    cv.rect(tx, y + 8, 12, 42, WHITE)
    cv.border(tx, y + 8, 12, 42, INK, 1)
    cv.rect(tx + 3, y + 20, 6, 30, RED)
    cv.disc(tx + 6, y + 54, 8, RED)


def pic_jobs(cv, x, y, w, h):
    """Payroll bars sliding down, last one red, with a falling
    arrow. Fitted to a short band: nothing leaves the rectangle."""
    cv.rect(x, y, w, h, (232, 230, 220))
    draw_text(cv, x + 10, y + 6, "-6,000", 2, RED)
    cv.line(x + 92, y + 10, x + w - 18, y + 28, RED)
    cv.line(x + w - 18, y + 28, x + w - 34, y + 26, RED)
    cv.line(x + w - 18, y + 28, x + w - 20, y + 42, RED)
    base = y + h - 18
    bars = [("JUL", 18, GREY), ("AUG", 21, GREY), ("SEP", 14, GREY),
            ("OCT", 24, GREY), ("NOV", 8, RED)]
    bw = (w - 20) // len(bars)
    for i, (lab, bh, col) in enumerate(bars):
        bx = x + 10 + i * bw
        cv.rect(bx, base - bh, bw - 8, bh, col)
        draw_text(cv, bx + 2, base + 4, lab, 1, INK)

# ---- stories -----------------------------------------------------------
# Headlines and summaries are written for this picture from the
# reporting listed in the module docstring. Each card names its source.
STORIES = [
    {
        "kicker": "VENEZUELA",
        "headline": "Gonzalez comes home after 27 months in exile",
        "summary": (
            "Edmundo Gonzalez, widely seen as the winner of the 2024 "
            "election, lands in Caracas to a hero's welcome. Maria "
            "Corina Machado, the 2025 Nobel Peace Prize winner, "
            "greets him at the airport."
        ),
        "source": "AP / NPR",
        "pic": pic_lead,
    },
    {
        "kicker": "RUSSIA",
        "headline": "Blast kills 5 at nuclear arms centre",
        "summary": (
            "An explosion and fire at the Sarov weapons research "
            "site kills five. Officials say no radiation leaked."
        ),
        "source": "AP / REUTERS",
        "pic": pic_sarov,
    },
    {
        "kicker": "EUROPE",
        "headline": "Fake transcript row: envoys summoned",
        "summary": (
            "Moscow summons the UK and French envoys over a "
            "'transcript' both call a forgery. Kyiv is hit again."
        ),
        "source": "AFP / ARAB NEWS",
        "pic": pic_transcript,
    },
    {
        "kicker": "HAITI",
        "headline": "Troops storm gang stronghold by sea",
        "summary": (
            "Haitian and Salvadoran forces retake a power plant "
            "and coastguard base in Carrefour."
        ),
        "source": "AP / REUTERS",
        "pic": pic_haiti,
    },
    {
        "kicker": "CLIMATE",
        "headline": "Strongest El Nino ever recorded",
        "summary": (
            "The WMO warns the record El Nino lasts well into "
            "2027. November first passed 2\u00b0C."
        ),
        "source": "WMO / UN NEWS",
        "pic": pic_elnino,
    },
    {
        "kicker": "UNITED STATES",
        "headline": "US sheds 6,000 jobs in November",
        "summary": (
            "Payrolls fall by 6,000, far below a forecast gain of "
            "86,000. Jobless rate 4.0%."
        ),
        "source": "REUTERS / BLS",
        "pic": pic_jobs,
    },
]


def card_frame(cv, x, y, w, h):
    cv.rect(x, y, w, h, CARD)
    cv.border(x, y, w, h, (200, 194, 176), 1)
    cv.rect(x, y, w, 4, RED)


def kicker_line(cv, x, y, text):
    cv.rect(x, y + 2, 10, 10, RED)
    draw_text(cv, x + 18, y, text, 2, RED)


def build():
    cv = Canvas(W, H, PAPER)

    # ---- masthead ---------------------------------------------------
    cv.rect(0, 0, W, 116, NAVY)
    cv.rect(0, 116, W, 4, RED)
    draw_text_centered(cv, W // 2, 22, "THE WORLD IN ONE DAY", 4, WHITE)
    draw_text_centered(cv, W // 2, 60, "FRIDAY, 4 DECEMBER 2026", 2, GOLD)
    draw_text_centered(cv, W // 2, 86, "SIX STORIES THAT MADE THE DAY", 2, WHITE)

    # ---- lead story: Venezuela --------------------------------------
    lead = STORIES[0]
    card_frame(cv, 24, 132, 976, 272)
    kicker_line(cv, 44, 150, lead["kicker"])
    draw_paragraph(cv, 44, 176, lead["headline"], 3, INK, 560, line_gap=4)
    draw_paragraph(cv, 44, 238, lead["summary"], 2, INK, 560, line_gap=4)
    draw_text(cv, 44, 356, lead["source"], 2, GREY)
    cv.border(628, 148, 348, 240, (200, 194, 176), 1)
    lead["pic"](cv, 629, 149, 346, 238)

    # ---- second row: Russia, Europe ---------------------------------
    row2_y, row2_h = 420, 240
    row2_w = 476
    for i, story in enumerate(STORIES[1:3]):
        x = 24 + i * (row2_w + 24)
        card_frame(cv, x, row2_y, row2_w, row2_h)
        cv.border(x + 12, row2_y + 12, row2_w - 24, 56, (200, 194, 176), 1)
        story["pic"](cv, x + 13, row2_y + 13, row2_w - 26, 54)
        kicker_line(cv, x + 14, row2_y + 80, story["kicker"])
        draw_paragraph(cv, x + 14, row2_y + 102, story["headline"], 3,
                       INK, row2_w - 28, line_gap=4)
        draw_paragraph(cv, x + 14, row2_y + 158, story["summary"], 2,
                       INK, row2_w - 28, line_gap=4)
        draw_text(cv, x + 14, row2_y + 214, story["source"], 2, GREY)

    # ---- third row: Haiti, Climate, United States --------------------
    row3_y, row3_h = 676, 280
    row3_w = 314
    for i, story in enumerate(STORIES[3:6]):
        x = 24 + i * (row3_w + 16)
        card_frame(cv, x, row3_y, row3_w, row3_h)
        cv.border(x + 10, row3_y + 10, row3_w - 20, 78, (200, 194, 176), 1)
        story["pic"](cv, x + 11, row3_y + 11, row3_w - 22, 76)
        kicker_line(cv, x + 12, row3_y + 100, story["kicker"])
        draw_paragraph(cv, x + 12, row3_y + 122, story["headline"], 2,
                       INK, row3_w - 24, line_gap=4)
        draw_paragraph(cv, x + 12, row3_y + 164, story["summary"], 2,
                       INK, row3_w - 24, line_gap=4)
        draw_text(cv, x + 12, row3_y + 254, story["source"], 2, GREY)

    # ---- footer -------------------------------------------------------
    draw_text_centered(
        cv, W // 2, 968,
        "Sources: AP / Reuters / AFP / WMO / UN News / US Bureau of Labor Statistics",
        2, GREY)
    draw_text_centered(
        cv, W // 2, 988,
        "All six stories happened or were first reported on 4 December 2026.",
        2, GREY)
    draw_text_centered(cv, W // 2, 1006, "Drawn entirely in code - no photographs.",
                       2, GREY)
    return cv


def main():
    import hashlib
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    data = encode_png(cv.px, W, H)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, sha256 %s)"
          % (path, len(data), hashlib.sha256(data).hexdigest()))
    if len(data) > 1048576:
        print("WARNING: over the 1 MiB limit")


if __name__ == "__main__":
    main()
