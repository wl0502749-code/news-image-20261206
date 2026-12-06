#!/usr/bin/env python3
"""news-image-20261206: sum up Sunday 6 December 2026's world news in one image.

Pure standard-library Python. Draws a 1024x1024 newspaper-style front page
with a hand-rolled 3x5 pixel font and a hand-rolled PNG encoder (zlib +
struct + binascii only), so it runs in the grader sandbox with no network
and no third-party packages. Deterministic: two runs write identical bytes.

Stories (all reported on 6 December 2026, from AP / Reuters / AFP wires):
  * Five oil tankers catch fire and explode east of the Strait of Hormuz
    while transferring crude; a US F-16 goes down nearby, pilot rescued
    off Oman.
  * Gunmen storm Barrick's Reko Diq copper and gold mine in Balochistan,
    Pakistan: at least 8 killed, three of them foreigners; troops
    evacuate more than 1,000 workers.
  * Russian missiles hit Kyiv and the Kaniv hydroelectric dam; at least
    12 killed. The Zaporizhzhia nuclear plant is reconnected to the grid.
  * A truck blaze engulfs the Jikeng Tunnel in Ningde, Fujian: 26 killed,
    most of them bus passengers.
  * Australia: temperatures past 40C bring severe bushfire warnings.
  * Also: US payrolls fall 6,000 in November, jobless rate 4%; Trump
    defends foreign policy at the Reagan Library; Gambia awaits vote
    results; the US military executes the Fort Hood gunman by firing
    squad, its first execution in 65 years.

Writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""

import os
import struct
import zlib
from binascii import crc32

# ---------------------------------------------------------------- font: 3x5
# Each glyph is 5 rows of 3 pixels ('1' on, '0' off). All image text is
# upper-cased before drawing, so only capitals, digits and punctuation
# are needed.
FONT = {
    "A": ("010", "101", "111", "101", "101"),
    "B": ("110", "101", "110", "101", "110"),
    "C": ("011", "100", "100", "100", "011"),
    "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "F": ("111", "100", "110", "100", "100"),
    "G": ("011", "100", "101", "101", "011"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "J": ("011", "001", "001", "101", "010"),
    "K": ("101", "101", "110", "101", "101"),
    "L": ("100", "100", "100", "100", "111"),
    "M": ("101", "111", "101", "101", "101"),
    "N": ("101", "111", "111", "101", "101"),
    "O": ("010", "101", "101", "101", "010"),
    "P": ("110", "101", "110", "100", "100"),
    "Q": ("010", "101", "101", "010", "001"),
    "R": ("110", "101", "110", "101", "101"),
    "S": ("011", "100", "010", "001", "110"),
    "T": ("111", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "111"),
    "V": ("101", "101", "101", "101", "010"),
    "W": ("101", "101", "101", "111", "111"),
    "X": ("101", "101", "010", "101", "101"),
    "Y": ("101", "101", "010", "010", "010"),
    "Z": ("111", "001", "010", "100", "111"),
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("110", "001", "010", "100", "111"),
    "3": ("110", "001", "010", "001", "110"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "110", "001", "110"),
    "6": ("011", "100", "110", "101", "010"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("010", "101", "010", "101", "010"),
    "9": ("010", "101", "011", "001", "110"),
    " ": ("000", "000", "000", "000", "000"),
    ".": ("000", "000", "000", "000", "010"),
    ",": ("000", "000", "000", "010", "110"),
    ":": ("000", "010", "000", "010", "000"),
    ";": ("000", "010", "000", "010", "100"),
    "!": ("010", "010", "010", "000", "010"),
    "?": ("110", "001", "010", "000", "010"),
    "-": ("000", "000", "111", "000", "000"),
    "/": ("001", "001", "010", "100", "100"),
    "(": ("001", "010", "010", "010", "001"),
    ")": ("100", "010", "010", "010", "100"),
    "'": ("010", "010", "000", "000", "000"),
    '"': ("101", "101", "000", "000", "000"),
    "&": ("011", "101", "010", "101", "011"),
    "%": ("101", "001", "010", "100", "101"),
    "+": ("000", "010", "111", "010", "000"),
    "=": ("000", "111", "000", "111", "000"),
    "*": ("000", "101", "010", "101", "000"),
    "_": ("000", "000", "000", "000", "111"),
    "<": ("001", "010", "100", "010", "001"),
    ">": ("100", "010", "001", "010", "100"),
    "[": ("011", "010", "010", "010", "011"),
    "]": ("110", "010", "010", "010", "110"),
    "#": ("101", "111", "101", "111", "101"),
    "$": ("010", "111", "010", "111", "010"),
    "·": ("000", "000", "010", "000", "000"),
    "°": ("010", "101", "010", "000", "000"),
}

# ------------------------------------------------------------- canvas
PAPER = (247, 243, 232)
INK = (20, 20, 20)
NAVY = (14, 30, 58)
NAVY_LT = (28, 52, 92)
GOLD = (232, 163, 23)
RED = (193, 39, 45)
WHITE = (255, 255, 255)
CARD = (255, 255, 255)
BORDER = (216, 210, 192)
MUTED = (90, 88, 80)
SKY = (207, 227, 238)
SEA = (20, 80, 110)
SEA_LT = (46, 122, 168)
HULL = (32, 38, 46)
FLAME = (242, 101, 34)
FLAME_Y = (255, 196, 37)
SMOKE = (120, 124, 128)
SLATE = (52, 68, 88)
GREY = (150, 152, 154)

W, H = 1024, 1024


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def _set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            for a in range(t):
                for b in range(t):
                    self._set(x + a, y + b, c)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def fill_circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def fill_triangle(self, p1, p2, p3, c):
        pts = sorted((p1, p2, p3), key=lambda p: p[1])
        (x1, y1), (x2, y2), (x3, y3) = pts
        if y1 == y3:
            return
        def interp(y, pa, pb):
            if pa[1] == pb[1]:
                return pa[0]
            return pa[0] + (pb[0] - pa[0]) * (y - pa[1]) / (pb[1] - pa[1])
        for y in range(y1, y3 + 1):
            if y < y2:
                xa, xb = interp(y, pts[0], pts[1]), interp(y, pts[0], pts[2])
            else:
                xa, xb = interp(y, pts[1], pts[2]), interp(y, pts[0], pts[2])
            if xa > xb:
                xa, xb = xb, xa
            self.fill_rect(int(xa), y, int(xb) - int(xa) + 1, 1, c)

    def text(self, x, y, s, scale, c):
        s = s.upper().replace("’", "'").replace("–", "-").replace("—", "-")
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(5):
                for col in range(3):
                    if glyph[row][col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, c)
            cx += 4 * scale
        return cx - x - scale  # drawn width

    def text_width(self, s, scale):
        return len(s) * 4 * scale - scale

    def text_center(self, y, s, scale, c, cx=512):
        w = self.text_width(s, scale)
        self.text(cx - w // 2, y, s, scale, c)


def wrap(s, max_chars):
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------- PNG writer
def write_png(path, cv):
    raw = b"".join(
        b"\x00" + bytes(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
        for y in range(cv.h))
    comp = zlib.compress(raw, 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    return len(data)


# ------------------------------------------------------------- scenes
def draw_flame(cv, x, y, s):
    """Flame rising from base point (x, y), size s."""
    cv.fill_triangle((x - s, y), (x + s, y), (x, y - 2 * s), FLAME)
    cv.fill_triangle((x - s // 2, y), (x + s // 2, y), (x, y - s), FLAME_Y)


def draw_tanker(cv, x, y, w, burning=False):
    cv.fill_rect(x, y, w, 22, HULL)
    cv.fill_rect(x, y + 18, w, 4, RED)
    cv.fill_rect(x + w - 52, y - 20, 34, 20, (232, 232, 232))
    cv.fill_rect(x + w - 52, y - 20, 34, 3, HULL)
    cv.fill_rect(x + 18, y - 14, 10, 14, RED)
    if burning:
        draw_flame(cv, x + w // 3, y - 2, 16)
        draw_flame(cv, x + w // 3 + 26, y - 2, 11)
        for (sx, sy, r) in ((x + w // 3 - 8, y - 44, 11),
                            (x + w // 3 + 6, y - 62, 9),
                            (x + w // 3 - 2, y - 78, 7)):
            cv.fill_circle(sx, sy, r, SMOKE)


def draw_lead_scene(cv, x, y, w, h):
    cv.fill_rect(x, y, w, 118, SKY)
    cv.fill_circle(x + 62, y + 48, 24, (242, 193, 78))
    cv.fill_rect(x, y + 118, w, h - 118, SEA)
    cv.fill_rect(x, y + 118, w, 10, SEA_LT)
    draw_tanker(cv, x + 24, y + 168, 140, burning=True)
    draw_tanker(cv, x + 200, y + 186, 150)
    draw_tanker(cv, x + 372, y + 164, 92, burning=True)
    for wy in (y + 236, y + 262, y + 288):
        for wx in range(x + 16, x + w - 40, 64):
            cv.fill_rect(wx, wy, 34, 3, (200, 225, 235))


def draw_icon(cv, kind, ox, oy):
    if kind == "mine":
        cv.fill_triangle((ox + 4, oy + 44), (ox + 24, oy + 8),
                         (ox + 44, oy + 44), SLATE)
        cv.fill_triangle((ox + 18, oy + 18), (ox + 24, oy + 8),
                         (ox + 30, oy + 18), WHITE)
        cv.line(ox + 10, oy + 40, ox + 38, oy + 16, FLAME, 3)
        cv.line(ox + 38, oy + 40, ox + 10, oy + 16, FLAME, 3)
    elif kind == "missile":
        cv.fill_rect(ox + 20, oy + 12, 8, 22, GREY)
        cv.fill_triangle((ox + 20, oy + 12), (ox + 28, oy + 12),
                         (ox + 24, oy + 2), GREY)
        cv.fill_triangle((ox + 16, oy + 34), (ox + 20, oy + 34),
                         (ox + 20, oy + 26), GREY)
        cv.fill_triangle((ox + 28, oy + 34), (ox + 32, oy + 34),
                         (ox + 28, oy + 26), GREY)
        cv.fill_triangle((ox + 20, oy + 34), (ox + 28, oy + 34),
                         (ox + 24, oy + 46), FLAME)
        cv.fill_triangle((ox + 22, oy + 34), (ox + 26, oy + 34),
                         (ox + 24, oy + 42), FLAME_Y)
    elif kind == "tunnel":
        cv.fill_circle(ox + 24, oy + 32, 18, SLATE)
        cv.fill_rect(ox + 4, oy + 32, 40, 16, PAPER)
        cv.fill_rect(ox + 4, oy + 40, 40, 8, GREY)
        cv.fill_rect(ox + 22, oy + 40, 4, 8, WHITE)
        cv.fill_triangle((ox + 18, oy + 32), (ox + 30, oy + 32),
                         (ox + 24, oy + 14), FLAME)
        cv.fill_triangle((ox + 21, oy + 32), (ox + 27, oy + 32),
                         (ox + 24, oy + 22), FLAME_Y)
    elif kind == "sun":
        cv.fill_circle(ox + 24, oy + 20, 12, GOLD)
        for k in range(8):
            import math
            a = k * math.pi / 4
            x1 = int(ox + 24 + 16 * math.cos(a))
            y1 = int(oy + 20 + 16 * math.sin(a))
            x2 = int(ox + 24 + 21 * math.cos(a))
            y2 = int(oy + 20 + 21 * math.sin(a))
            cv.line(x1, y1, x2, y2, GOLD, 2)
        cv.fill_triangle((ox + 19, oy + 44), (ox + 29, oy + 44),
                         (ox + 24, oy + 34), FLAME)


# ------------------------------------------------------------- page
LEAD_HEADLINE = "FIVE TANKERS ABLAZE IN THE STRAIT OF HORMUZ"
LEAD_SUMMARY = (
    "Five oil tankers catch fire and explode east of the Strait of Hormuz "
    "while transferring crude oil between vessels, Iran's navy says. A US "
    "F-16 goes down nearby and its pilot is rescued off the coast of Oman."
)

CARDS = [
    ("BALOCHISTAN, PAKISTAN", "GUNMEN STORM REKO DIQ MINE",
     "Gunmen storm Barrick's Reko Diq copper and gold mine. At least 8 "
     "killed, three of them foreigners. Troops evacuate 1,000 workers.",
     "mine", RED),
    ("UKRAINE", "MISSILES HIT KYIV AND KANIV DAM",
     "Russian strikes kill at least 12 people overnight and on Saturday. "
     "The Zaporizhzhia nuclear plant is back on the grid after repairs.",
     "missile", NAVY_LT),
    ("FUJIAN, CHINA", "26 KILLED IN TUNNEL FIRE",
     "A truck blaze engulfs the Jikeng Tunnel in Ningde. Most of the 26 "
     "dead are bus passengers on the Shenhai Expressway.",
     "tunnel", (122, 74, 30)),
    ("AUSTRALIA", "40C HEAT, BUSHFIRE ALERT",
     "A severe heatwave pushes temperatures past 40C across the states. "
     "Authorities warn of a serious bushfire risk.",
     "sun", (176, 96, 8)),
]

TICKER = [
    "ALSO TODAY: US PAYROLLS FALL 6,000 IN NOVEMBER, JOBLESS RATE EASES TO 4%",
    "TRUMP DEFENDS FOREIGN POLICY IN REAGAN LIBRARY SPEECH · GAMBIA AWAITS VOTE RESULTS",
    "US MILITARY EXECUTES FORT HOOD GUNMAN BY FIRING SQUAD, FIRST IN 65 YEARS",
]


def draw_card(cv, x, y, w, h, kicker, headline, summary, icon, accent):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, BORDER, 2)
    cv.fill_rect(x, y, w, 28, accent)
    cv.text(x + 14, y + 7, kicker, 3, WHITE)
    draw_icon(cv, icon, x + w - 62, y + 40)
    hy = y + 42
    for line in wrap(headline, 23):
        cv.text(x + 14, hy, line, 4, INK)
        hy += 24
    sy = hy + 8
    for line in wrap(summary, 36):
        cv.text(x + 14, sy, line, 3, (58, 56, 50))
        sy += 18


def build():
    cv = Canvas(W, H, PAPER)

    # Masthead
    cv.fill_rect(0, 0, W, 118, NAVY)
    cv.fill_rect(0, 112, W, 3, GOLD)
    cv.text_center(26, "THE WORLD IN ONE IMAGE", 7, WHITE)
    cv.text_center(76, "SUNDAY 6 DECEMBER 2026", 5, GOLD)

    # Lead story: scene left, text right
    lx, ly, lw, lh = 28, 132, 968, 316
    cv.fill_rect(lx, ly, lw, lh, CARD)
    cv.rect(lx, ly, lw, lh, BORDER, 2)
    draw_lead_scene(cv, lx + 2, ly + 2, 480, lh - 4)
    tx = lx + 502
    cv.text(tx, ly + 20, "LEAD STORY · STRAIT OF HORMUZ", 3, RED)
    hy = ly + 52
    for line in wrap(LEAD_HEADLINE, 22):
        cv.text(tx, hy, line, 5, INK)
        hy += 30
    cv.fill_rect(tx, hy + 4, 120, 3, RED)
    sy = hy + 20
    for line in wrap(LEAD_SUMMARY, 37):
        cv.text(tx, sy, line, 3, (58, 56, 50))
        sy += 18
    cv.text(tx, ly + lh - 34, "OIL ROUTE · 5 TANKERS · 1 F-16 DOWN", 3, MUTED)

    # 2x2 grid
    gx, gy = 28, 462
    cw, chh, gap = 477, 206, 14
    for i, (kicker, headline, summary, icon, accent) in enumerate(CARDS):
        cx = gx + (i % 2) * (cw + gap)
        cy = gy + (i // 2) * (chh + gap)
        draw_card(cv, cx, cy, cw, chh, kicker, headline, summary, icon, accent)

    # Ticker
    ty = 902
    cv.fill_rect(0, ty, W, 98, NAVY)
    cv.fill_rect(0, ty, W, 3, GOLD)
    for i, line in enumerate(TICKER):
        cv.text(28, ty + 14 + i * 28, line, 3, WHITE)

    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, build())
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
