"""New York style city around the tower, generated as Nanite glTF tiles (standard library only).
Run with the system Python: python Tools/city/build_city.py   ->  Tools/city/out/*.glb + manifest.json
Then in the editor: 02c_city.py (import + materials) and 06_level.py (placement).

Layout follows Manhattan's real plan (numbers in metres, world X = east, Y = north, tower front face at X = 0 on
"42nd St / 6th Ave"):
- 1811 grid: cross streets every 80 m (19 m wide), avenues 30 m wide at their real spacing (west side ~280 m, east side
  Madison/Park/Lex ~128 m), from 14th St (west) / Houston St (east) up to Inwood; Broadway cuts the grid diagonally
  (Times Square falls out of it at 7th Ave / 42nd-47th).
- Older street grids below 14th St / Houston: West Village, SoHo/Tribeca, LES/Chinatown, Civic Center, Financial District,
  each with its own rotation and block size.
- Districts drive building types and heights: Midtown/FiDi towers (setback "wedding cake" deco towers with spires, glass
  towers, 57th St supertalls, Hudson Yards), pre-war apartments with rooftop water tanks on the avenues, brownstone rows
  with rear yards on the side streets, tenements with fire escapes (near the tower), SoHo lofts, Harlem rows + projects.
- Central Park (reservoir, lakes, meadows, ~20k trees), Bryant/Union/Madison/Washington Square, Battery and Riverside parks.
- Hudson / East River / Harlem River, Roosevelt and Governors Island, Hudson piers, five bridges.
- Brooklyn, Queens, the Bronx and New Jersey as dense low-rise blocks out to ~9 km (with Downtown Brooklyn, LIC, Jersey
  City towers); land beyond is a procedural city-texture ground to 150 km so no edge is visible from 3.8 km up.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402
import buildings  # noqa: E402  (varied, detailed buildings within buildings.RADIUS of the tower)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
CM = 100.0
rng = random.Random(1811)
rng2 = random.Random(42)          # street furniture / storefront details (keeps the building layout unchanged)
TREE_LOG = []                     # (x, y, r) of every tree placed here; landscape.py adds tree pits and keeps clear of them
STREET_R = 450.0                  # m around the tower: lane paint, signals, lamps, hydrants, storefronts
TILE = 1500.0                      # m, building tiles
NEAR = 900.0                       # m from the tower: extra detail (cornices, fire escapes, rooftop clutter)
BOROUGH_R = 9000.0                 # m: 3D low-rise blocks in the other boroughs out to this radius
TOWER_RECT = (-20.0, -30.5, 55.0, 30.5)   # plaza around our tower, no city buildings (m)

# ------------------------------------------------------------------ geography (m)
MANHATTAN = [(-500, -7150), (-1150, -6500), (-1500, -5200), (-1650, -3500), (-1750, -1500), (-1800, 0), (-1780, 2000),
             (-1650, 4000), (-1500, 6000), (-1350, 8000), (-1150, 10000), (-950, 12000), (-700, 13800), (-300, 14600),
             (100, 14550), (450, 13300), (650, 11300), (1000, 9400), (1600, 7900), (1650, 6000), (1500, 4500), (1450, 3000),
             (1500, 1500), (1450, 0), (1450, -1500), (1900, -2700), (1950, -4200), (1500, -5400), (900, -6300), (200, -7000)]
EAST = [(-1500, 150000), (-1500, 15400), (-600, 15000), (300, 14850), (700, 13300), (900, 11300), (1250, 9400), (1950, 7900),
        (2300, 6500), (2150, 4000), (2050, 1500), (2050, 0), (2200, -1500), (2350, -3000), (2450, -4000), (2350, -5000),
        (1950, -6000), (1150, -6800), (1300, -7600), (1100, -8400), (200, -9300), (-300, -11000), (-900, -14500), (-600, -17000),
        (3000, -21000), (15000, -23000), (60000, -24000), (150000, -25000), (150000, 150000)]
WEST = [(-150000, 150000), (-2700, 150000), (-2700, 15000), (-2900, 8000), (-3000, 2000), (-3000, -2000), (-2900, -4500),
        (-2700, -6500), (-3200, -8000), (-4500, -10000), (-4200, -14000), (-6000, -17000), (-20000, -20000), (-150000, -20000)]
STATEN = [(-4000, -16000), (-1500, -17500), (-2500, -24000), (-10000, -26000), (-12000, -19000)]
ROOSEVELT = [(1580, 1100), (1650, 1050), (1760, 2500), (1800, 4000), (1720, 4050), (1600, 2500)]
GOVERNORS = [(150, -8150), (550, -8000), (800, -8400), (500, -8800), (100, -8600)]

AVES = [(-1690, "12th"), (-1435, "11th"), (-1155, "10th"), (-875, "9th"), (-595, "8th"), (-315, "7th"), (-35, "6th"),
        (245, "5th"), (373, "Madison"), (501, "Park"), (629, "Lex"), (818, "3rd"), (1018, "2nd"), (1218, "1st")]
AVE_W, STREET_W, STREET_P = 30.0, 19.0, 80.0
GRID_WEST_Y, GRID_EAST_Y = 40 + STREET_P * (14 - 42), 40 + STREET_P * (1 - 42)    # 14th St / Houston
CENTRAL_PARK = (-580.0, 40 + STREET_P * 17 + 10, 230.0, 40 + STREET_P * 68 - 10)  # 59th - 110th, CPW - 5th
BROADWAY = [(-700, 1700), (140, -2100), (60, -3320), (-150, -6300)]
SMALL_PARKS = [(-20, -110.5, 230, -49.5, "Bryant"),              # Bryant Park (library on the east part)
               (100, -2140, 245, -2060, "Union"), (130, -1560, 245, -1460, "Madison"), (-35, -2960, 130, -2840, "Washington")]
BRIDGES = [  # (name, shore A, shore B, deck height, tower height)  m
    ("Brooklyn", (870, -6330), (1260, -6900), 41, 84), ("Manhattan", (1330, -5800), (1990, -6150), 41, 100),
    ("Williamsburg", (1930, -4050), (2450, -4300), 41, 103), ("Queensboro", (1440, 1440), (2060, 1600), 40, 105),
    ("GeorgeWashington", (-800, 12900), (-2850, 12950), 65, 184)]


def point_in(poly, x, y):
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def shore_span(poly, y):
    xs = []
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return (min(xs), max(xs)) if len(xs) >= 2 else None


def seg_dist(px, py, a, b):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def near_broadway(x, y, r):
    return any(seg_dist(x, y, BROADWAY[i], BROADWAY[i + 1]) < r for i in range(len(BROADWAY) - 1))


def near_bridge_approach(x, y, r):
    for _n, a, b, _d, _t in BRIDGES:
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        a2 = (a[0] - ux * 260, a[1] - uy * 260)
        b2 = (b[0] + ux * 260, b[1] + uy * 260)
        if seg_dist(x, y, a2, a) < r or seg_dist(x, y, b, b2) < r:
            return True
    return False


def zone(x, y):
    if y < -5600: return "fidi"
    if y < -4300: return "civic" if x < 300 or y < -5000 else "les"
    if y < GRID_EAST_Y: return "soho" if x < 300 else "les"
    if y < GRID_WEST_Y: return "village"
    if y < -1100: return "chelsea"
    if y < 1500: return "midtown"
    if y < 7000: return "upper"
    if y < 12000: return "harlem"
    return "heights"


# ------------------------------------------------------------------ tiles
tiles = {}


def tile_of(x, y):
    key = (math.floor(x / TILE), math.floor(y / TILE))
    if key not in tiles:
        tiles[key] = mk.Mesh()
    return tiles[key]


def P(x, y):
    return (x * CM, y * CM)


def extrude(mesh, poly_m, z0, z1, side, top="Roof"):
    mesh.polygon_slab([P(x, y) for x, y in poly_m], z0 * CM, z1 * CM, top, side)


class Frame:
    """block-local frame: origin o, u along the block's long side, v across; local metres -> world metres."""
    def __init__(self, ox, oy, ang):
        self.o, self.c, self.s = (ox, oy), math.cos(ang), math.sin(ang)

    def w(self, u, v):
        return (self.o[0] + u * self.c - v * self.s, self.o[1] + u * self.s + v * self.c)

    def rect(self, u0, v0, u1, v1):
        return [self.w(u0, v0), self.w(u1, v0), self.w(u1, v1), self.w(u0, v1)]


def rect_hits(poly, rect):
    x0, y0, x1, y1 = rect
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in poly) or \
        (min(p[0] for p in poly) < x1 and max(p[0] for p in poly) > x0 and min(p[1] for p in poly) < y1 and max(p[1] for p in poly) > y0)


# ------------------------------------------------------------------ building types (all in a block frame F)
WALL_TOWER = ["GlassDark", "GlassBlue", "GlassDark", "Limestone", "Deco"]


def water_tank(m, F, u, v, z, near):
    if not near and rng.random() < 0.5:
        return
    cx, cy = F.w(u, v)
    r = rng.uniform(2.2, 3.2)
    leg = 3.0
    if near:
        for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            lx, ly = F.w(u + du * r * 0.6, v + dv * r * 0.6)
            m.box(P(lx - .15, ly - .15)[0], P(lx - .15, ly - .15)[1], z * CM, P(lx + .15, 0)[0], P(0, ly + .15)[1], (z + leg) * CM, "Metal")
    m.prism(cx * CM, cy * CM, (z + leg) * CM, (z + leg + 4.2) * CM, r * CM, 8, "WoodTank", "WoodTank")
    m.prism(cx * CM, cy * CM, (z + leg + 4.2) * CM, (z + leg + 6.0) * CM, r * 1.05 * CM, 8, "WoodTank", r_top=0)


def rooftop(m, F, u0, v0, u1, v1, z, near, tank_p):
    if near or rng.random() < 0.6:   # mechanical box
        w, d = (u1 - u0) * rng.uniform(0.2, 0.4), (v1 - v0) * rng.uniform(0.2, 0.4)
        cu, cv = rng.uniform(u0 + w, u1 - w), rng.uniform(v0 + d, v1 - d)
        extrude(m, F.rect(cu - w / 2, cv - d / 2, cu + w / 2, cv + d / 2), z, z + rng.uniform(2.5, 4.5), "Concrete")
    if rng.random() < tank_p and u1 - u0 > 9 and v1 - v0 > 9:
        water_tank(m, F, rng.uniform(u0 + 4, u1 - 4), rng.uniform(v0 + 4, v1 - 4), z, near)


def cornice(m, F, u0, v0, u1, v1, z, mat, out=0.45):
    # top stops 6 cm under the roof it wraps: a flush top z-fought with the roof surface
    extrude(m, F.rect(u0 - out, v0 - out, u1 + out, v1 + out), z - 0.06, z + 0.64, mat, mat)


def tower(m, F, u0, v0, u1, v1, h, style, near):
    if style == "glass":
        mat = rng.choice(["GlassDark", "GlassBlue", "GlassDark", "GlassSteel"])
        if rng.random() < 0.35 and h > 120:
            h1 = h * rng.uniform(0.55, 0.75)
            extrude(m, F.rect(u0, v0, u1, v1), 0, h1, mat)
            i = min(u1 - u0, v1 - v0) * rng.uniform(0.1, 0.2)
            extrude(m, F.rect(u0 + i, v0 + i, u1 - i, v1 - i), h1, h, mat)
            u0, v0, u1, v1 = u0 + i, v0 + i, u1 - i, v1 - i
        else:
            extrude(m, F.rect(u0, v0, u1, v1), 0, h, mat)
        i = min(u1 - u0, v1 - v0) * 0.18
        extrude(m, F.rect(u0 + i, v0 + i, u1 - i, v1 - i), h, h + rng.uniform(5, 12), "Metal")
    elif style == "deco":                                        # setback "wedding cake" with a spire
        mat = rng.choice(["Deco", "Limestone", "BrickDark", "Deco"])
        tiers = rng.randint(3, 5)
        z = 0.0
        fr = [0.32, 0.26, 0.2, 0.14, 0.08]
        for t in range(tiers):
            zt = h if t == tiers - 1 else z + h * fr[t] * (1.6 if t == 0 else 1.0)
            zt = min(zt, h)
            extrude(m, F.rect(u0, v0, u1, v1), z, zt, mat)
            if near:
                cornice(m, F, u0, v0, u1, v1, zt - 0.7, mat, 0.25)
            z = zt
            if z >= h:
                break
            iu, iv = (u1 - u0) * rng.uniform(0.08, 0.14), (v1 - v0) * rng.uniform(0.08, 0.14)
            u0, v0, u1, v1 = u0 + iu, v0 + iv, u1 - iu, v1 - iv
        cx, cy = F.w((u0 + u1) / 2, (v0 + v1) / 2)
        r = min(u1 - u0, v1 - v0) * 0.35
        if h > 150:
            m.prism(cx * CM, cy * CM, h * CM, (h + h * 0.08) * CM, r * CM, 8, mat, r_top=r * 0.6)
            m.prism(cx * CM, cy * CM, (h + h * 0.08) * CM, (h + h * 0.2) * CM, r * 0.6 * CM, 8, "Metal", r_top=0.3 * CM / CM)
        else:
            m.prism(cx * CM, cy * CM, h * CM, (h + 8) * CM, r * CM, 4, mat, r_top=0)
    elif style == "pencil":                                      # 57th St supertall
        mat = rng.choice(["GlassDark", "Limestone", "GlassSteel"])
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        hw = min(14.0, (u1 - u0) / 2)
        hd = min(14.0, (v1 - v0) / 2)
        extrude(m, F.rect(u0, v0, u1, v1), 0, 18, "Limestone")
        if hw * 2 > (u1 - u0) - 0.5 or hd * 2 > (v1 - v0) - 0.5:      # podium as wide as the tower: inset the shaft
            hw, hd = hw - 1.5, hd - 1.5
        extrude(m, F.rect(cu - hw, cv - hd, cu + hw, cv + hd), 18, h, mat)
        extrude(m, F.rect(cu - hw * 0.7, cv - hd * 0.7, cu + hw * 0.7, cv + hd * 0.7), h, h + 14, mat)
    else:                                                        # stone slab office
        mat = rng.choice(["Limestone", "Concrete", "BrickDark"])
        extrude(m, F.rect(u0, v0, u1, v1), 0, h, mat)
        rooftop(m, F, u0, v0, u1, v1, h, near, 0.0)


def apartment(m, F, u0, v0, u1, v1, h, near, mats=("Brick", "Limestone", "BrickDark", "Brick")):
    mat = rng.choice(mats)
    hb = h if h < 40 or rng.random() < 0.4 else h * rng.uniform(0.78, 0.9)
    extrude(m, F.rect(u0, v0, u1, v1), 0, hb, mat)
    if near:
        cornice(m, F, u0, v0, u1, v1, hb - 0.7, mat)
    top = hb
    if hb < h:
        i = rng.uniform(2.5, 5.0)
        if u1 - u0 > 2 * i + 6 and v1 - v0 > 2 * i + 6:
            extrude(m, F.rect(u0 + i, v0 + i, u1 - i, v1 - i), hb, h, mat)
            u0, v0, u1, v1, top = u0 + i, v0 + i, u1 - i, v1 - i, h
    rooftop(m, F, u0, v0, u1, v1, top, near, 0.65)


def rowhouses(m, F, u0, u1, v_street, v_back, near, hmin, hmax, mats):
    """a row of narrow units along u, front on v_street; depth to v_back."""
    rx, ry = F.w((u0 + u1) / 2, (v_street + v_back) / 2)
    ring = buildings.in_ring(rx, ry)
    if ring:                         # 1-1.5 km: rows keep their massing, slots recoloured by buildings.py
        m, m_real = mk.Mesh(), m
    u = u0
    mat = rng.choice(mats)
    h = rng.uniform(hmin, hmax)
    while u < u1 - 4:
        w = rng.uniform(5.5, 8.5)
        if u + w > u1 - 4:
            w = u1 - u
        if rng.random() < 0.3:                      # new owner, new look
            mat, h = rng.choice(mats), rng.uniform(hmin, hmax)
        hh = h + rng.uniform(-1.0, 1.0)
        va, vb = min(v_street, v_back), max(v_street, v_back)
        extrude(m, F.rect(u, va, u + w, vb), 0, hh, mat)
        if near:
            out = -0.5 if v_street < v_back else 0.5
            vs = v_street
            extrude(m, F.rect(u, min(vs, vs + out), u + w, max(vs, vs + out)), hh - 0.9, hh - 0.2, mat, mat)
            if hh > 17 and rng.random() < 0.5:     # tenement fire escape on the street front
                fe = -1.3 if v_street < v_back else 1.3
                fl = 3.2
                z = 4.0
                while z < hh - 2:
                    extrude(m, F.rect(u + w * 0.2, min(vs, vs + fe), u + w * 0.8, max(vs, vs + fe)), z, z + 0.12, "Metal", "Metal")
                    z += fl
                extrude(m, F.rect(u + w * 0.2, min(vs + fe, vs + fe * 1.05), u + w * 0.24, max(vs + fe, vs + fe * 1.05)), 4.0, hh - 2, "Metal", "Metal")
        u += w
    if ring:
        buildings.ring_lot(m_real, m, rx, ry, crown=False)


def heights_for(z, x, y, ave_lot):
    """(height m, style) for a lot."""
    if z == "midtown":
        if 1080 < y < 1380 and -620 < x < 700 and rng.random() < 0.18:
            return rng.uniform(300, 470), "pencil"
        if -1420 < x < -880 and -950 < y < -420:
            return rng.uniform(170, 390), "glass"
        if rng.random() < (0.7 if ave_lot else 0.45):
            h = min(380, max(70, rng.lognormvariate(math.log(150), 0.45)))
            return h, rng.choice(["glass", "glass", "deco", "slab"])
        return rng.uniform(30, 95), "apartment"
    if z == "fidi":
        if rng.random() < 0.6:
            h = min(400, max(90, rng.lognormvariate(math.log(170), 0.45)))
            return h, rng.choice(["glass", "deco", "deco", "slab"])
        return rng.uniform(40, 110), "apartment"
    if z == "civic":
        return (rng.uniform(60, 180), rng.choice(["slab", "deco", "glass"])) if rng.random() < 0.4 else (rng.uniform(25, 70), "apartment")
    if z == "chelsea":
        if rng.random() < 0.15:
            return rng.uniform(80, 200), rng.choice(["glass", "slab", "deco"])
        return (rng.uniform(30, 70), "apartment") if ave_lot or rng.random() < 0.5 else (rng.uniform(16, 26), "row")
    if z == "soho":
        return rng.uniform(20, 42), "loft"
    if z == "les":
        if rng.random() < 0.08:
            return rng.uniform(50, 75), "project"
        return rng.uniform(17, 26), "row"
    if z == "village":
        return (rng.uniform(25, 60), "apartment") if ave_lot else (rng.uniform(12, 19), "row")
    if z == "upper":
        return (rng.uniform(50, 100), "apartment") if ave_lot else ((rng.uniform(14, 21), "row") if rng.random() < 0.85 else (rng.uniform(30, 60), "apartment"))
    if z == "harlem":
        if rng.random() < 0.07:
            return rng.uniform(45, 70), "project"
        return (rng.uniform(18, 30), "apartment") if ave_lot else (rng.uniform(13, 19), "row")
    return rng.uniform(20, 32), "apartment"


def build_lot(m, F, u0, v0, u1, v1, z, x, y, ave_lot, near):
    h, style = heights_for(z, x, y, ave_lot)
    varied, ring = buildings.in_range(x, y), buildings.in_ring(x, y)
    if varied or ring:               # plain building goes to a scratch mesh (keeps rng in step); buildings.py draws the real one
        m, m_real = mk.Mesh(), m
        if varied:
            buildings.build_lot(m_real, F, u0, v0, u1, v1, h, style, x, y)
    if style in ("glass", "deco", "slab", "pencil"):
        tower(m, F, u0, v0, u1, v1, h, style, near)
    elif style == "loft":
        apartment(m, F, u0, v0, u1, v1, h, near, ("Brick", "BrickDark", "Concrete", "Limestone"))
    elif style == "project":
        apartment(m, F, u0 + 4, v0 + 4, u1 - 4, v1 - 4, h, near, ("Brick", "Concrete"))
    elif style == "row":
        apartment(m, F, u0, v0, u1, v1, h, near, ("Brick", "Brownstone"))
    else:
        apartment(m, F, u0, v0, u1, v1, h, near)
    if ring:                         # 1-1.5 km: same massing, recoloured slots, a simple crown on 30 %
        buildings.ring_lot(m_real, m, x, y)


def build_block(F, W, D, z, residential_rows, sidewalk=4.5, is_grid=True):
    """one city block in frame F (u along W, v across D); returns nothing, writes into tiles."""
    cx, cy = F.w(W / 2, D / 2)
    m = tile_of(cx, cy)
    poly = F.rect(0, 0, W, D)
    extrude(m, poly, -0.15, 0.0, "Sidewalk", "Sidewalk")
    near = math.hypot(cx, cy) < NEAR
    s = sidewalk
    buildings.set_block(W, D, s)
    u, end = s, W - s
    first = True
    while u < end - 5:
        ave_lot = first or (end - u) < 40
        if residential_rows and not ave_lot:
            w = min(rng.uniform(40, 110), end - u - 30) if (end - u) > 70 else end - u
        else:
            w = rng.uniform(22, 38) if residential_rows else rng.uniform(20, 55)
        w = min(w, end - u)
        if end - (u + w) < 12:
            w = end - u
        lot = F.rect(u, s, u + w, D - s)
        lx, ly = F.w(u + w / 2, D / 2)
        skip = rect_hits(lot, TOWER_RECT) or near_broadway(lx, ly, 14 + w * 0.35) or near_bridge_approach(lx, ly, 25 + w * 0.3)
        if not skip:
            if residential_rows and not ave_lot:
                depth = rng.uniform(15, 21)
                hmin, hmax = (14, 20) if z in ("upper", "village", "harlem") else (17, 26)
                mats = ("Brownstone", "Brownstone", "Brick") if z in ("upper", "harlem", "village") else ("Brick", "BrickDark", "Brick")
                rowhouses(m, F, u, u + w, s, s + depth, near, hmin, hmax, mats)
                rowhouses(m, F, u, u + w, D - s, D - s - depth, near, hmin, hmax, mats)
            elif not residential_rows and rng.random() < 0.3 and D > 45:
                build_lot(m, F, u, s, u + w, D / 2, z, lx, ly, ave_lot, near)
                build_lot(m, F, u, D / 2, u + w, D - s, z, lx, ly, ave_lot, near)
            else:
                build_lot(m, F, u, s, u + w, D - s, z, lx, ly, ave_lot, near)
            if math.hypot(lx, ly) < STREET_R and not (residential_rows and not ave_lot):
                storefronts(m, F, u, u + w, s, D - s, first, end - (u + w) < 1)
        u += w
        first = False


AWNINGS = ["Awning1", "Awning2", "Awning3", "Awning4"]


def storefronts(m, F, u0, u1, v0, v1, first, last):
    """ground-floor shops on the street faces of a lot: awning slab + sign board (only near the tower)."""
    faces = [("v", v0, -1), ("v", v1, 1)] + ([("u", u0, -1)] if first else []) + ([("u", u1, 1)] if last else [])
    for ax, at, sgn in faces:
        a0, a1 = (u0, u1) if ax == "v" else (v0, v1)
        x = a0 + 0.8
        while x < a1 - 3:
            w = min(rng2.uniform(6, 14), a1 - 0.8 - x)
            if rng2.random() < 0.8 and w > 3:
                mat = rng2.choice(AWNINGS)
                if ax == "v":
                    aw = F.rect(x + 0.3, min(at, at + 1.6 * sgn), x + w - 0.3, max(at, at + 1.6 * sgn))
                    sg = F.rect(x + 0.6, min(at, at + 0.15 * sgn), x + w - 0.6, max(at, at + 0.15 * sgn))
                else:
                    aw = F.rect(min(at, at + 1.6 * sgn), x + 0.3, max(at, at + 1.6 * sgn), x + w - 0.3)
                    sg = F.rect(min(at, at + 0.15 * sgn), x + 0.6, max(at, at + 0.15 * sgn), x + w - 0.6)
                extrude(m, aw, 2.9, 3.25, mat, mat)
                extrude(m, sg, 3.35, 4.1, "Sign", "Sign")
            x += w


def park(poly_m, tree_density, waters=(), clear=()):
    xs, ys = [p[0] for p in poly_m], [p[1] for p in poly_m]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    m = tile_of(cx, cy)
    extrude(m, poly_m, -0.15, 0.0, "Grass", "Grass")
    for wpoly in waters:
        extrude(m, wpoly, -0.15, 0.02, "Grass", "Water")
    area = (max(xs) - min(xs)) * (max(ys) - min(ys))
    for _ in range(int(area * tree_density)):
        x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
        if not point_in(poly_m, x, y) or any(point_in(w, x, y) for w in waters) or any(point_in(c, x, y) for c in clear):
            continue
        r, h = rng.uniform(3.5, 7.0), rng.uniform(9, 17)
        TREE_LOG.append((x, y, r))
        tm = tile_of(x, y)
        # toon "lollipop" tree: short trunk + smooth round canopy (sometimes a second, smaller blob)
        trunk = h * 0.3
        tm.prism(x * CM, y * CM, 0, (trunk + r * 0.4) * CM, 0.4 * CM, 6, "Bark", "Bark", r_top=0.28 * CM)
        leaf = "TreesLight" if rng.random() < 0.4 else "Trees"
        tm.sphere(x * CM, y * CM, (trunk + r * 0.85) * CM, r * CM, r * 0.85 * CM, leaf)
        if rng.random() < 0.35:
            a = rng.random() * 6.283
            tm.sphere((x + math.cos(a) * r * 0.6) * CM, (y + math.sin(a) * r * 0.6) * CM, (trunk + r * 1.35) * CM,
                      r * 0.62 * CM, r * 0.55 * CM, leaf)


def ellipse(cx, cy, rx, ry, n=16, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + rx * math.cos(a) * c - ry * math.sin(a) * s, cy + rx * math.cos(a) * s + ry * math.sin(a) * c)
            for a in (2 * math.pi * k / n for k in range(n))]


# ------------------------------------------------------------------ Manhattan: 1811 grid
n_blocks = 0
cp = CENTRAL_PARK
for k in range(-45, 185):
    y0, y1 = 40 + STREET_P * k + STREET_W / 2, 40 + STREET_P * (k + 1) - STREET_W / 2
    yc = (y0 + y1) / 2
    span = shore_span(MANHATTAN, yc)
    if not span:
        continue
    xw, xe = span[0] + 45, span[1] - 45
    edges = [xw]
    for ax, _n in AVES:
        edges += [ax - AVE_W / 2, ax + AVE_W / 2]
    edges.append(xe)
    for i in range(0, len(edges), 2):
        a, b = max(edges[i], xw), min(edges[i + 1], xe)
        if b - a < 25:
            continue
        xc = (a + b) / 2
        if yc < GRID_EAST_Y or (yc < GRID_WEST_Y and xc < -35):
            continue                                          # older street grids below 14th / Houston
        if cp[0] - 5 < xc < cp[2] + 5 and cp[1] - 30 < yc < cp[3] + 30:
            continue                                          # Central Park
        if any(px0 <= xc <= px1 and py0 <= yc <= py1 for px0, py0, px1, py1, _n in SMALL_PARKS):
            continue
        z = zone(xc, yc)
        build_block(Frame(a, y0, 0.0), b - a, y1 - y0, z, residential_rows=z not in ("midtown", "fidi", "civic"))
        n_blocks += 1

# ------------------------------------------------------------------ Manhattan: older grids below 14th St / Houston St
SUBZONES = [  # (predicate, angle deg, block u, block v, street)
    (lambda x, y: x < -35 and GRID_EAST_Y <= y < GRID_WEST_Y, 26, 110, 70, 14),       # West Village
    (lambda x, y: GRID_EAST_Y > y >= -4300 and x < 300, 0, 95, 60, 14),               # SoHo / Tribeca
    (lambda x, y: GRID_EAST_Y > y >= -5000 and x >= 300, 0, 75, 60, 13),              # LES / Chinatown
    (lambda x, y: -4300 > y >= -5600 and (x < 300 or y < -5000), 12, 85, 80, 14),    # Civic Center
    (lambda x, y: y < -5600, 35, 70, 60, 12)]                                          # Financial District
for pred, ang, bu, bv, st in SUBZONES:
    a = math.radians(ang)
    for i in range(-80, 80):
        for j in range(-80, 80):
            # lattice anchored at the Battery so the rotated grids stay put
            ox, oy = -500 + i * (bu + st) * math.cos(a) - j * (bv + st) * math.sin(a), -7150 + i * (bu + st) * math.sin(a) + j * (bv + st) * math.cos(a)
            F = Frame(ox, oy, a)
            corners = F.rect(0, 0, bu, bv)
            cx, cy = F.w(bu / 2, bv / 2)
            if not pred(cx, cy) or not all(pred(px, py) for px, py in corners):
                continue
            if not all(point_in(MANHATTAN, px, py) for px, py in corners):
                continue
            if any(shore_span(MANHATTAN, py) and (px < shore_span(MANHATTAN, py)[0] + 40 or px > shore_span(MANHATTAN, py)[1] - 40) for px, py in corners):
                continue
            if cy < -6850 or any(px0 <= cx <= px1 and py0 <= cy <= py1 for px0, py0, px1, py1, _n in SMALL_PARKS):
                continue
            z = zone(cx, cy)
            build_block(F, bu, bv, z, residential_rows=z in ("village", "les"))
            n_blocks += 1
print("manhattan blocks", n_blocks)

# ------------------------------------------------------------------ street detail around the tower (NYC rules: one-way avenues
# alternating from 6th Ave northbound, even-numbered streets eastbound / odd westbound; signals on the far-right corner)
AVE_DIR = {}
for _i, (_x, _n) in enumerate(AVES):
    AVE_DIR[_x] = 1 if (_i - 6) % 2 == 0 else -1
traffic = {"lanes": [], "signals": {"cycle": 30.0, "ave_green": 13.0, "yellow": 2.0}}


def street_y(k):
    return 40 + STREET_P * k


def paint(m, x0, y0, x1, y1, mat="Paint"):
    extrude(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], -0.15, -0.13, mat, mat)


def dashes_y(m, x, y0, y1, dash=3.0, gap=6.0, w=0.15):
    y = y0
    while y + dash < y1:
        paint(m, x - w, y, x + w, y + dash)
        y += dash + gap


def dashes_x(m, y, x0, x1, dash=3.0, gap=6.0, w=0.15):
    x = x0
    while x + dash < x1:
        paint(m, x, y - w, x + dash, y + w)
        x += dash + gap


def bx(m, x0, y0, z0, x1, y1, z1, mat):
    m.box(min(x0, x1) * CM, min(y0, y1) * CM, z0 * CM, max(x0, x1) * CM, max(y0, y1) * CM, z1 * CM, mat)


def pole(m, x, y, h, r=0.12, mat="Metal"):
    m.prism(x * CM, y * CM, 0, h * CM, r * CM, 8, mat, mat)


def signal_head(m, x, y, z, face, group):
    """housing with red/yellow/green lenses on the side facing `face` (towards the approaching cars)."""
    fx, fy = face
    bx(m, x - .22, y - .22, z - 1.1, x + .22, y + .22, z, "SignalBody")
    for i, lamp in enumerate(("Red", "Yel", "Grn")):
        lz = z - 0.2 - i * 0.35
        lx, ly = x + fx * 0.22, y + fy * 0.22
        if fx:
            bx(m, lx, ly - .13, lz - .13, lx + fx * .05, ly + .13, lz + .13, f"Sig{lamp}{group}")
        else:
            bx(m, lx - .13, ly, lz - .13, lx + .13, ly + fy * .05, lz + .13, f"Sig{lamp}{group}")


def signal_pole(m, x, y, arm_dx, arm_dy, arm_len, face, group):
    pole(m, x, y, 6.5, 0.14, "SignalBody")
    ex, ey = x + arm_dx * arm_len, y + arm_dy * arm_len
    if arm_dx:
        bx(m, x, y - .08, 6.1, ex, y + .08, 6.3, "SignalBody")
    else:
        bx(m, x - .08, y, 6.1, x + .08, ey, 6.3, "SignalBody")
    signal_head(m, ex, ey, 6.1, face, group)
    signal_head(m, x + face[0] * 0.3, y + face[1] * 0.3, 4.2, face, group)


def street_lamp(m, x, y, dx, dy):
    pole(m, x, y, 8.0, 0.11, "Metal")
    ex, ey = x + dx * 2.2, y + dy * 2.2
    bx(m, x - .06, y - .06, 7.8, ex + .06 * (1 if dx >= 0 else -1), ey + .06 * (1 if dy >= 0 else -1), 7.95, "Metal")
    bx(m, ex - .35, ey - .2, 7.6, ex + .35, ey + .2, 7.85, "LampHead")


near_aves = [x for x, _n in AVES if abs(x) < STREET_R + 300]
for k in range(-12, 13):
    ys = street_y(k)
    for ax in near_aves:
        if math.hypot(ax, ys) > STREET_R:
            continue
        m = tile_of(ax, ys)
        ad, sd = AVE_DIR[ax], (1 if (42 + k) % 2 == 0 else -1)
        hx, hy = AVE_W / 2, STREET_W / 2
        for side in (-1, 1):                     # crosswalks across the avenue (north/south) and the street (east/west)
            yb = ys + side * (hy + 0.6)
            x = ax - hx + 0.6
            while x < ax + hx - 0.6:
                paint(m, x, min(yb, yb + side * 3.4), x + 0.6, max(yb, yb + side * 3.4))
                x += 1.2
            xb = ax + side * (hx + 0.6)
            y = ys - hy + 0.6
            while y < ys + hy - 0.6:
                paint(m, min(xb, xb + side * 3.4), y, max(xb, xb + side * 3.4), y + 0.6)
                y += 1.2
        sy = ys - ad * (hy + 4.6)                # stop lines on the approach side
        paint(m, ax - 12, min(sy, sy - ad * 0.5), ax + 12, max(sy, sy - ad * 0.5))
        sx = ax - sd * (hx + 4.6)
        paint(m, min(sx, sx - sd * 0.5), ys - 7, max(sx, sx - sd * 0.5), ys + 7)
        signal_pole(m, ax + ad * (hx + 1.2), ys + ad * (hy + 1.2), -ad, 0, 7.0, (0, -ad), "A")
        signal_pole(m, ax + sd * (hx + 1.2), ys - sd * (hy + 1.2), 0, sd, 5.0, (-sd, 0), "S")
        for cx_, cy_ in ((1, 1), (-1, -1), (1, -1), (-1, 1)):   # corner clutter
            px, py = ax + cx_ * (hx + 2.5), ys + cy_ * (hy + 2.5)
            r = rng2.random()
            if r < 0.35:
                m.prism(px * CM, py * CM, 0, 0.75 * CM, 0.16 * CM, 8, "Hydrant", "Hydrant")
                m.prism(px * CM, py * CM, 0.75 * CM, 0.9 * CM, 0.12 * CM, 8, "Hydrant", r_top=0.05 * CM)
            elif r < 0.7:
                m.prism(px * CM, py * CM, 0, 0.95 * CM, 0.3 * CM, 10, "BinGreen", "Metal")
for k in range(-12, 13):                         # lane paint, lamps, street trees
    y0, y1 = street_y(k) + STREET_W / 2 + 4.5, street_y(k + 1) - STREET_W / 2 - 4.5
    for ax in near_aves:
        if math.hypot(ax, (y0 + y1) / 2) > STREET_R:
            continue
        m = tile_of(ax, y0)
        for i in range(1, 6):
            dashes_y(m, ax - 12 + 4 * i, y0, y1)
        paint(m, ax - 12.1, y0, ax - 11.9, y1)
        paint(m, ax + 11.9, y0, ax + 12.1, y1)
        for side in (-1, 1):
            yy = y0 + 6
            while yy < y1 - 4:
                street_lamp(m, ax + side * (AVE_W / 2 + 0.7), yy, -side, 0)
                yy += 28
    ys = street_y(k)
    for i in range(len(near_aves) - 1):
        xa, xb = near_aves[i] + AVE_W / 2 + 4.5, near_aves[i + 1] - AVE_W / 2 - 4.5
        if xb <= xa or math.hypot((xa + xb) / 2, ys) > STREET_R:
            continue
        m = tile_of((xa + xb) / 2, ys)
        dashes_x(m, ys, xa, xb)
        for side in (-1, 1):
            xx = xa + 5
            while xx < xb - 3:
                cy_ = ys + side * (STREET_W / 2 + 1.2)
                if rng2.random() < 0.55 and not (TOWER_RECT[0] - 5 < xx < TOWER_RECT[2] + 5 and abs(cy_) < 45):
                    r = rng2.uniform(1.6, 2.3)
                    TREE_LOG.append((xx, cy_, r))
                    m.prism(xx * CM, cy_ * CM, 0, 2.6 * CM, 0.12 * CM, 6, "Bark", "Bark")
                    m.sphere(xx * CM, cy_ * CM, (2.6 + r * 0.7) * CM, r * CM, r * 0.85 * CM, "TreesLight" if rng2.random() < 0.5 else "Trees")
                xx += rng2.uniform(9, 14)
            street_lamp(m, (xa + xb) / 2, ys + side * (STREET_W / 2 + 0.7), 0, -side)
# subway entrance across 6th Ave from the tower: green railings + globe lamps
m = tile_of(-60, 20)
sx0, sy0 = -62.0, 14.0
extrude(m, [(sx0, sy0), (sx0 + 3.2, sy0), (sx0 + 3.2, sy0 + 7), (sx0, sy0 + 7)], 0, 0.05, "Metal", "SubwayStairs")
for a, b, c, d in ((sx0, sy0, sx0 + 0.08, sy0 + 7), (sx0 + 3.12, sy0, sx0 + 3.2, sy0 + 7), (sx0, sy0 + 6.92, sx0 + 3.2, sy0 + 7)):
    extrude(m, [(a, b), (c, b), (c, d), (a, d)], 0, 1.1, "SubwayGreen", "SubwayGreen")
for gx in (sx0, sx0 + 3.2):
    pole(m, gx, sy0, 1.6, 0.06, "SubwayGreen")
    m.sphere(gx * CM, sy0 * CM, 1.8 * CM, 0.22 * CM, 0.22 * CM, "GlobeLight")

# traffic lanes for the car system (metres; s runs along the driving direction from the lane start)
for ax in near_aves:
    if abs(ax) > 500:
        continue
    d = AVE_DIR[ax]
    for i in (1, 2, 3, 4):
        lx = ax - 12 + 4 * i - 2
        stops = sorted((street_y(k) - d * (STREET_W / 2 + 5.0)) * d + 520.0 for k in range(-8, 8))
        traffic["lanes"].append({"start": [lx, -d * 520.0], "dir": [0, d], "len": 1040.0, "group": "A",
                                 "stops": [v for v in stops if 0 < v < 1040]})
for k in range(-5, 6):
    ys = street_y(k)
    d = 1 if (42 + k) % 2 == 0 else -1
    for off in (-2.5, 2.5):
        stops = sorted((ax - d * (AVE_W / 2 + 5.0)) * d + 600.0 for ax in near_aves)
        traffic["lanes"].append({"start": [-d * 600.0, ys + off], "dir": [d, 0], "len": 1200.0, "group": "S",
                                 "stops": [v for v in stops if 0 < v < 1200]})
json.dump(traffic, open(os.path.join(OUT, "traffic.json"), "w"), indent=1)
print("traffic lanes", len(traffic["lanes"]))

# ------------------------------------------------------------------ parks
cpx0, cpy0, cpx1, cpy1 = CENTRAL_PARK
reservoir = ellipse(-120, (cpy0 + cpy1) / 2 + 900, 330, 420, 20)
lake = ellipse(-300, cpy0 + 1100, 180, 90, 14, 0.4)
harlem_meer = ellipse(150, cpy1 - 150, 120, 80, 12)
pond = ellipse(150, cpy0 + 120, 70, 45, 10, -0.3)
great_lawn = [(-330, cpy0 + 1500), (0, cpy0 + 1500), (0, cpy0 + 1850), (-330, cpy0 + 1850)]
sheep = [(-500, cpy0 + 450), (-260, cpy0 + 450), (-260, cpy0 + 700), (-500, cpy0 + 700)]
park([(cpx0, cpy0), (cpx1, cpy0), (cpx1, cpy1), (cpx0, cpy1)], 1 / 170.0, (reservoir, lake, harlem_meer, pond), (great_lawn, sheep))
for px0, py0, px1, py1, name in SMALL_PARKS:
    park([(px0, py0), (px1, py0), (px1, py1), (px0, py1)], 1 / 220.0)
    if name == "Bryant":                                             # the library on the park's east side
        F = Frame(px1 - 4, py0 + 4, 0.0)
        extrude(tile_of(px1, py0), F.rect(-95, 0, 0, py1 - py0 - 8), 0, 24, "Limestone")
park([(-500, -7150), (-1150, -6500), (-1000, -6400), (-300, -6850), (200, -7000)], 1 / 300.0)               # Battery Park
for yy in range(1600, 11000, 800):                                                   # Riverside Park strip
    span = shore_span(MANHATTAN, yy)
    span2 = shore_span(MANHATTAN, yy + 800)
    if span and span2:
        park([(span[0], yy), (span[0] + 44, yy), (span2[0] + 44, yy + 800), (span2[0], yy + 800)], 1 / 180.0)

# ------------------------------------------------------------------ streetscape: curbs, plazas, furniture, greenery (own rng)
import landscape  # noqa: E402
landscape.build(sys.modules[__name__])

# ------------------------------------------------------------------ islands, piers, bridges
for poly, z0 in ((ROOSEVELT, "Roosevelt"), (GOVERNORS, "Governors")):
    m = tile_of(*poly[0])
    extrude(m, poly, -6, 0, "Concrete", "Grass" if z0 == "Governors" else "Sidewalk")
for x, y in [(1650, 1800), (1690, 2500), (1720, 3200)]:
    F = Frame(x - 25, y - 30, 0.0)
    apartment(tile_of(x, y), F, 0, 0, 50, 60, rng.uniform(20, 55), False)
for yy in range(-6200, 2600, 260):                                                   # Hudson piers
    span = shore_span(MANHATTAN, yy)
    if not span or rng.random() < 0.25:
        continue
    L = rng.uniform(150, 260)
    m = tile_of(span[0], yy)
    extrude(m, [(span[0] - L, yy), (span[0] + 5, yy), (span[0] + 5, yy + 26), (span[0] - L, yy + 26)], -6, 0.4, "Concrete", "Sidewalk")
    if rng.random() < 0.5:
        extrude(m, [(span[0] - L + 10, yy + 3), (span[0] - 10, yy + 3), (span[0] - 10, yy + 23), (span[0] - L + 10, yy + 23)], 0.4, rng.uniform(8, 14), "Concrete", "Roof")


def bridge(name, a, b, deck, tower_h):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    hw = 14.0
    m = tile_of((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)

    def strip(p, q, z0, z1, w=hw, mat="Metal", top="Street"):
        extrude(tile_of(*p), [(p[0] + nx * w, p[1] + ny * w), (p[0] - nx * w, p[1] - ny * w), (q[0] - nx * w, q[1] - ny * w), (q[0] + nx * w, q[1] + ny * w)], z0, z1, mat, top)

    strip(a, b, deck - 3, deck)                                                          # main span deck
    for end, sgn in ((a, -1), (b, 1)):                                                   # approaches down to the street
        steps = 8
        for k in range(steps):
            p = (end[0] + sgn * ux * 260 * k / steps, end[1] + sgn * uy * 260 * k / steps)
            q = (end[0] + sgn * ux * 260 * (k + 1) / steps, end[1] + sgn * uy * 260 * (k + 1) / steps)
            zt = deck * (1 - (k + 0.5) / steps)
            strip(p, q, max(zt - 3, -0.2), zt, mat="Concrete")
    towers = [0.2, 0.8]
    for t in towers:
        cx, cy = a[0] + dx * t, a[1] + dy * t
        for sgn in (-1, 1):
            px, py = cx + nx * hw * sgn, cy + ny * hw * sgn
            extrude(m, ellipse(px, py, 5, 5, 4, math.atan2(dy, dx) + math.pi / 4), -3, tower_h, "Limestone" if name == "Brooklyn" else "Metal")
        extrude(m, [(cx + nx * hw - ux * 3, cy + ny * hw - uy * 3), (cx + nx * hw + ux * 3, cy + ny * hw + uy * 3),
                    (cx - nx * hw + ux * 3, cy - ny * hw + uy * 3), (cx - nx * hw - ux * 3, cy - ny * hw - uy * 3)], tower_h - 8, tower_h - 4, "Metal")
    # main cables: sagging polyline between tower tops, side spans down to the deck ends
    for sgn in (-1, 1):
        pts = []
        for k in range(0, 41):
            t = k / 40
            if t < towers[0]:
                z = deck + (tower_h - deck) * (t / towers[0])
            elif t > towers[1]:
                z = deck + (tower_h - deck) * ((1 - t) / (1 - towers[1]))
            else:
                s = (t - towers[0]) / (towers[1] - towers[0])
                z = tower_h - (tower_h - deck - 4) * (1 - (2 * s - 1) ** 2)
            pts.append((a[0] + dx * t + nx * hw * sgn, a[1] + dy * t + ny * hw * sgn, z))
        for p, q in zip(pts, pts[1:]):
            extrude(tile_of(p[0], p[1]), [(p[0] - nx * .6, p[1] - ny * .6), (p[0] + nx * .6, p[1] + ny * .6), (q[0] + nx * .6, q[1] + ny * .6), (q[0] - nx * .6, q[1] - ny * .6)],
                    min(p[2], q[2]), min(p[2], q[2]) + 1.2, "Metal", "Metal")


for b in BRIDGES:
    bridge(*b)

# ------------------------------------------------------------------ other boroughs + New Jersey: low-rise blocks to BOROUGH_R
BG_U, BG_V, BG_ST = 200.0, 80.0, 16.0          # same grid as M_DistantCity's street pattern (keeps lines aligned)
HOTSPOTS = [((900, -7700), 900, 90, 240), ((2500, 400), 900, 80, 210), ((-3500, -4300), 1100, 90, 250),   # DT Brooklyn, LIC, Jersey City
            ((-3300, -1500), 700, 25, 60), ((3500, 9800), 2500, 20, 55)]                                        # Hoboken, Bronx
n_b = 0
for i in range(int(-BOROUGH_R / BG_U) - 1, int(BOROUGH_R / BG_U) + 1):
    for j in range(int(-BOROUGH_R / BG_V) - 1, int(BOROUGH_R / BG_V) + 1):
        x0, y0 = i * BG_U + BG_ST / 2, j * BG_V + BG_ST / 2
        x1, y1 = (i + 1) * BG_U - BG_ST / 2, (j + 1) * BG_V - BG_ST / 2
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        d = math.hypot(cx, cy)
        if d > BOROUGH_R:
            continue
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        land = None
        for poly in (EAST, WEST, STATEN):
            if all(point_in(poly, px, py) for px, py in corners):
                land = poly
        if land is None or any(point_in(MANHATTAN, px, py) for px, py in corners):
            continue
        # keep a shoreline margin (waterfront roads)
        if not all(point_in(land, px + ox, py + oy) for px, py in corners for ox, oy in ((-60, 0), (60, 0), (0, -60), (0, 60))):
            continue
        m = tile_of(cx, cy)
        extrude(m, corners, -0.15, 0.0, "Sidewalk", "Sidewalk")
        hot = next(((r, lo, hi) for (hx, hy), r, lo, hi in HOTSPOTS if math.hypot(cx - hx, cy - hy) < r), None)
        F = Frame(x0, y0, 0.0)
        W, D = x1 - x0, y1 - y0
        u = 3.5
        while u < W - 8:
            w = min(rng.uniform(12, 45), W - 3.5 - u)
            if hot and rng.random() < 0.45:
                tower(m, F, u, 3.5, u + w, D - 3.5, rng.uniform(hot[1], hot[2]), rng.choice(["glass", "slab", "glass"]), False)
            elif rng.random() < 0.7:
                for vs, vb in ((3.5, 3.5 + rng.uniform(14, 22)), (D - 3.5, D - 3.5 - rng.uniform(14, 22))):
                    va, vbb = min(vs, vb), max(vs, vb)
                    extrude(m, F.rect(u, va, u + w, vbb), 0, rng.uniform(8, 17) * (1.6 if d < 3500 else 1.0),
                            rng.choice(["Brick", "Brownstone", "BrickDark", "Concrete"]))
            else:
                extrude(m, F.rect(u, 3.5, u + w, D - 3.5), 0, rng.uniform(12, 30) * (1.8 if d < 3500 else 1.0),
                        rng.choice(["Brick", "Concrete", "BrickDark", "Limestone"]))
            u += w + rng.uniform(0, 2)
        n_b += 1
print("borough blocks", n_b)

# ------------------------------------------------------------------ land masses (one tile)
land = mk.Mesh()
land.polygon_slab([P(x, y) for x, y in MANHATTAN], -12 * CM, -0.15 * CM, "Street", "Concrete")
for poly in (EAST, WEST, STATEN):
    land.polygon_slab([P(x, y) for x, y in poly], -12 * CM, -0.15 * CM, "Land", "Concrete")
land.write_glb(os.path.join(OUT, "SM_NYC_Land.glb"))

# ------------------------------------------------------------------ write tiles
manifest = {"tiles": ["SM_NYC_Land"]}
total = land.tri_count()
for (i, j), m in sorted(tiles.items()):
    if not m.groups:
        continue
    name = f"SM_NYC_{'m' if i < 0 else 'p'}{abs(i)}_{'m' if j < 0 else 'p'}{abs(j)}"
    m.write_glb(os.path.join(OUT, name + ".glb"))
    manifest["tiles"].append(name)
    total += m.tri_count()
for f in os.listdir(OUT):                         # stale tiles from an older layout
    if f.endswith(".glb") and f.startswith("SM_NYC_") and f[:-4] not in manifest["tiles"]:
        os.remove(os.path.join(OUT, f))
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
print("tiles", len(manifest["tiles"]), "triangles", total)
import build_cars  # noqa: E402,F401  (car meshes for BP_Traffic, adds "props" to the manifest)
import build_tower_frame  # noqa: E402,F401  (columns + beams of our tower)
import build_entrance  # noqa: E402,F401  (grand street entrance of our tower)
import build_gondola  # noqa: E402,F401  (BMU cradle body for BP_Gondola)
import build_rig  # noqa: E402,F401  (roof rail, trolley hooks, bosun chair)
