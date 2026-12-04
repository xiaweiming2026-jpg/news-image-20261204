#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - Friday, 4 December 2026.

Draws a 1024x1024 dark news infographic summing up six world stories
from 4 December 2026, using only the Python standard library.
No network, no randomness, no time: two runs write identical bytes.

Layout: title + date header, six story cards in a 2x3 grid, sources footer.
Text is drawn with a hand-built 5x7 bitmap font; the PNG is written by
a small encoder built on zlib (stdlib).
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- font ----
# Hand-built 5x7 bitmap font. Each glyph is 7 rows of 5 pixels, '#' on.
# Only capitals, digits and the punctuation the poster needs.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "..#..", ".#...", "#..##", "...##", "....."),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "*": (".....", ".#.#.", "..#..", ".###.", "..#..", ".#.#.", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
}

# ------------------------------------------------------------- canvas ----
class Canvas:
    """An RGB pixel buffer with small filled-shape and text helpers."""

    def __init__(self, width, height, color):
        self.width = width
        self.height = height
        self.buf = bytearray(color * (width * height))

    def put(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.buf[i:i + 3] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.buf[i:i + len(row)] = row

    def fill_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - half, cy + dy, half * 2 + 1, 1, color)

    def ring(self, cx, cy, r_outer, r_inner, color):
        for dy in range(-r_outer, r_outer + 1):
            half_o = int((r_outer * r_outer - dy * dy) ** 0.5)
            half_i = 0
            if abs(dy) <= r_inner:
                half_i = int((r_inner * r_inner - dy * dy) ** 0.5)
            self.fill_rect(cx - half_o, cy + dy, half_o - half_i, 1, color)
            self.fill_rect(cx + half_i + 1, cy + dy, half_o - half_i, 1, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        """Bresenham line with a square brush of side `thick`."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = thick // 2
        while True:
            self.fill_rect(x0 - half, y0 - half, thick, thick, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_triangle(self, p0, p1, p2, color):
        """Scanline fill of a triangle given as (x, y) points."""
        pts = sorted((p0, p1, p2), key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        def interp(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(max(0, y0), min(self.height, y2 + 1)):
            if y < y1:
                xa = interp(x0, y0, x1, y1, y)
                xb = interp(x0, y0, x2, y2, y)
            else:
                xa = interp(x1, y1, x2, y2, y)
                xb = interp(x0, y0, x2, y2, y)
            lo, hi = sorted((int(round(xa)), int(round(xb))))
            self.fill_rect(lo, y, hi - lo + 1, 1, color)

    # -------------------------------------------------------- text ----
    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale

    def draw_text(self, x, y, text, scale, color):
        """Draw text at top-left (x, y). Raises on a missing glyph."""
        text = text.upper()  # the poster font is capitals only
        cx = x
        for ch in text:
            glyph = FONT.get(ch)
            if glyph is None:
                raise ValueError("no glyph for character %r" % ch)
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "#":
                        self.fill_rect(
                            cx + col * scale, y + row * scale,
                            scale, scale, color)
            cx += 6 * scale
        return cx

    def draw_text_centered(self, cx, y, text, scale, color):
        w = self.text_width(text, scale)
        return self.draw_text(cx - w // 2, y, text, scale, color)

    def wrap(self, text, scale, max_width):
        """Greedy word wrap; returns a list of lines fitting max_width."""
        words = text.split(" ")
        lines = []
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if self.text_width(trial, scale) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

# ------------------------------------------------------------- palette ----
BG = (13, 21, 34)          # deep navy page
CARD = (24, 34, 51)        # card face
CARD_EDGE = (38, 52, 74)   # card outline
TITLE = (245, 247, 250)    # near white
GOLD = (242, 183, 5)       # date + rules
BODY = (215, 222, 232)     # card body text
MUTED = (148, 163, 184)    # source line

# ------------------------------------------------------------- icons ----
def icon_train(cv, ox, oy, color, cut):
    cv.fill_rect(ox + 12, oy + 4, 20, 5, color)
    cv.fill_rect(ox + 8, oy + 9, 28, 20, color)
    cv.fill_rect(ox + 12, oy + 13, 7, 7, cut)
    cv.fill_rect(ox + 25, oy + 13, 7, 7, cut)
    cv.fill_circle(ox + 15, oy + 33, 4, color)
    cv.fill_circle(ox + 29, oy + 33, 4, color)
    cv.fill_rect(ox + 4, oy + 39, 36, 3, color)


def icon_flag(cv, ox, oy, color, cut):
    cv.fill_circle(ox + 9, oy + 4, 2, color)
    cv.fill_rect(ox + 8, oy + 4, 3, 36, color)
    cv.fill_rect(ox + 11, oy + 5, 26, 15, color)
    cv.fill_rect(ox + 11, oy + 11, 26, 3, cut)
    cv.fill_rect(ox + 4, oy + 40, 12, 3, color)


def icon_sun(cv, ox, oy, color, cut):
    cv.fill_circle(ox + 22, oy + 15, 9, color)
    cv.line(ox + 22, oy + 2, ox + 22, oy + 5, color, 2)
    cv.line(ox + 22, oy + 25, ox + 22, oy + 28, color, 2)
    cv.line(ox + 9, oy + 15, ox + 12, oy + 15, color, 2)
    cv.line(ox + 32, oy + 15, ox + 35, oy + 15, color, 2)
    for wy in (oy + 33, oy + 39):
        cv.line(ox + 6, wy, ox + 14, wy - 3, color, 2)
        cv.line(ox + 14, wy - 3, ox + 22, wy, color, 2)
        cv.line(ox + 22, wy, ox + 30, wy - 3, color, 2)
        cv.line(ox + 30, wy - 3, ox + 38, wy, color, 2)


def icon_shield(cv, ox, oy, color, cut):
    cv.fill_rect(ox + 11, oy + 5, 22, 20, color)
    cv.fill_triangle((ox + 11, oy + 25), (ox + 33, oy + 25),
                     (ox + 22, oy + 40), color)
    cv.line(ox + 16, oy + 17, ox + 21, oy + 22, cut, 3)
    cv.line(ox + 21, oy + 22, ox + 29, oy + 12, cut, 3)


def icon_mountain(cv, ox, oy, color, cut):
    cv.fill_triangle((ox + 4, oy + 36), (ox + 20, oy + 8),
                     (ox + 36, oy + 36), color)
    cv.fill_triangle((ox + 16, oy + 14), (ox + 20, oy + 8),
                     (ox + 24, oy + 14), cut)
    cv.fill_rect(ox + 4, oy + 39, 36, 2, color)
    cv.fill_rect(ox + 10, oy + 42, 24, 2, color)


def icon_lens(cv, ox, oy, color, cut):
    cv.ring(ox + 18, oy + 18, 12, 8, color)
    cv.line(ox + 27, oy + 27, ox + 37, oy + 37, color, 4)
    cv.fill_rect(ox + 17, oy + 11, 3, 8, color)
    cv.fill_rect(ox + 17, oy + 21, 3, 3, color)


ICONS = {
    "train": icon_train,
    "flag": icon_flag,
    "sun": icon_sun,
    "shield": icon_shield,
    "mountain": icon_mountain,
    "lens": icon_lens,
}

# ------------------------------------------------------------ stories ----
# Six stories of Friday 4 December 2026, each verified against at least
# one reputable outlet in the morning news cycle (Reuters, AP, AFP, WMO,
# European Commission, KCNA). Headlines are one or two lines at scale 3;
# bodies wrap to at most three lines at scale 2.
STORIES = [
    {
        "tag": "ASIA", "accent": (229, 72, 77), "icon": "train",
        "headline": "KIM RETURNS HOME AFTER CHINA VISIT",
        "body": ("First state visit ends after talks with Xi. "
                 "Toured Tianjin port and dairy plant; home at dawn."),
        "source": "REUTERS",
    },
    {
        "tag": "AMERICAS", "accent": (245, 158, 11), "icon": "flag",
        "headline": "GONZALEZ ENDS 2 YEARS IN EXILE",
        "body": ("Venezuela opposition leader lands in Caracas. "
                 "Met by Machado; crowds chant 'Freedom!'"),
        "source": "AP",
    },
    {
        "tag": "CLIMATE", "accent": (255, 122, 26), "icon": "sun",
        "headline": "STRONGEST EL NINO ON RECORD",
        "body": ("WMO: worst since 1950; to last into 2027. "
                 "November first month past 2C warming."),
        "source": "WMO",
    },
    {
        "tag": "MIDDLE EAST", "accent": (47, 191, 113), "icon": "shield",
        "headline": "500 TROOPS FOR GAZA IN 60 DAYS",
        "body": ("US-led force to deploy first to Rafah. "
                 "Morocco, Uganda likely first; no US troops."),
        "source": "REUTERS",
    },
    {
        "tag": "ASIA", "accent": (74, 144, 226), "icon": "mountain",
        "headline": "NEPAL FLOOD TOLL NOW 5,366",
        "body": ("3,915 missing from August deluge declared dead. "
                 "623 of them foreign nationals, 19 countries."),
        "source": "AFP",
    },
    {
        "tag": "EUROPE", "accent": (139, 92, 246), "icon": "lens",
        "headline": "EU CHARGES META OVER SCAM ADS",
        "body": ("Millions of fake ads, billions of views. "
                 "DSA breach; fine up to 6% of turnover."),
        "source": "REUTERS",
    },
]

SOURCES_LINE = ("SOURCES: REUTERS - AP - AFP - WMO - "
                "EUROPEAN COMMISSION - KCNA")

# -------------------------------------------------------------- cards ----
CARD_W = 470
CARD_H = 248
GAP_X = 20
GAP_Y = 18
GRID_X = 32
GRID_Y = 180


def draw_card(cv, x, y, story):
    accent = story["accent"]
    cv.fill_rect(x, y, CARD_W, CARD_H, CARD_EDGE)
    cv.fill_rect(x + 1, y + 1, CARD_W - 2, CARD_H - 2, CARD)
    cv.fill_rect(x + 1, y + 1, 6, CARD_H - 2, accent)

    inner_x = x + 24
    inner_w = CARD_W - 24 - 18

    # Top row: pictogram + tag chip.
    ICONS[story["icon"]](cv, inner_x, y + 16, accent, CARD)
    tag = story["tag"]
    chip_w = cv.text_width(tag, 2) + 16
    chip_h = 26
    chip_x = inner_x + 44 + 12
    chip_y = y + 16 + (44 - chip_h) // 2
    cv.fill_rect(chip_x, chip_y, chip_w, chip_h, accent)
    cv.draw_text(chip_x + 8, chip_y + 6, tag, 2, BG)

    # Headline, up to two lines at scale 3.
    head_lines = cv.wrap(story["headline"], 3, inner_w)
    hy = y + 16 + 44 + 12
    for line in head_lines[:2]:
        cv.draw_text(inner_x, hy, line, 3, TITLE)
        hy += 30

    # Body, up to three lines at scale 2.
    body_lines = cv.wrap(story["body"], 2, inner_w)
    by = hy + 12
    for line in body_lines[:3]:
        cv.draw_text(inner_x, by, line, 2, BODY)
        by += 22

    # Source, bottom right.
    src = "SOURCE: " + story["source"]
    sw = cv.text_width(src, 1)
    cv.draw_text(x + CARD_W - 18 - sw, y + CARD_H - 16 - 7, src, 1, MUTED)


def build():
    cv = Canvas(WIDTH, HEIGHT, BG)

    cv.draw_text_centered(WIDTH // 2, 40, "THE WORLD IN ONE DAY", 8, TITLE)
    cv.draw_text_centered(WIDTH // 2, 112, "FRIDAY, 4 DECEMBER 2026", 4, GOLD)
    cv.fill_rect(32, 158, 960, 3, GOLD)
    cv.fill_rect(32, 164, 960, 1, CARD_EDGE)

    for i, story in enumerate(STORIES):
        col = i % 2
        row = i // 2
        x = GRID_X + col * (CARD_W + GAP_X)
        y = GRID_Y + row * (CARD_H + GAP_Y)
        draw_card(cv, x, y, story)

    cv.draw_text_centered(WIDTH // 2, 984, SOURCES_LINE, 2, MUTED)
    return cv


# -------------------------------------------------------------- png ------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    """Write an 8-bit RGB PNG. Deterministic: fixed filter 0, level 9."""
    raw = bytearray()
    stride = cv.width * 3
    for y in range(cv.height):
        raw.append(0)
        start = y * stride
        raw += cv.buf[start:start + stride]
    ihdr = struct.pack(">IIBBBBB", cv.width, cv.height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    write_png(cv, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
