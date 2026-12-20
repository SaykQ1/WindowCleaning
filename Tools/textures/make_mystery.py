"""Mystery windows atlas (roadmap 3.3, docs/story.md): Victor's finger drawings in the dust on the INSIDE of the glass.
Run: python Tools/textures/make_mystery.py   (needs: pip install cairocffi numpy)  ->  Tools/textures/out/T_MysteryAtlas.png

2048 x 1024 RGBA, sRGB, 4 x 2 cells of 512 px; cell i = column i % 4, row i // 4 (M_Glass picks it with MysteryIdx).
RGB = chalk colour (cream; the ribbon is blue), A = how much of the drawing is there (dusty, broken strokes).
Cells (DT_Zones floors in brackets, DT_Mystery says which pane):
  0 child's drawing of the tower, "OPENING SOON!"   (lobby, ten years old)
  1 a fish crossed out, "NO FISH"                     (canteen floor)
  2 tally marks: days, many of them                    (middle of the tower)
  3 a hand print
  4 a girl with a big blue ribbon bow
  5 "I'M SORRY"
  6 "SOON" and a small heart                           (near the roof, fresh)
  7 empty (spare)
Panes are 300 x 250 cm and the cell is square, so every drawing is squeezed 1 / 1.2 horizontally to look right on glass.
Letters are a small single-stroke "finger" alphabet (no font files), drawn with a little jitter.
"""
import math
import os
import random

import cairocffi as cairo
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CELL, COLS, ROWS = 512, 4, 2
CHALK = (0.95, 0.92, 0.82)
BLUE = (0.25, 0.55, 1.0)
rng = random.Random(7)

# single-stroke letters on a 0..1 box (x right, y down); each letter = list of polylines
L = {
    "O": [[(0.5 + 0.48 * math.cos(a), 0.5 + 0.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 22)]],
    "P": [[(0.1, 1), (0.1, 0), (0.65, 0), (0.85, 0.15), (0.85, 0.35), (0.65, 0.5), (0.1, 0.5)]],
    "E": [[(0.85, 0), (0.1, 0), (0.1, 1), (0.85, 1)], [(0.1, 0.5), (0.7, 0.5)]],
    "N": [[(0.1, 1), (0.1, 0), (0.9, 1), (0.9, 0)]],
    "I": [[(0.5, 0), (0.5, 1)]],
    "G": [[(0.88, 0.2), (0.7, 0.03), (0.45, 0), (0.2, 0.1), (0.07, 0.4), (0.1, 0.75), (0.35, 1), (0.7, 0.97), (0.9, 0.8),
           (0.9, 0.55), (0.55, 0.55)]],
    "S": [[(0.85, 0.12), (0.6, 0), (0.3, 0.02), (0.12, 0.2), (0.25, 0.42), (0.75, 0.58), (0.9, 0.8), (0.7, 0.98), (0.35, 1),
           (0.1, 0.88)]],
    "F": [[(0.85, 0), (0.15, 0), (0.15, 1)], [(0.15, 0.48), (0.7, 0.48)]],
    "H": [[(0.12, 0), (0.12, 1)], [(0.88, 0), (0.88, 1)], [(0.12, 0.5), (0.88, 0.5)]],
    "M": [[(0.08, 1), (0.12, 0), (0.5, 0.6), (0.88, 0), (0.92, 1)]],
    "R": [[(0.12, 1), (0.12, 0), (0.65, 0), (0.85, 0.15), (0.85, 0.33), (0.65, 0.48), (0.12, 0.48)], [(0.5, 0.48), (0.9, 1)]],
    "Y": [[(0.08, 0), (0.5, 0.5), (0.92, 0)], [(0.5, 0.5), (0.5, 1)]],
    "'": [[(0.5, 0), (0.45, 0.3)]],
    "!": [[(0.5, 0), (0.5, 0.68)], [(0.5, 0.92), (0.5, 0.96)]],
    " ": [],
}
WIDTH = {"I": 0.35, "'": 0.3, "!": 0.35, " ": 0.5, "M": 1.05}


def jit(p, a=0.015):
    return (p[0] + rng.uniform(-a, a), p[1] + rng.uniform(-a, a))


def stroke_poly(cr, pts, w):
    cr.set_line_width(w)
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.stroke()


def word(cr, text, x, y, h, w=14, color=CHALK, slant=0.0):
    """Finger-write text with its top-left at (x, y), letter height h px. Returns the end x."""
    cr.set_source_rgb(*color)
    for ch in text:
        lw = WIDTH.get(ch, 0.8) * h * 0.75
        for line in L[ch]:
            pts = [jit(p) for p in line]
            stroke_poly(cr, [(x + px * lw + (1 - py) * slant * h, y + py * h) for px, py in pts], w)
        x += lw + h * 0.22
    return x


def text_width(text, h):
    return sum(WIDTH.get(ch, 0.8) * h * 0.75 + h * 0.22 for ch in text) - h * 0.22


def centred(cr, text, cy, h, w=14, color=CHALK):
    word(cr, text, CELL / 2 - text_width(text, h) / 2, cy - h / 2, h, w, color)


def cell_tower(cr):
    cr.set_source_rgb(*CHALK)
    cr.set_line_width(10)
    stroke_poly(cr, [jit((190, 470), 4), jit((190, 150), 4), jit((322, 150), 4), jit((322, 470), 4)], 10)   # the tower
    for r in range(5):
        for c in range(3):
            x0, y0 = 205 + c * 38, 180 + r * 52
            stroke_poly(cr, [(x0, y0), (x0 + 22, y0), (x0 + 22, y0 + 28), (x0, y0 + 28), (x0, y0)], 6)
    stroke_poly(cr, [(256, 150), (256, 105)], 8)                         # antenna
    cr.arc(410, 120, 34, 0, 2 * math.pi); cr.stroke()                     # sun
    for k in range(8):
        a = k * math.pi / 4
        stroke_poly(cr, [(410 + 46 * math.cos(a), 120 + 46 * math.sin(a)), (410 + 66 * math.cos(a), 120 + 66 * math.sin(a))], 6)
    for fx in (110, 400):                                                 # two stick people, a big one and a small one
        s = 1.0 if fx == 110 else 0.7
        top = 470 - 150 * s
        cr.arc(fx, top + 18 * s, 16 * s, 0, 2 * math.pi); cr.stroke()
        stroke_poly(cr, [(fx, top + 34 * s), (fx, top + 100 * s)], 8)
        stroke_poly(cr, [(fx - 30 * s, top + 60 * s), (fx + 30 * s, top + 60 * s)], 8)
        stroke_poly(cr, [(fx - 24 * s, 470), (fx, top + 100 * s), (fx + 24 * s, 470)], 8)
    centred(cr, "OPENING SOON!", 60, 54, 11)


def cell_fish(cr):
    cr.set_source_rgb(*CHALK)
    cr.set_line_width(12)
    cr.save(); cr.translate(256, 210); cr.scale(1.6, 1.0)
    cr.arc(0, 0, 70, 0, 2 * math.pi); cr.restore(); cr.stroke()            # body
    stroke_poly(cr, [(370, 210), (450, 150), (450, 270), (370, 210)], 12)   # tail
    cr.arc(180, 195, 9, 0, 2 * math.pi); cr.fill()                          # eye
    stroke_poly(cr, [(110, 100), (430, 330)], 16)                           # crossed out, twice
    stroke_poly(cr, [(110, 330), (430, 100)], 16)
    centred(cr, "NO FISH", 420, 80, 15)


def cell_tally(cr):
    cr.set_source_rgb(*CHALK)
    y = 40
    while y < 470:
        x = 30
        while x < 460:
            if rng.random() < 0.06 and y > 300:
                break                                                       # the last row stops part way
            for k in range(4):
                stroke_poly(cr, [jit((x + k * 14, y), 2), jit((x + k * 14 + rng.uniform(-3, 3), y + 62), 2)], 6)
            stroke_poly(cr, [(x - 6, y + 50), (x + 52, y + 10)], 6)
            x += 80
        y += 86


def cell_hand(cr):
    cr.set_source_rgb(*CHALK)
    cr.save(); cr.translate(256, 330); cr.scale(1.0, 1.15)
    cr.arc(0, 0, 92, 0, 2 * math.pi); cr.restore(); cr.fill()               # palm
    for ang, ln, wd in ((-62, 150, 30), (-82, 185, 32), (-96, 195, 32), (-110, 180, 30), (-150, 120, 34)):
        a = math.radians(ang)
        x0, y0 = 256 + 70 * math.cos(a), 330 + 85 * math.sin(a)
        cr.set_line_width(wd)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(x0, y0); cr.line_to(x0 + ln * math.cos(a), y0 + ln * math.sin(a)); cr.stroke()


def cell_girl(cr):
    cr.set_source_rgb(*CHALK)
    cr.set_line_width(10)
    cr.arc(256, 210, 70, 0, 2 * math.pi); cr.stroke()                      # head
    for ex in (230, 282):
        cr.arc(ex, 200, 7, 0, 2 * math.pi); cr.fill()
    cr.arc(256, 225, 30, 0.2 * math.pi, 0.8 * math.pi); cr.stroke()       # smile
    for sx in (-1, 1):                                                     # hair
        stroke_poly(cr, [(256 + sx * 68, 190), (256 + sx * 95, 300), (256 + sx * 80, 330)], 10)
    stroke_poly(cr, [(200, 330), (160, 480), (352, 480), (312, 330), (200, 330)], 10)   # dress
    cr.set_source_rgb(*BLUE)                                               # THE blue ribbon bow
    cr.set_line_width(12)
    for sx in (-1, 1):
        stroke_poly(cr, [(256, 130), (256 + sx * 80, 85), (256 + sx * 80, 165), (256, 130)], 12)
        stroke_poly(cr, [(256, 132), (256 + sx * 40, 200)], 10)
    cr.arc(256, 130, 14, 0, 2 * math.pi); cr.fill()


def cell_sorry(cr):
    centred(cr, "I'M", 170, 110, 17)
    centred(cr, "SORRY", 330, 110, 17)


def cell_soon(cr):
    centred(cr, "SOON", 200, 140, 20)
    cr.set_source_rgb(*CHALK)
    cr.set_line_width(12)
    cr.move_to(256, 440)
    cr.curve_to(170, 380, 200, 320, 256, 360)
    cr.curve_to(312, 320, 342, 380, 256, 440)
    cr.stroke()


CELLS = [cell_tower, cell_fish, cell_tally, cell_hand, cell_girl, cell_sorry, cell_soon, None]


def main():
    os.makedirs(OUT, exist_ok=True)
    W, H = CELL * COLS, CELL * ROWS
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for i, fn in enumerate(CELLS):
        if fn is None:
            continue
        cr.save()
        cr.translate((i % COLS) * CELL, (i // COLS) * CELL)
        cr.rectangle(0, 0, CELL, CELL); cr.clip()
        cr.translate(CELL / 2, 0); cr.scale(1 / 1.2, 1); cr.translate(-CELL / 2, 0)   # glass is 1.2 : 1
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        fn(cr)
        cr.restore()
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32)   # BGRA, premultiplied
    alpha = a[..., 3] / 255.0
    rgb = np.where(alpha[..., None] > 0, a[..., [2, 1, 0]] / np.maximum(alpha[..., None], 1e-6), 0)
    # finger-in-dust: broken, uneven strokes (low-frequency blotches + fine grain)
    nrng = np.random.default_rng(3)
    small = nrng.random((H // 24 + 2, W // 24 + 2))
    yy, xx = np.mgrid[0:H, 0:W] / 24.0                                   # bilinear upsample: soft blotches, no squares
    y0, x0 = yy.astype(int), xx.astype(int)
    fy, fx = yy - y0, xx - x0
    lo = (small[y0, x0] * (1 - fx) * (1 - fy) + small[y0, x0 + 1] * fx * (1 - fy)
          + small[y0 + 1, x0] * (1 - fx) * fy + small[y0 + 1, x0 + 1] * fx * fy)
    grain = nrng.random((H, W))
    alpha = np.clip(alpha * (0.55 + 0.45 * lo) * (0.75 + 0.25 * grain), 0, 1)
    out = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    import zlib, struct
    raw = b"".join(b"\x00" + out[y].tobytes() for y in range(H))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    path = os.path.join(OUT, "T_MysteryAtlas.png")
    open(path, "wb").write(png)
    print("wrote", path, W, H)


if __name__ == "__main__":
    main()
