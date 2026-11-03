"""Procedural textures for the glass, written as PNG with the standard library only (no numpy/PIL).
Run with the system Python: python Tools/textures/make_textures.py   (outputs to Tools/textures/out/)

T_GlassDirt  RGBA, linear, tiles horizontally (per-panel U offsets in M_Glass hide repeats):
  R = grime density (soft fbm + rain streaks running down + dried water-spot rings)
  G = wipe-smear pattern (curved bands; shows where a pass only half cleaned)
  B = fine dust speckle
  A = edge breakup noise (makes the clean/dirty border ragged instead of a hard stamp)
T_BrushRound / T_BrushBlade  white stamps with soft edges, drawn additively into each panel's clean mask.
"""
import math
import os
import random
import struct
import zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)


def write_png(path, w, h, rows):
    """rows: list of bytes objects, each w*4 RGBA."""
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def value_noise(size, cells, rng):
    """periodic value noise, size x size, `cells` lattice cells per side, smoothstep interpolation."""
    lat = [[rng.random() for _ in range(cells)] for _ in range(cells)]
    out = [[0.0] * size for _ in range(size)]
    for y in range(size):
        fy = y * cells / size
        y0 = int(fy); ty = fy - y0; ty = ty * ty * (3 - 2 * ty)
        r0, r1 = lat[y0 % cells], lat[(y0 + 1) % cells]
        row = out[y]
        for x in range(size):
            fx = x * cells / size
            x0 = int(fx); tx = fx - x0; tx = tx * tx * (3 - 2 * tx)
            a = r0[x0 % cells] + (r0[(x0 + 1) % cells] - r0[x0 % cells]) * tx
            b = r1[x0 % cells] + (r1[(x0 + 1) % cells] - r1[x0 % cells]) * tx
            row[x] = a + (b - a) * ty
    return out


def fbm(size, base_cells, octaves, rng):
    acc = [[0.0] * size for _ in range(size)]
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = value_noise(size, base_cells * (2 ** o), rng)
        for y in range(size):
            ay, ny = acc[y], n[y]
            for x in range(size):
                ay[x] += ny[x] * amp
        tot += amp
        amp *= 0.5
    return [[v / tot for v in row] for row in acc]


def clamp01(v):
    return 0.0 if v < 0 else 1.0 if v > 1 else v


def glass_dirt(size=512, seed=11):
    rng = random.Random(seed)
    low = fbm(size, 4, 4, rng)
    hi = fbm(size, 32, 2, rng)
    warp = fbm(size, 3, 2, rng)
    brk = fbm(size, 16, 3, rng)
    streak = [[0.0] * size for _ in range(size)]
    for _ in range(260):                                   # rain streaks: thin, wavy, fading downwards
        x0 = rng.random() * size
        y0 = rng.random() * size * 0.9
        length = rng.uniform(0.15, 0.7) * size
        width = rng.uniform(0.8, 2.6)
        strength = rng.uniform(0.25, 0.8)
        wav, ph = rng.uniform(1.0, 4.0), rng.random() * 6.28
        for k in range(int(length)):
            y = int(y0 + k)
            if y >= size:
                break
            fade = (1 - k / length) ** 0.7
            cx = x0 + math.sin(k / size * 12 + ph) * wav
            for dx in range(-4, 5):
                xi = int(cx) + dx
                d = abs(xi + 0.5 - cx) / width
                if d < 2.5:
                    streak[y][xi % size] += strength * fade * math.exp(-d * d)
    spots = [[0.0] * size for _ in range(size)]
    for _ in range(180):                                   # dried water drops: rings, darker rim
        cx, cy, r = rng.random() * size, rng.random() * size, rng.uniform(2.0, 9.0)
        s = rng.uniform(0.3, 0.9)
        for y in range(int(cy - r - 2), int(cy + r + 3)):
            for x in range(int(cx - r - 2), int(cx + r + 3)):
                d = math.hypot(x - cx, y - cy) / r
                if d < 1.15:
                    spots[y % size][x % size] += s * (0.35 + 0.65 * math.exp(-((d - 0.9) / 0.12) ** 2))
    rows = []
    for y in range(size):
        row = bytearray()
        for x in range(size):
            r = 0.18 + 0.5 * low[y][x] + 0.18 * hi[y][x] + 0.45 * min(streak[y][x], 1.2) + 0.25 * min(spots[y][x], 1.0)
            ang = 0.6 + 1.2 * warp[y][x]
            g = 0.5 + 0.5 * math.sin((x * math.cos(ang) + y * math.sin(ang)) * 0.11 + warp[y][x] * 9)
            b = 1.0 if rng.random() < 0.012 else 0.25 * hi[y][x]
            a = brk[y][x]
            row += bytes((int(clamp01(r) * 255), int(clamp01(g) * 255), int(clamp01(b) * 255), int(clamp01(a) * 255)))
        rows.append(bytes(row))
    write_png(os.path.join(OUT, "T_GlassDirt.png"), size, size, rows)


def brush(name, w, h, edge_x, edge_y):
    """soft stamp: 1 inside, smooth falloff over edge_x / edge_y (fractions of half size) at the borders."""
    rows = []
    for y in range(h):
        row = bytearray()
        for x in range(w):
            u, v = abs((x + 0.5) / w * 2 - 1), abs((y + 0.5) / h * 2 - 1)
            if edge_x is None:                              # round
                d = math.hypot(u, v)
                f = clamp01((1.0 - d) / edge_y)
            else:
                f = clamp01((1.0 - u) / edge_x) * clamp01((1.0 - v) / edge_y)
            f = f * f * (3 - 2 * f)
            c = int(f * 255)
            row += bytes((c, c, c, 255))
        rows.append(bytes(row))
    write_png(os.path.join(OUT, name + ".png"), w, h, rows)


brush("T_BrushRound", 64, 64, None, 0.35)
brush("T_BrushBlade", 128, 32, 0.08, 0.45)
glass_dirt()
print("textures ->", OUT, sorted(os.listdir(OUT)))
