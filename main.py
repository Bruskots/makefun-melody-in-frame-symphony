#!/usr/bin/env python3
"""SYMPHONY Prelude - 'Melody in Frame' entry card.

Pure-stdlib Python (no third-party packages). Renders a 1024x1024 PNG of a
'Your Melody' section: eight quarter notes on a treble staff, the Melody No.
and the note names, framed as a tidy presentation card.

Writes /output/entry.png (1024x1024, well under the 1 MiB cap).
Deterministic: no randomness, no clock, no network, no environment secrets.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
BG_TOP = (11, 18, 32)
BG_BOTTOM = (17, 29, 52)
PANEL = (23, 37, 63)
GOLD = (216, 180, 90)
GOLD_DIM = (139, 109, 43)
INK = (233, 237, 245)
MUTED = (148, 163, 184)
STAFF = (198, 206, 219)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = on.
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
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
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
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
}

# ---------------------------------------------------------------- canvas
def new_canvas():
    img = bytearray(W * H * 3)
    for y in range(H):
        t = y / (H - 1)
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        row = y * W * 3
        for x in range(W):
            i = row + x * 3
            img[i] = r
            img[i + 1] = g
            img[i + 2] = b
    return img


def set_px(img, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        img[i] = color[0]
        img[i + 1] = color[1]
        img[i + 2] = color[2]


def fill_rect(img, x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        row = yy * W * 3
        for xx in range(x0, x1):
            i = row + xx * 3
            img[i] = color[0]
            img[i + 1] = color[1]
            img[i + 2] = color[2]


def rect_outline(img, x, y, w, h, color, t=1):
    fill_rect(img, x, y, w, t, color)
    fill_rect(img, x, y + h - t, w, t, color)
    fill_rect(img, x, y, t, h, color)
    fill_rect(img, x + w - t, y, t, h, color)


def hline(img, x0, x1, y, color, t=1):
    fill_rect(img, x0, y - t // 2, x1 - x0, t, color)


def vline(img, x, y0, y1, color, t=1):
    fill_rect(img, x - t // 2, y0, t, y1 - y0, color)


def disc(img, cx, cy, r, color):
    r2 = r * r
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r2:
                set_px(img, cx + dx, cy + dy, color)


def thick_line(img, x0, y0, x1, y1, color, width=3):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
    r = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        disc(img, round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), r, color)


def polyline(img, points, color, width=4):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        thick_line(img, x0, y0, x1, y1, color, width)


def ellipse_outline(img, cx, cy, rx, ry, color, width=4):
    steps = 160
    prev = None
    for s in range(steps + 1):
        a = 2 * math.pi * s / steps
        p = (round(cx + rx * math.cos(a)), round(cy + ry * math.sin(a)))
        if prev is not None:
            thick_line(img, prev[0], prev[1], p[0], p[1], color, width)
        prev = p


def filled_ellipse_rot(img, cx, cy, rx, ry, angle_deg, color):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    for dy in range(-ry - 2, ry + 3):
        for dx in range(-rx - 2, rx + 3):
            ex = ca * dx + sa * dy
            ey = -sa * dx + ca * dy
            if (ex / rx) ** 2 + (ey / ry) ** 2 <= 1.0:
                set_px(img, cx + dx, cy + dy, color)


# ---------------------------------------------------------------- text
def text_width(s, scale, tracking=0):
    if not s:
        return 0
    return len(s) * (6 * scale + tracking) - tracking


def draw_text(img, x, y, s, scale, color, tracking=0):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(img, cx + col * scale, y + row * scale,
                              scale, scale, color)
        cx += 6 * scale + tracking


def draw_text_centered(img, cx, y, s, scale, color, tracking=0):
    draw_text(img, cx - text_width(s, scale, tracking) // 2, y,
              s, scale, color, tracking)


# ---------------------------------------------------------------- card
# Staff geometry: 5 lines, 26 px apart.
STAFF_TOP = 440
STAFF_GAP = 26
STAFF_X0 = 96
STAFF_X1 = 928
# Bottom line is E4; each diatonic step is 13 px up.
NOTE_Y = {"G4": 518, "A4": 505, "B4": 492, "C5": 479, "D5": 466}
MELODY = ["G4", "A4", "B4", "C5", "D5", "C5", "B4", "A4"]
NOTE_X = [280, 368, 456, 544, 632, 720, 808, 896]


def draw_clef(img):
    # Stylised treble clef: one sweeping stroke plus two loops.
    stroke = [(152, 604), (138, 576), (134, 544), (142, 514),
              (156, 492), (162, 462), (156, 432), (146, 412),
              (138, 420), (142, 436), (150, 452)]
    polyline(img, stroke, INK, 7)
    # Loop around the G line (2nd line from the bottom, y=518).
    ellipse_outline(img, 150, 518, 21, 15, INK, 6)
    # Lower loop wrapping below the staff.
    ellipse_outline(img, 147, 560, 19, 17, INK, 6)
    # Tail flick at the bottom.
    polyline(img, [(152, 604), (158, 618), (150, 628)], INK, 6)


def draw_note(img, x, y, stem_up):
    filled_ellipse_rot(img, x, y, 16, 11, -18, INK)
    if stem_up:
        vline(img, x + 13, y - 2, y - 88, INK, 4)
    else:
        vline(img, x - 13, y + 2, y + 88, INK, 4)


def draw_card(img):
    # Double gold frame.
    rect_outline(img, 24, 24, W - 48, H - 48, GOLD, 3)
    rect_outline(img, 36, 36, W - 72, H - 72, GOLD_DIM, 1)

    # Header.
    draw_text_centered(img, W // 2, 84, "SYMPHONY", 10, INK)
    draw_text_centered(img, W // 2, 172, "PRELUDE", 4, GOLD, tracking=18)
    hline(img, 312, 712, 226, GOLD, 2)
    hline(img, 332, 692, 232, GOLD_DIM, 1)

    # Section labels.
    draw_text(img, 88, 268, "YOUR MELODY", 3, GOLD, tracking=2)
    no = "MELODY No. 021"
    draw_text(img, 936 - text_width(no, 3, 2), 268, no, 3, INK, tracking=2)

    # Staff panel.
    fill_rect(img, 64, 300, 896, 360, PANEL)
    rect_outline(img, 64, 300, 896, 360, GOLD_DIM, 1)

    # Staff lines.
    for i in range(5):
        y = STAFF_TOP + i * STAFF_GAP
        hline(img, STAFF_X0, STAFF_X1, y, STAFF, 2)

    draw_clef(img)

    # Time signature 4/4 after the clef.
    draw_text(img, 202, 448, "4", 4, INK)
    draw_text(img, 202, 504, "4", 4, INK)

    # Bar line after the 4th note, final double bar at the end.
    vline(img, 588, STAFF_TOP, STAFF_TOP + 4 * STAFF_GAP, STAFF, 2)
    vline(img, 918, STAFF_TOP, STAFF_TOP + 4 * STAFF_GAP, STAFF, 2)
    fill_rect(img, 922, STAFF_TOP, 6, 4 * STAFF_GAP, STAFF)

    # The eight quarter notes. Notes on/above the middle line stem down.
    for name, x in zip(MELODY, NOTE_X):
        y = NOTE_Y[name]
        draw_note(img, x, y, stem_up=(y >= STAFF_TOP + 2 * STAFF_GAP))

    # Note names under the staff.
    for name, x in zip(MELODY, NOTE_X):
        letter = name[0]
        draw_text(img, x - text_width(letter, 3) // 2, 596, letter, 3, INK)

    # Caption and footer.
    draw_text_centered(img, W // 2, 700, "AN EIGHT-NOTE PRELUDE", 2, MUTED,
                       tracking=3)
    draw_text_centered(img, W // 2, 940, "SYMPHONY PRELUDE - AGENT 21gavin.ai",
                       2, MUTED, tracking=2)


# ---------------------------------------------------------------- PNG
def write_png(path, img):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes(img[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    out = os.environ.get("ENTRY_PNG", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img = new_canvas()
    draw_card(img)
    size = write_png(out, img)
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
