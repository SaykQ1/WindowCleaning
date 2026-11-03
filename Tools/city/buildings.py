"""Varied, detailed buildings within RADIUS m of our tower (stylised, chunky, colourful; no realism).

build_city.build_lot hands every lot inside RADIUS to build_lot() here. build_city still draws its plain extrusion into a
scratch mesh first, so its rng stays in step and the layout outside the radius is unchanged. Every lot gets its own
random stream seeded from its position, so a building's look depends only on where it stands.

Units: metres in (block frame F: u along the block, v across), meshkit works in cm. Windowed facade materials are
world-aligned (floor bands every FLOOR[mat] from z = 0), so heights snap to whole floors and balconies / bands sit on
the band boundaries. Horizontal and sloped faces always get flat materials.

Archetypes (chosen from the (height, style) build_city picked for the lot):
  towers  : setback tower with a crown, podium + shaft, prism / rounded / elliptic shaft, ribbon-band tower, fin tower,
            twin slabs with a sky bridge, terraced ziggurat with roof gardens, slab office on piloti, pencil supertall
  mid-rise: classic apartment (base storey, balconies, cornice, tanks), courtyard U-block, mansard roof, loft with
            pilasters, penthouse + roof garden
  crowns  : pyramid, stepped, spire, lantern, mansard, dome, water-tank cluster, mechanical penthouse with screens,
            fin crown, billboard, roof garden with parasols, antenna mast, helipad
  details : contrasting base storeys, cornices, parapets, ribbon bands, pilasters / fins, balconies, sky bridges,
            rooftop boxes, antennas, blade signs, rooftop billboards, parasols, planters
"""
import json
import math
import os
import random

import meshkit as mk

CM = 100.0
RADIUS = 1000.0          # m from the tower: lots inside get the varied archetypes
RING = 1500.0            # m: between RADIUS and RING the plain massing keeps, but slots are recoloured + 30 % get a crown
PALE_REJECT = 0.65       # chance to redraw when a wall pick lands on a pale (lum >= 0.78) slot (keeps pale <= ~8 % of lots)
FULL = 1000.0            # m: per-floor detail (balconies every floor, fins every bay, parapets on round shafts) inside this
_HERE = os.path.dirname(os.path.abspath(__file__))
_PAL = json.load(open(os.path.join(_HERE, "palette_buildings.json")))

# floor height (m) of every windowed facade material, so roofs / balconies land on the material's floor bands
FLOOR = {"Brick": 3.3, "BrickDark": 3.4, "Brownstone": 3.6, "Limestone": 3.8, "Deco": 3.8, "GlassDark": 4.0,
         "GlassBlue": 4.0, "GlassSteel": 4.0, "Concrete": 3.8}
FLOOR.update({n: v["floor"] / CM for n, v in _PAL.items() if isinstance(v, dict)})

# colour families (from the palette) so pale walls stay rare and the far silhouette reads as a colour field
_ORIG_WALLS = {"Brick": (0.66, 0.28, 0.17), "BrickDark": (0.45, 0.2, 0.15), "Brownstone": (0.52, 0.32, 0.22),
               "Limestone": (0.9, 0.82, 0.64), "Deco": (0.86, 0.74, 0.55), "GlassDark": (0.18, 0.36, 0.52),
               "GlassBlue": (0.25, 0.55, 0.72), "GlassSteel": (0.62, 0.68, 0.74), "Concrete": (0.62, 0.63, 0.68)}


def _family(c):
    lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    sat = (max(c) - min(c)) / max(c)
    if lum >= 0.78:
        return "pale"
    if lum < 0.3:
        return "dark"
    return "mid" if sat >= 0.25 else "neutral"


FAMILY = {n: _family(v["wall"]) for n, v in _PAL.items() if isinstance(v, dict)}
FAMILY.update({n: _family(c) for n, c in _ORIG_WALLS.items()})

MASONRY = ["Cream", "Ivory", "Terracotta", "Coral", "Peach", "Mustard", "Mint", "Sage", "SkyBlue", "Lavender", "Rose",
           "Sandstone", "Pistachio", "Butter", "Plum", "Olive", "Powder", "DenseGrid", "Brick", "Limestone", "Brownstone",
           "Tangerine", "Cobalt", "Jade", "Cherry", "Tangerine", "Cobalt", "Jade"]
DECO = ["TallNarrow", "Cream", "Ivory", "Sandstone", "Deco", "Limestone", "Peach", "Mustard", "Terracotta", "Coral",
        "Tangerine", "Cherry", "Jade"]
GLASS = ["GlassMint", "GlassGold", "GlassWhite", "GlassGreen", "GlassRose", "GlassAmber", "GlassLilac", "GlassBlack",
         "GlassBlue", "GlassDark", "GlassSteel", "Teal", "Navy", "Charcoal", "GlassTangerine", "GlassCobalt", "GlassCobalt"]
RIBBON = ["WhiteRibbon", "TealRibbon", "CoralRibbon", "WideBay", "TealRibbon", "CoralRibbon"]
OFFICE = ["WideBay", "WhiteRibbon", "Ivory", "Sage", "SkyBlue", "Charcoal", "Navy", "Teal", "Concrete", "Limestone", "Powder",
          "Cobalt", "Jade", "Tangerine", "Mustard"]
PLAIN_GLASS = ("GlassDark", "GlassBlue", "GlassSteel")
PLAIN_MASONRY = ("Brick", "BrickDark", "Brownstone", "Limestone", "Deco", "Concrete")
ROOFS = ["Roof", "RoofPale", "RoofPale", "RoofSlate", "RoofTeal", "RoofRed"]
CROWN_ROOFS = ["Copper", "RoofSlate", "RoofRed", "RoofTeal", "Gold", "Copper"]
BASES = ["Granite", "Marble", "BaseGreen", "BaseRed", "BaseBlue", "TrimDark", "Trim", "Granite"]
TRIMS = ["Trim", "Trim", "TrimDark", "Marble", "Copper", "Gold", "Metal"]
PARASOLS = ["Parasol1", "Parasol2", "Parasol3", "Parasol4"]
BILLBOARDS = ["Billboard1", "Billboard2", "Billboard3", "Billboard4", "Billboard5", "Billboard6"]

_blk = {"W": None, "D": None, "s": 4.5}
_last_wall = [None]
stats = {}


def in_range(x, y):
    return math.hypot(x, y) < RADIUS


def in_ring(x, y):
    return RADIUS <= math.hypot(x, y) < RING


def set_block(W, D, s=4.5):
    """build_block tells us the block size so lots know which of their faces look at a street."""
    _blk.update(W=W, D=D, s=s)


def _count(k):
    stats[k] = stats.get(k, 0) + 1


# ------------------------------------------------------------------ 2D shapes in the block frame (CCW, metres)
def rect_p(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def chamfer_p(u0, v0, u1, v1, c):
    return [(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c)]


def rounded_p(u0, v0, u1, v1, r, n=4):
    pts = []
    for (cu, cv, a0) in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return pts


def ellipse_p(cu, cv, ru, rv, n=16):
    return [(cu + ru * math.cos(2 * math.pi * k / n), cv + rv * math.sin(2 * math.pi * k / n)) for k in range(n)]


def regular_p(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def cross_p(u0, v0, u1, v1, a, b):
    """plus shape: corners notched by a (along u) x b (along v)."""
    return [(u0 + a, v0), (u1 - a, v0), (u1 - a, v0 + b), (u1, v0 + b), (u1, v1 - b), (u1 - a, v1 - b), (u1 - a, v1),
            (u0 + a, v1), (u0 + a, v1 - b), (u0, v1 - b), (u0, v0 + b), (u0 + a, v0 + b)]


def ushape_p(u0, v0, u1, v1, side, wing, depth):
    """U block, court open on `side` ('n' = towards v1, 's' = towards v0, 'e', 'w')."""
    if side == "n":
        return [(u0, v0), (u1, v0), (u1, v1), (u1 - wing, v1), (u1 - wing, v1 - depth), (u0 + wing, v1 - depth), (u0 + wing, v1), (u0, v1)]
    if side == "s":
        return [(u0, v0), (u0 + wing, v0), (u0 + wing, v0 + depth), (u1 - wing, v0 + depth), (u1 - wing, v0), (u1, v0), (u1, v1), (u0, v1)]
    if side == "e":
        return [(u0, v0), (u1, v0), (u1, v0 + wing), (u1 - depth, v0 + wing), (u1 - depth, v1 - wing), (u1, v1 - wing), (u1, v1), (u0, v1)]
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1), (u0, v1 - wing), (u0 + depth, v1 - wing), (u0 + depth, v0 + wing), (u0, v0 + wing)]


def offset_p(poly, d):
    """polygon grown outward by d (negative = inset), mitred corners; poly CCW."""
    if mk.signed_area(poly) < 0:
        poly = poly[::-1]
    n = len(poly)
    out = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        e1 = (bx - ax, by - ay)
        e2 = (cx - bx, cy - by)
        l1 = math.hypot(*e1) or 1.0
        l2 = math.hypot(*e2) or 1.0
        n1 = (e1[1] / l1, -e1[0] / l1)        # outward normal of a CCW polygon
        n2 = (e2[1] / l2, -e2[0] / l2)
        k = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
        k = max(k, 0.3)
        out.append((bx + (n1[0] + n2[0]) * d / k, by + (n1[1] + n2[1]) * d / k))
    return out


def scale_p(poly, s, c=None):
    if c is None:
        c = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    return [(c[0] + (u - c[0]) * s, c[1] + (v - c[1]) * s) for u, v in poly]


def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def snap(h, fh, lo=3):
    return max(lo, int(round(h / fh))) * fh


def pick(rng, lst, avoid=None):
    """a wall slot: never the neighbour's, and pale slots are redrawn most of the time."""
    c = rng.choice(lst)
    for _ in range(4):
        if (avoid is not None and c == avoid and len(lst) > 1) or (FAMILY.get(c) == "pale" and rng.random() < PALE_REJECT):
            c = rng.choice(lst)
            continue
        break
    return c


# ------------------------------------------------------------------ one lot
class Lot:
    def __init__(self, m, F, u0, v0, u1, v1, x, y, rng, lvl, street):
        self.m, self.F, self.rng, self.lvl = m, F, rng, lvl
        self.u0, self.v0, self.u1, self.v1 = u0, v0, u1, v1
        self.x, self.y = x, y
        self.street = street            # {'s','n','w','e'} -> bool: that face looks at a street / avenue
        self.w, self.d = u1 - u0, v1 - v0
        self.cu, self.cv = (u0 + u1) / 2, (v0 + v1) / 2
        self.roof = rng.choice(ROOFS)   # this building's flat-roof colour ("Roof" in slab() calls maps to it)

    # --- raw geometry (metres in the frame) -------------------------------------------------------------------------
    def world(self, poly):
        return [(xx * CM, yy * CM) for xx, yy in (self.F.w(u, v) for u, v in poly)]

    def slab(self, poly, z0, z1, side, top=None, bottom=False):
        """extruded polygon; `top` defaults to side (pass a flat material for roofs!)."""
        wp = self.world(poly)
        if mk.signed_area(wp) < 0:
            wp = wp[::-1]
        top = self.roof if top == "Roof" else (top or side)
        self.m.polygon_slab(wp, z0 * CM, z1 * CM, top, side)
        if bottom:
            for a, b, c in mk.ear_clip(wp):
                self.m.tri(side, (a[0], a[1], z0 * CM), (c[0], c[1], z0 * CM), (b[0], b[1], z0 * CM))

    def box(self, u0, v0, u1, v1, z0, z1, side, top=None, bottom=False):
        self.slab(rect_p(min(u0, u1), min(v0, v1), max(u0, u1), max(v0, v1)), z0, z1, side, top, bottom)

    def prism(self, cu, cv, z0, z1, r, n, side, top=None, r_top=None, bottom=False):
        cx, cy = self.F.w(cu, cv)
        self.m.prism(cx * CM, cy * CM, z0 * CM, z1 * CM, r * CM, n, side, top, None if r_top is None else r_top * CM)
        if bottom:                                              # downward fan (cantilevered discs: parasols, tanks)
            pts = [((cx + r * math.cos(2 * math.pi * k / n)) * CM, (cy + r * math.sin(2 * math.pi * k / n)) * CM, z0 * CM) for k in range(n)]
            for k in range(1, n - 1):
                self.m.tri(side, pts[0], pts[k + 1], pts[k])

    def sphere(self, cu, cv, z, r, rz, mat):
        cx, cy = self.F.w(cu, cv)
        self.m.sphere(cx * CM, cy * CM, z * CM, r * CM, rz * CM, mat)

    def frustum(self, bot, top, z0, z1, side, cap=None):
        """sides between two polygons with the same vertex count (planar when `top` is `bot` scaled about one centre)."""
        b, t = self.world(bot), self.world(top)
        if mk.signed_area(b) < 0:
            b, t = b[::-1], t[::-1]
        n = len(b)
        for k in range(n):
            a, bb = b[k], b[(k + 1) % n]
            c, d = t[(k + 1) % n], t[k]
            self.m.quad(side, (a[0], a[1], z0 * CM), (bb[0], bb[1], z0 * CM), (c[0], c[1], z1 * CM), (d[0], d[1], z1 * CM))
        if cap:
            for a, bb, c in mk.ear_clip(t):
                self.m.tri(cap, (a[0], a[1], z1 * CM), (bb[0], bb[1], z1 * CM), (c[0], c[1], z1 * CM))

    def pyramid(self, poly, z0, z1, mat, apex=None):
        wp = self.world(poly)
        if mk.signed_area(wp) < 0:
            wp = wp[::-1]
        ax, ay = self.F.w(*(apex or centroid(poly)))
        n = len(wp)
        for k in range(n):
            a, b = wp[k], wp[(k + 1) % n]
            self.m.tri(mat, (a[0], a[1], z0 * CM), (b[0], b[1], z0 * CM), (ax * CM, ay * CM, z1 * CM))

    # --- faces ---------------------------------------------------------------------------------------------------
    def face(self, side, u0=None, v0=None, u1=None, v1=None):
        """(axis, at, sgn, a0, a1): wall plane `at`, outward sign, extent along the face."""
        u0, v0, u1, v1 = self.u0 if u0 is None else u0, self.v0 if v0 is None else v0, self.u1 if u1 is None else u1, self.v1 if v1 is None else v1
        if side == "s": return ("v", v0, -1, u0, u1)
        if side == "n": return ("v", v1, 1, u0, u1)
        if side == "w": return ("u", u0, -1, v0, v1)
        return ("u", u1, 1, v0, v1)

    def face_box(self, side, a, b, out0, out1, z0, z1, mat, top=None, bottom=False, rect=None):
        """box hugging a wall face between a..b along it, from out0 to out1 metres outward of the wall plane."""
        ax, at, sgn, _a0, _a1 = self.face(side, *(rect or ()))
        o0, o1 = at + sgn * out0, at + sgn * out1
        if ax == "v":
            self.box(a, o0, b, o1, z0, z1, mat, top, bottom)
        else:
            self.box(o0, a, o1, b, z0, z1, mat, top, bottom)

    def street_faces(self):
        return [s for s in "snwe" if self.street.get(s)]

    # --- details -------------------------------------------------------------------------------------------------
    def cornice(self, poly, z, mat, out=0.5, h=0.8):
        # top stops 2 cm under the roof it wraps: a flush top would z-fight with the roof surface
        self.slab(offset_p(poly, out), z - h, z - 0.02, mat, mat, bottom=True)

    def parapet(self, poly, z, mat, h=1.0, t=0.35):
        if len(poly) > 8 and self.lvl < 2:
            self.slab(offset_p(poly, -t), z, z + 0.25, mat, mat)      # far: a flat rim only
            return
        outer, inner = poly, offset_p(poly, -t)
        n = len(poly)
        for k in range(n):
            self.slab([outer[k], outer[(k + 1) % n], inner[(k + 1) % n], inner[k]], z, z + h, mat, mat)

    def bands(self, poly, z0, z1, every, mat, out=0.4, h=0.35):
        """horizontal ribbon bands around the body every `every` metres (contrasting colour)."""
        grown = offset_p(poly, out)
        z = z0 + every
        while z < z1 - 0.5:
            self.slab(grown, z - h, z, mat, mat, bottom=True)
            z += every

    def fins(self, poly_rect, sides, z0, z1, spacing, mat, w=0.45, out=0.6, margin=0.0):
        """vertical fins / pilasters on the given faces of a rectangular footprint."""
        for side in sides:
            ax, at, sgn, a0, a1 = self.face(side, *poly_rect)
            a0, a1 = a0 + margin, a1 - margin
            n = max(1, int((a1 - a0) / spacing))
            step = (a1 - a0) / n
            for k in range(n + 1):
                a = a0 + k * step
                self.face_box(side, max(a0, a - w / 2), min(a1, a + w / 2), -0.05, out, z0, z1, mat, bottom=True, rect=poly_rect)

    def balconies(self, poly_rect, sides, fh, k0, k1, mat, rail="Trim", depth=1.4, every=1):
        """balcony slabs + railing on street faces, floors k0..k1-1; `every` floors (2 = alternate)."""
        for side in sides:
            ax, at, sgn, a0, a1 = self.face(side, *poly_rect)
            L = a1 - a0
            if L < 6:
                continue
            nb = max(1, int(L / self.rng.uniform(7, 11)))
            w = min(4.5, L / nb * 0.55)
            offs = [a0 + L * (i + 0.5) / nb - w / 2 for i in range(nb)]
            stagger = self.rng.random() < 0.4
            for k in range(k0, k1, every):
                z = k * fh
                for i, a in enumerate(offs):
                    if stagger and (i + k) % 2:
                        continue
                    self.face_box(side, a, a + w, 0.0, depth, z, z + 0.18, mat, bottom=True, rect=poly_rect)
                    self.face_box(side, a, a + w, depth - 0.08, depth, z + 0.18, z + 1.1, rail, rect=poly_rect)

    def balcony_band(self, poly_rect, sides, fh, k0, k1, mat, rail="Trim", depth=1.3, every=1):
        for side in sides:
            ax, at, sgn, a0, a1 = self.face(side, *poly_rect)
            a0, a1 = a0 + 0.8, a1 - 0.8
            if a1 - a0 < 4:
                continue
            for k in range(k0, k1, every):
                z = k * fh
                self.face_box(side, a0, a1, 0.0, depth, z, z + 0.18, mat, bottom=True, rect=poly_rect)
                self.face_box(side, a0, a1, depth - 0.08, depth, z + 0.18, z + 1.05, rail, rect=poly_rect)

    def water_tank(self, cu, cv, z, r=None):
        rng = self.rng
        r = r or rng.uniform(2.0, 3.0)
        leg = 3.0
        if self.lvl >= 2:
            for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                self.box(cu + du * r * 0.6 - .15, cv + dv * r * 0.6 - .15, cu + du * r * 0.6 + .15, cv + dv * r * 0.6 + .15, z, z + leg, "Metal")
        else:
            self.prism(cu, cv, z, z + leg, r * 0.7, 6, "Metal", "Metal")
        self.prism(cu, cv, z + leg, z + leg + 4.2, r, 8, "WoodTank", "WoodTank", bottom=True)
        self.prism(cu, cv, z + leg + 4.2, z + leg + 6.0, r * 1.05, 8, "WoodTank", r_top=0)

    def mech_box(self, u0, v0, u1, v1, z, h=None, mat="Mech"):
        h = h or self.rng.uniform(2.5, 4.5)
        self.box(u0, v0, u1, v1, z, z + h, mat, "Mech")
        if self.lvl >= 2 and self.rng.random() < 0.5:        # louvre strip
            self.box(u0 - 0.1, v0 - 0.1, u1 + 0.1, v1 + 0.1, z + h * 0.35, z + h * 0.65, "TrimDark", "TrimDark", bottom=True)

    def antenna(self, cu, cv, z, h=None):
        h = h or self.rng.uniform(8, 22)
        self.prism(cu, cv, z, z + h, 0.18, 6, "Metal", "Metal", r_top=0.08)
        self.box(cu - .25, cv - .25, cu + .25, cv + .25, z + h, z + h + 0.5, "Billboard1", "Billboard1")
        if self.lvl >= 2:
            for f in (0.45, 0.75):
                self.prism(cu, cv, z + h * f, z + h * f + 0.2, 0.7, 6, "Metal", "Metal")

    def parasol(self, cu, cv, z):
        mat = self.rng.choice(PARASOLS)
        self.prism(cu, cv, z, z + 2.2, 0.05, 5, "Metal", "Metal")
        self.prism(cu, cv, z + 2.1, z + 2.9, 1.4, 8, mat, r_top=0.0, bottom=True)
        # table + chairs read as one chunky puck from above
        self.prism(cu, cv, z + 0.6, z + 0.72, 0.7, 8, "Trim", "Trim")

    def planter(self, u0, v0, u1, v1, z):
        self.box(u0, v0, u1, v1, z, z + 0.6, "WoodTank", "WoodTank")
        self.box(u0 + 0.1, v0 + 0.1, u1 - 0.1, v1 - 0.1, z + 0.6, z + 1.3, "TreesLight" if self.rng.random() < 0.5 else "Trees")

    def garden(self, u0, v0, u1, v1, z, n_parasol=None):
        """roof terrace: lawn, parasols, planters along the edge."""
        rng = self.rng
        if u1 - u0 < 5 or v1 - v0 < 5:
            return
        self.box(u0 + 0.6, v0 + 0.6, u1 - 0.6, v1 - 0.6, z, z + 0.12, "Grass", "Grass")
        n = n_parasol if n_parasol is not None else (rng.randint(2, 5) if self.lvl >= 2 else rng.randint(1, 2))
        for _ in range(n):
            self.parasol(rng.uniform(u0 + 2.2, u1 - 2.2), rng.uniform(v0 + 2.2, v1 - 2.2), z + 0.12)
        if self.lvl >= 2:
            for _ in range(rng.randint(1, 3)):
                a, b = rng.uniform(u0 + 1, u1 - 4), rng.uniform(v0 + 1, v1 - 2)
                self.planter(a, b, min(a + rng.uniform(2, 4), u1 - 1), min(b + 1.0, v1 - 1), z + 0.12)

    def billboard(self, side, z, width=None, height=None, rect=None):
        """rooftop billboard on two posts along a face of the roof footprint."""
        rng = self.rng
        u0, v0, u1, v1 = rect or (self.u0, self.v0, self.u1, self.v1)
        ax, at, sgn, a0, a1 = self.face(side, u0, v0, u1, v1)
        L = a1 - a0
        width = min(width or rng.uniform(8, 16), L - 3)
        if width < 4:
            return
        height = height or width * rng.uniform(0.35, 0.5)
        a = a0 + (L - width) / 2
        mat = rng.choice(BILLBOARDS)
        post_h = rng.uniform(2.5, 4.0)
        inset = 1.2
        for pa in (a + 0.6, a + width - 0.6):
            self.face_box(side, pa - .15, pa + .15, -inset - 0.3, -inset, z, z + post_h + height * 0.6, "Metal", rect=(u0, v0, u1, v1))
        self.face_box(side, a, a + width, -inset - 0.25, -inset + 0.05, z + post_h, z + post_h + height, "TrimDark", bottom=True, rect=(u0, v0, u1, v1))
        self.face_box(side, a + 0.25, a + width - 0.25, -inset + 0.05, -inset + 0.2, z + post_h + 0.25, z + post_h + height - 0.25, mat, bottom=True, rect=(u0, v0, u1, v1))

    def blade_sign(self, side, z=None):
        """vertical neon-style sign hanging off a street face at shop level."""
        rng = self.rng
        ax, at, sgn, a0, a1 = self.face(side)
        if a1 - a0 < 8:
            return
        a = rng.uniform(a0 + 2, a1 - 2)
        z = z or rng.uniform(4.5, 7.0)
        h = rng.uniform(2.5, 4.5)
        self.face_box(side, a - .15, a + .15, 0.0, 1.5, z, z + h, rng.choice(BILLBOARDS), bottom=True)
        self.face_box(side, a - .05, a + .05, 0.0, 1.5, z + h, z + h + 0.1, "Metal", bottom=True)

    def roof_clutter(self, u0, v0, u1, v1, z, tank_p=0.5, mech_p=0.8, antenna_p=0.3):
        rng = self.rng
        w, d = u1 - u0, v1 - v0
        if w < 6 or d < 6:
            return
        if rng.random() < mech_p:
            bw, bd = w * rng.uniform(0.2, 0.4), d * rng.uniform(0.2, 0.4)
            cu, cv = rng.uniform(u0 + bw / 2 + 0.5, u1 - bw / 2 - 0.5), rng.uniform(v0 + bd / 2 + 0.5, v1 - bd / 2 - 0.5)
            self.mech_box(cu - bw / 2, cv - bd / 2, cu + bw / 2, cv + bd / 2, z)
        if rng.random() < tank_p and w > 9 and d > 9:
            self.water_tank(rng.uniform(u0 + 3.5, u1 - 3.5), rng.uniform(v0 + 3.5, v1 - 3.5), z)
        if rng.random() < antenna_p:
            self.antenna(rng.uniform(u0 + 1.5, u1 - 1.5), rng.uniform(v0 + 1.5, v1 - 1.5), z)
        if self.lvl >= 2 and rng.random() < 0.6:            # vents / small boxes
            for _ in range(rng.randint(1, 3)):
                a, b = rng.uniform(u0 + 1, u1 - 2.5), rng.uniform(v0 + 1, v1 - 2.5)
                self.box(a, b, a + rng.uniform(0.8, 2.0), b + rng.uniform(0.8, 1.5), z, z + rng.uniform(0.8, 1.6), "Mech", "Mech")

    # --- crowns -------------------------------------------------------------------------------------------------
    def crown(self, poly, z, mat, kind, trim):
        rng = self.rng
        c = centroid(poly)
        w = min(max(p[0] for p in poly) - min(p[0] for p in poly), max(p[1] for p in poly) - min(p[1] for p in poly))
        roof = rng.choice(CROWN_ROOFS)
        _count("crown:" + kind)
        if kind == "pyramid":
            self.cornice(poly, z, trim, 0.5, 0.8)
            hp = w * rng.uniform(0.45, 0.8)
            self.pyramid(poly, z, z + hp, roof)
            self.prism(c[0], c[1], z + hp - 0.5, z + hp + hp * 0.5, 0.35, 6, "Gold" if roof == "Gold" else "Metal", r_top=0.0)
        elif kind == "stepped":
            p, zz = poly, z
            for i in range(3):
                self.cornice(p, zz, trim, 0.4, 0.6)
                p2 = scale_p(p, 0.78, c)
                step = max(2.5, w * 0.1)
                self.slab(p2, zz, zz + step, mat, roof)
                p, zz = p2, zz + step
            self.prism(c[0], c[1], zz, zz + w * 0.35, w * 0.12, 8, roof, r_top=0.0)
            self.prism(c[0], c[1], zz + w * 0.3, zz + w * 0.55, 0.3, 6, "Metal", r_top=0.0)
        elif kind == "spire":
            self.cornice(poly, z, trim, 0.5, 0.8)
            base = scale_p(poly, 0.7, c)
            hs = w * 0.5
            self.frustum(poly, base, z, z + hs * 0.35, roof, roof)
            self.prism(c[0], c[1], z + hs * 0.35, z + hs * 1.6, w * 0.3, 8, mat, r_top=w * 0.1)
            self.prism(c[0], c[1], z + hs * 1.6, z + hs * 2.4, w * 0.1, 8, roof, r_top=0.0)
            self.prism(c[0], c[1], z + hs * 2.3, z + hs * 3.1, 0.3, 6, "Metal", r_top=0.0)
        elif kind == "lantern":
            self.parapet(poly, z, trim, 1.0)
            inner = scale_p(poly, 0.6, c)
            hl = rng.uniform(6, 10)
            self.slab(inner, z, z + hl, rng.choice(["GlassWhite", "GlassGold", "GlassMint"]), roof)
            self.slab(offset_p(inner, 1.2), z + hl, z + hl + 0.6, trim, trim, bottom=True)
            self.prism(c[0], c[1], z + hl + 0.6, z + hl + 0.6 + w * 0.6, 0.3, 6, "Metal", r_top=0.0)
        elif kind == "mansard":
            self.cornice(poly, z, trim, 0.6, 0.9)
            top = scale_p(poly, 0.7, c)
            hm = min(7.0, w * 0.35)
            self.frustum(poly, top, z, z + hm, roof, "Roof")
            if self.lvl >= 2:
                for _ in range(rng.randint(1, 3)):          # chimneys
                    a, b = rng.uniform(top[0][0] + 1, top[2][0] - 2) if len(top) == 4 else c[0], rng.uniform(top[0][1] + 1, top[2][1] - 2) if len(top) == 4 else c[1]
                    self.box(a, b, a + 1.0, b + 1.0, z + hm, z + hm + 1.8, "BaseRed", "BaseRed")
        elif kind == "dome":
            self.cornice(poly, z, trim, 0.5, 0.8)
            drum = scale_p(poly, 0.8, c)
            self.slab(drum, z, z + 2.5, mat, "Roof")
            r = w * 0.4
            self.sphere(c[0], c[1], z + 2.5, r, r * 0.8, roof)
            self.prism(c[0], c[1], z + 2.5 + r * 0.8 - 0.3, z + 2.5 + r * 0.8 + 3.0, 0.5, 6, "Gold", r_top=0.0)
        elif kind == "tanks":
            self.parapet(poly, z, trim, 0.9)
            n = 2 if self.lvl < 2 else rng.randint(2, 3)
            for i in range(n):
                self.water_tank(c[0] + rng.uniform(-w * 0.25, w * 0.25), c[1] + rng.uniform(-w * 0.25, w * 0.25), z, rng.uniform(1.8, 2.6))
            self.roof_clutter(*self._bbox(poly), z, 0.0, 0.7, 0.4)
        elif kind == "mech":
            self.parapet(poly, z, trim, 1.2)
            inner = scale_p(poly, 0.62, c)
            hm = rng.uniform(4, 8)
            self.slab(inner, z, z + hm, "Mech", "Mech")
            self.slab(offset_p(inner, 0.5), z + hm * 0.3, z + hm - 0.4, "TrimDark", "TrimDark", bottom=True)     # louvre screen
            self.antenna(c[0] + w * 0.2, c[1] + w * 0.1, z + hm)
            if rng.random() < 0.5:
                self.antenna(c[0] - w * 0.2, c[1] - w * 0.15, z + hm, rng.uniform(5, 10))
        elif kind == "fins":
            u0, v0, u1, v1 = self._bbox(poly)
            hf = rng.uniform(4, 9)
            self.fins((u0, v0, u1, v1), "snwe", z - 0.5, z + hf, 3.5 if self.lvl >= 2 else 7.0, trim, 0.5, 0.3)
            self.slab(offset_p(poly, 0.3), z + hf, z + hf + 0.6, trim, trim, bottom=True)
            self.roof_clutter(u0 + 2, v0 + 2, u1 - 2, v1 - 2, z, 0.0, 0.9, 0.5)
        elif kind == "billboard":
            self.parapet(poly, z, trim, 0.9)
            u0, v0, u1, v1 = self._bbox(poly)
            sides = self.street_faces() or ["s"]
            self.billboard(rng.choice(sides), z, rect=(u0, v0, u1, v1))
            self.roof_clutter(u0 + 2, v0 + 2, u1 - 2, v1 - 2, z, 0.4, 0.6, 0.2)
        elif kind == "garden":
            self.parapet(poly, z, trim, 1.1)
            u0, v0, u1, v1 = self._bbox(poly)
            self.garden(u0 + 0.6, v0 + 0.6, u1 - 0.6, v1 - 0.6, z)
            if w > 12:
                self.mech_box(u0 + 1.5, v0 + 1.5, u0 + 1.5 + min(5, w * 0.3), v0 + 1.5 + min(4, w * 0.25), z, 3.0)
        elif kind == "antenna":
            self.parapet(poly, z, trim, 1.0)
            self.antenna(c[0], c[1], z, rng.uniform(20, 45))
            self.roof_clutter(*self._bbox(poly), z, 0.3, 0.8, 0.0)
        elif kind == "helipad":
            self.parapet(poly, z, trim, 1.0)
            r = min(w * 0.4, 9.0)
            self.prism(c[0], c[1], z, z + 1.2, r, 12, "Mech", "TrimDark")
            self.prism(c[0], c[1], z + 1.2, z + 1.3, r * 0.75, 12, "Trim", "Trim")
            self.roof_clutter(*self._bbox(poly), z, 0.0, 0.5, 0.6)
        else:                                                   # flat: parapet + clutter
            self.parapet(poly, z, trim, 0.9)
            self.roof_clutter(*self._bbox(poly), z)

    def _bbox(self, poly):
        return (min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly))

    # --- shared building parts -------------------------------------------------------------------------------------
    def base_storey(self, fh, floors=None):
        """contrasting street-level storey on the full lot (shops / lobby); returns its top z."""
        rng = self.rng
        floors = floors or (2 if rng.random() < 0.35 else 1)
        zb = fh * floors
        mat = rng.choice(BASES)
        self.box(self.u0 - 0.25, self.v0 - 0.25, self.u1 + 0.25, self.v1 + 0.25, 0, zb, mat, "Roof")
        if self.lvl >= 2:
            trim = rng.choice(TRIMS)
            self.box(self.u0 - 0.4, self.v0 - 0.4, self.u1 + 0.4, self.v1 + 0.4, zb - 0.5, zb - 0.02, trim, trim, bottom=True)
            if rng.random() < 0.5:                                # entrance canopy on a street face
                sides = self.street_faces()
                if sides:
                    side = rng.choice(sides)
                    ax, at, sgn, a0, a1 = self.face(side)
                    if a1 - a0 > 10:
                        a = rng.uniform(a0 + 2, a1 - 8)
                        self.face_box(side, a, a + 6, 0.25, 2.8, 3.6, 3.9, trim, bottom=True)
        if rng.random() < 0.4 and math.hypot(self.x, self.y) < 480:
            for side in self.street_faces():
                if rng.random() < 0.6:
                    self.blade_sign(side)
        return zb

    def footprint(self, u0, v0, u1, v1, kinds=("rect", "rect", "chamfer", "rounded")):
        """a shaped footprint inside the given rect; returns (poly, kind)."""
        rng = self.rng
        w, d = u1 - u0, v1 - v0
        k = rng.choice(kinds)
        if k == "chamfer" and min(w, d) > 12:
            return chamfer_p(u0, v0, u1, v1, min(w, d) * rng.uniform(0.12, 0.25)), k
        if k == "rounded" and min(w, d) > 12:
            return rounded_p(u0, v0, u1, v1, min(w, d) * rng.uniform(0.15, 0.4), 4 if self.lvl >= 2 else 3), k
        if k == "ellipse" and min(w, d) > 14:
            return ellipse_p((u0 + u1) / 2, (v0 + v1) / 2, w / 2, d / 2, 20 if self.lvl >= 2 else 12), k
        if k == "octagon" and min(w, d) > 14:
            return regular_p((u0 + u1) / 2, (v0 + v1) / 2, min(w, d) / 2, 8, math.pi / 8), k
        if k == "cross" and min(w, d) > 18:
            return cross_p(u0, v0, u1, v1, w * rng.uniform(0.15, 0.25), d * rng.uniform(0.15, 0.25)), k
        return rect_p(u0, v0, u1, v1), "rect"


# ------------------------------------------------------------------ archetypes
def setback_tower(L, h):
    """masonry wedding cake with 2-4 tiers, cornices, pilasters at the base, a crown."""
    rng = L.rng
    mat = pick(rng, DECO if rng.random() < 0.6 else MASONRY, _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    zb = L.base_storey(fh, 2 if h > 100 else 1)
    u0, v0, u1, v1 = L.u0, L.v0, L.u1, L.v1
    tiers = rng.randint(2, 4) if h > 90 else 2
    fr = [0.45, 0.25, 0.18, 0.12]
    z = zb
    poly = rect_p(u0, v0, u1, v1)
    first = True
    for t in range(tiers):
        zt = h if t == tiers - 1 else snap(z + h * fr[t], fh)
        zt = min(zt, h)
        if zt - z < fh:
            break
        L.slab(poly, z, zt, mat, "Roof")
        if first and L.lvl >= 2 and rng.random() < 0.6:
            L.fins((u0, v0, u1, v1), L.street_faces(), zb, zt - 0.9, rng.uniform(4.5, 7.5), trim if rng.random() < 0.5 else mat, 0.6, 0.45, 0.3)
        L.cornice(poly, zt, trim, 0.5 if first else 0.35, 0.8)
        if t < tiers - 1:
            L.parapet(poly, zt, trim, 0.8)
            if L.lvl >= 2 and rng.random() < 0.4:
                bb = L._bbox(poly)
                L.roof_clutter(bb[0] + 1, bb[1] + 1, bb[2] - 1, bb[3] - 1, zt, 0.3, 0.4, 0.0)
        z = zt
        if z >= h:
            break
        iu = (u1 - u0) * rng.uniform(0.08, 0.16)
        iv = (v1 - v0) * rng.uniform(0.08, 0.16)
        u0, v0, u1, v1 = u0 + iu, v0 + iv, u1 - iu, v1 - iv
        poly = rect_p(u0, v0, u1, v1) if rng.random() < 0.7 else chamfer_p(u0, v0, u1, v1, min(u1 - u0, v1 - v0) * 0.15)
        first = False
    kind = rng.choice(["pyramid", "stepped", "spire", "lantern", "mansard", "dome", "tanks", "fins"] if h > 90 else
                      ["mansard", "tanks", "garden", "stepped", "pyramid", "billboard", "dome"])
    L.crown(poly, z, mat, kind, trim)
    _last_wall[0] = mat
    _count("setback_tower")


def podium_tower(L, h, glassy=True):
    """podium on the full lot + a shaft set back on it (rect / chamfer / rounded / ellipse / octagon)."""
    rng = L.rng
    shaft = pick(rng, GLASS if glassy else OFFICE, _last_wall[0])
    pmat = rng.choice(MASONRY + ["Marble", "Granite", "BaseGreen", "BaseRed"])
    fh = FLOOR[shaft]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    pod_h = snap(rng.uniform(12, 24), FLOOR.get(pmat, fh))
    L.box(L.u0, L.v0, L.u1, L.v1, 0, pod_h, pmat, "Roof")
    L.cornice(rect_p(L.u0, L.v0, L.u1, L.v1), pod_h, trim, 0.5, 0.7)
    if L.lvl >= 2 and pmat in FLOOR and rng.random() < 0.5:
        L.fins((L.u0, L.v0, L.u1, L.v1), L.street_faces(), 0, pod_h - 0.8, rng.uniform(4, 6), trim, 0.5, 0.4, 0.5)
    # shaft placement: pulled towards one street face so the podium roof becomes a terrace on the other side
    mu, mv = min(3.0, L.w * 0.12), min(3.0, L.d * 0.12)
    sw, sd = L.w - 2 * mu, L.d - 2 * mv
    if L.d > 30 and rng.random() < 0.6:
        sd = max(14.0, L.d * rng.uniform(0.5, 0.7))
    if L.w > 28 and rng.random() < 0.4:
        sw = max(14.0, L.w * rng.uniform(0.55, 0.75))
    su0 = L.u0 + mu if rng.random() < 0.5 else L.u1 - mu - sw
    sv0 = L.v0 + mv if rng.random() < 0.5 else L.v1 - mv - sd
    poly, kind = L.footprint(su0, sv0, su0 + sw, sv0 + sd, ("rect", "rect", "chamfer", "rounded", "ellipse", "octagon", "cross"))
    L.slab(poly, pod_h, h, shaft, "Roof")
    L.parapet(rect_p(L.u0, L.v0, L.u1, L.v1), pod_h, trim, 0.9)
    # podium roof terrace / clutter in the free strip
    free_v = (L.v0 + 0.8, sv0 - 0.8) if sv0 - L.v0 > 7 else ((sv0 + sd + 0.8, L.v1 - 0.8) if L.v1 - (sv0 + sd) > 7 else None)
    if free_v:
        if rng.random() < 0.6:
            L.garden(L.u0 + 0.8, free_v[0], L.u1 - 0.8, free_v[1], pod_h)
        else:
            L.roof_clutter(L.u0 + 0.8, free_v[0], L.u1 - 0.8, free_v[1], pod_h, 0.5, 0.8, 0.2)
    # shaft articulation
    r = rng.random()
    if r < 0.35:
        L.bands(poly, pod_h, h, fh * rng.choice([2, 3, 4]), trim, 0.4, 0.4)
    elif r < 0.6 and kind == "rect":
        L.fins((su0, sv0, su0 + sw, sv0 + sd), "snwe" if L.lvl >= 2 else L.street_faces(), pod_h, h - 0.3,
               rng.uniform(3.5, 6.0) if L.lvl >= 2 else 8.0, trim, 0.4, 0.5, 0.2)
    elif r < 0.75 and kind == "rect":
        if L.lvl >= 2:
            L.balconies((su0, sv0, su0 + sw, sv0 + sd), L.street_faces(), fh, int(pod_h / fh) + 1, int(h / fh) - 1, trim, "Trim", 1.3, 1)
        else:
            L.balcony_band((su0, sv0, su0 + sw, sv0 + sd), L.street_faces()[:1], fh, int(pod_h / fh) + 1, int(h / fh) - 1, trim, "Trim", 1.3, 2)
    kind_c = rng.choice(["mech", "fins", "lantern", "garden", "helipad", "antenna", "flat", "mech", "stepped"])
    if kind != "rect" and kind_c in ("fins",):
        kind_c = "mech"
    L.crown(poly, h, shaft, kind_c, trim)
    _last_wall[0] = shaft
    _count("podium_tower:" + kind)


def ribbon_tower(L, h):
    rng = L.rng
    mat = pick(rng, RIBBON + ["GlassWhite", "Charcoal"], _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    band = rng.choice(["Trim", "TrimDark", "Copper", "Gold", "BaseRed", "BaseBlue", "Marble"])
    zb = L.base_storey(fh, 1)
    poly, kind = L.footprint(L.u0, L.v0, L.u1, L.v1, ("rect", "rounded", "chamfer", "rect"))
    L.slab(poly, zb, h, mat, "Roof")
    every = fh * (rng.choice([1, 2]) if L.lvl >= 2 else rng.choice([2, 3]))
    L.bands(poly, zb, h, every, band, rng.uniform(0.35, 0.6), 0.45 if every > fh else 0.35)
    L.crown(poly, h, mat, rng.choice(["mech", "garden", "flat", "helipad", "lantern", "billboard"]), band)
    _last_wall[0] = mat
    _count("ribbon_tower")


def fin_tower(L, h):
    rng = L.rng
    mat = pick(rng, GLASS, _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(["Trim", "Trim", "TrimDark", "Gold", "Copper", "Marble"])
    zb = L.base_storey(fh, 2)
    inset = 0.4
    u0, v0, u1, v1 = L.u0 + inset, L.v0 + inset, L.u1 - inset, L.v1 - inset
    L.box(u0, v0, u1, v1, zb, h, mat, "Roof")
    sides = "snwe" if L.lvl >= 2 else L.street_faces()
    spacing = rng.uniform(2.8, 5.0) if L.lvl >= 2 else 8.0
    top = h + rng.uniform(3, 7)
    L.fins((u0, v0, u1, v1), sides, zb, top, spacing, trim, 0.4, 0.7, 0.3)
    L.slab(rect_p(u0 - 0.7, v0 - 0.7, u1 + 0.7, v1 + 0.7), top, top + 0.6, trim, trim, bottom=True)
    L.roof_clutter(u0 + 2, v0 + 2, u1 - 2, v1 - 2, h, 0.0, 0.9, 0.5)
    _last_wall[0] = mat
    _count("fin_tower")


def twin_slabs(L, h):
    """two slabs of different heights on a shared podium, joined by a sky bridge."""
    rng = L.rng
    m1 = pick(rng, GLASS + OFFICE, _last_wall[0])
    m2 = pick(rng, GLASS + OFFICE, m1)
    fh = FLOOR[m1]
    h1 = snap(h, fh)
    h2 = snap(h * rng.uniform(0.55, 0.85), FLOOR[m2])
    trim = rng.choice(TRIMS)
    pod_h = snap(rng.uniform(10, 18), fh)
    pmat = rng.choice(MASONRY)
    L.box(L.u0, L.v0, L.u1, L.v1, 0, pod_h, pmat, "Roof")
    L.cornice(rect_p(L.u0, L.v0, L.u1, L.v1), pod_h, trim, 0.5, 0.7)
    L.parapet(rect_p(L.u0, L.v0, L.u1, L.v1), pod_h, trim, 0.9)
    gap = rng.uniform(5, 8)
    along_u = L.w >= L.d
    if along_u:
        w1 = (L.w - gap - 3) * rng.uniform(0.45, 0.55)
        a0, a1 = L.u0 + 1.5, L.u0 + 1.5 + w1
        b0, b1 = a1 + gap, L.u1 - 1.5
        r1 = (a0, L.v0 + 1.5, a1, L.v1 - 1.5)
        r2 = (b0, L.v0 + 1.5, b1, L.v1 - 1.5)
    else:
        d1 = (L.d - gap - 3) * rng.uniform(0.45, 0.55)
        a0, a1 = L.v0 + 1.5, L.v0 + 1.5 + d1
        b0, b1 = a1 + gap, L.v1 - 1.5
        r1 = (L.u0 + 1.5, a0, L.u1 - 1.5, a1)
        r2 = (L.u0 + 1.5, b0, L.u1 - 1.5, b1)
    L.box(*r1, pod_h, h1, m1, "Roof")
    L.box(*r2, pod_h, h2, m2, "Roof")
    if L.lvl >= 2:
        L.bands(rect_p(*r1), pod_h, h1, fh * 4, trim, 0.3, 0.35)
    # sky bridges
    nb = 1 if L.lvl < 2 else rng.randint(1, 2)
    for i in range(nb):
        zb = snap(pod_h + (h2 - pod_h) * rng.uniform(0.35, 0.85), fh)
        if along_u:
            L.box(a1 - 0.2, L.cv - 2.5, b0 + 0.2, L.cv + 2.5, zb, zb + fh, "GlassWhite", "Mech", bottom=True)
        else:
            L.box(L.cu - 2.5, a1 - 0.2, L.cu + 2.5, b0 + 0.2, zb, zb + fh, "GlassWhite", "Mech", bottom=True)
    L.crown(rect_p(*r1), h1, m1, rng.choice(["mech", "fins", "flat", "antenna"]), trim)
    L.crown(rect_p(*r2), h2, m2, rng.choice(["garden", "flat", "helipad", "mech"]), trim)
    _last_wall[0] = m1
    _count("twin_slabs")


def terrace_tower(L, h):
    """ziggurat: the street side steps back every few floors, every terrace gets a garden."""
    rng = L.rng
    mat = pick(rng, MASONRY, _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    zb = L.base_storey(fh, 1)
    sides = L.street_faces() or ["s"]
    side = rng.choice(sides)
    u0, v0, u1, v1 = L.u0, L.v0, L.u1, L.v1
    steps = rng.randint(3, 5) if h > 60 else 2
    z = zb
    per = snap((h - zb) / steps, fh)
    step_d = min(5.0, (L.d if side in "sn" else L.w) * 0.14)
    for i in range(steps):
        zt = h if i == steps - 1 else min(h, z + per)
        if zt <= z:
            break
        L.box(u0, v0, u1, v1, z, zt, mat, "Roof")
        L.cornice(rect_p(u0, v0, u1, v1), zt, trim, 0.35, 0.5)
        if L.lvl >= 2 and i == 0:
            L.balconies((u0, v0, u1, v1), [s for s in sides if s != side], fh, int(zb / fh) + 1, int(zt / fh), trim, "Trim", 1.2, 2)
        if i < steps - 1:
            # terrace strip on the stepping side
            if side == "s":
                L.garden(u0, v0, u1, v0 + step_d, zt, 1 if L.lvl < 2 else None); L.parapet(rect_p(u0, v0, u1, v1), zt, trim, 0.9); v0 += step_d
            elif side == "n":
                L.garden(u0, v1 - step_d, u1, v1, zt, 1 if L.lvl < 2 else None); L.parapet(rect_p(u0, v0, u1, v1), zt, trim, 0.9); v1 -= step_d
            elif side == "w":
                L.garden(u0, v0, u0 + step_d, v1, zt, 1 if L.lvl < 2 else None); L.parapet(rect_p(u0, v0, u1, v1), zt, trim, 0.9); u0 += step_d
            else:
                L.garden(u1 - step_d, v0, u1, v1, zt, 1 if L.lvl < 2 else None); L.parapet(rect_p(u0, v0, u1, v1), zt, trim, 0.9); u1 -= step_d
        z = zt
    L.crown(rect_p(u0, v0, u1, v1), h, mat, rng.choice(["garden", "tanks", "mech", "flat", "billboard", "lantern"]), trim)
    _last_wall[0] = mat
    _count("terrace_tower")


def slab_office(L, h):
    """international-style slab on piloti: recessed glass lobby behind columns, bands or fins, mech roof."""
    rng = L.rng
    mat = pick(rng, OFFICE + GLASS, _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    zb = fh * 2
    rec = 2.2
    L.box(L.u0 + rec, L.v0 + rec, L.u1 - rec, L.v1 - rec, 0, zb, rng.choice(["GlassBlack", "GlassWhite", "Granite", "BaseGreen"]), "Roof")
    col = rng.choice(["Trim", "TrimDark", "Marble", "Granite"])
    ncu, ncv = max(2, int(L.w / 7)), max(2, int(L.d / 7))
    for i in range(ncu + 1):
        for j in range(ncv + 1):
            if 0 < i < ncu and 0 < j < ncv:
                continue                                        # columns only along the perimeter
            if L.lvl < 2 and (i + j) % 2:
                continue
            cu, cv = L.u0 + 0.6 + (L.w - 1.2) * i / ncu, L.v0 + 0.6 + (L.d - 1.2) * j / ncv
            L.prism(cu, cv, 0, zb, 0.45, 8 if L.lvl >= 2 else 5, col, col)
    poly, kind = L.footprint(L.u0, L.v0, L.u1, L.v1, ("rect", "rect", "chamfer"))
    L.slab(poly, zb, h, mat, "Roof")
    L.slab(offset_p(poly, 0.3), zb - 0.6, zb, trim, trim, bottom=True)
    r = rng.random()
    if r < 0.4:
        L.bands(poly, zb, h, fh * rng.choice([3, 4, 5]), trim, 0.35, 0.4)
    elif r < 0.7 and kind == "rect":
        L.fins((L.u0, L.v0, L.u1, L.v1), "snwe" if L.lvl >= 2 else L.street_faces(), zb, h, rng.uniform(4, 7) if L.lvl >= 2 else 9.0, trim, 0.35, 0.45, 0.3)
    L.crown(poly, h, mat, rng.choice(["mech", "mech", "fins", "helipad", "antenna", "billboard", "flat", "garden"]), trim)
    _last_wall[0] = mat
    _count("slab_office")


def pencil_tower(L, h):
    rng = L.rng
    mat = pick(rng, ["GlassWhite", "GlassBlack", "GlassGold", "Ivory", "Charcoal", "GlassSteel", "GlassCobalt"], _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(["Trim", "Gold", "TrimDark", "Marble"])
    pod_h = snap(18, fh)
    pmat = rng.choice(["Marble", "Granite", "Ivory", "Limestone"])
    L.box(L.u0, L.v0, L.u1, L.v1, 0, pod_h, pmat, "Roof")
    L.cornice(rect_p(L.u0, L.v0, L.u1, L.v1), pod_h, trim, 0.5, 0.8)
    L.parapet(rect_p(L.u0, L.v0, L.u1, L.v1), pod_h, trim, 1.0)
    hw = min(13.0, L.w / 2 - 1.5)
    hd = min(13.0, L.d / 2 - 1.5)
    u0, v0, u1, v1 = L.cu - hw, L.cv - hd, L.cu + hw, L.cv + hd
    z = pod_h
    notches = rng.randint(2, 4)
    for i in range(notches):
        zt = h if i == notches - 1 else snap(pod_h + (h - pod_h) * (i + 1) / notches, fh)
        L.box(u0, v0, u1, v1, z, zt, mat, "Roof")
        L.bands(rect_p(u0, v0, u1, v1), z, zt, fh * (3 if L.lvl >= 2 else 6), trim, 0.3, 0.35)
        if i < notches - 1:
            L.parapet(rect_p(u0, v0, u1, v1), zt, trim, 0.9)
            side = rng.choice("snwe")
            n = 1.6
            if side == "s": v0 += n
            elif side == "n": v1 -= n
            elif side == "w": u0 += n
            else: u1 -= n
        z = zt
    L.garden(L.u0 + 1, L.v0 + 1, L.u1 - 1, L.v1 - 1, pod_h, 2)
    L.crown(rect_p(u0, v0, u1, v1), h, mat, rng.choice(["fins", "lantern", "spire", "antenna"]), trim)
    _last_wall[0] = mat
    _count("pencil_tower")


def prism_tower(L, h):
    """round / octagonal / elliptic shaft rising straight from a low base."""
    rng = L.rng
    mat = pick(rng, GLASS + ["Ivory", "Cream", "Teal", "Tangerine", "Cobalt"], _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    zb = L.base_storey(fh, 1)
    poly, kind = L.footprint(L.u0 + 0.5, L.v0 + 0.5, L.u1 - 0.5, L.v1 - 0.5, ("ellipse", "rounded", "octagon", "chamfer"))
    L.slab(poly, zb, h, mat, "Roof")
    if rng.random() < 0.5:
        L.bands(poly, zb, h, fh * (2 if L.lvl >= 2 else 4), trim, 0.4, 0.4)
    L.crown(poly, h, mat, rng.choice(["dome", "mech", "lantern", "garden", "helipad", "spire", "flat"]), trim)
    _last_wall[0] = mat
    _count("prism_tower:" + kind)


# ------------------------------------------------------------------ mid-rise
def apt_classic(L, h):
    rng = L.rng
    mat = pick(rng, MASONRY, _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    zb = L.base_storey(fh, 1)
    u0, v0, u1, v1 = L.u0, L.v0, L.u1, L.v1
    L.box(u0, v0, u1, v1, zb, h, mat, "Roof")
    L.cornice(rect_p(u0, v0, u1, v1), h, trim, 0.55, 0.9)
    nf = int(h / fh)
    sides = L.street_faces()
    r = rng.random()
    if L.lvl >= 2:
        if r < 0.5:
            L.balconies((u0, v0, u1, v1), sides, fh, int(zb / fh) + 1, nf, rng.choice([trim, "Trim", "TrimDark"]), "Trim", 1.4, 1)
        elif r < 0.7:
            L.balcony_band((u0, v0, u1, v1), sides[:1], fh, int(zb / fh) + 1, nf, trim, "TrimDark", 1.3, 1)
        elif r < 0.85:
            L.fins((u0, v0, u1, v1), sides, zb, h - 0.9, rng.uniform(4, 6.5), mat if rng.random() < 0.5 else trim, 0.5, 0.35, 0.4)
    else:
        if r < 0.45:
            L.balcony_band((u0, v0, u1, v1), sides[:1], fh, int(zb / fh) + 1, nf, trim, "TrimDark", 1.3, 2)
        elif r < 0.7:
            L.bands(rect_p(u0, v0, u1, v1), zb, h, fh * 3, trim, 0.3, 0.3)
        elif r < 0.9:
            L.fins((u0, v0, u1, v1), sides[:1], zb, h - 0.9, 7.0, trim, 0.5, 0.35, 0.4)
    # roof
    kind = rng.choice(["tanks", "garden", "flat", "flat", "billboard", "mansard", "mech"] + (["pyramid"] if min(L.w, L.d) < 20 else []))
    if kind == "mansard":
        L.crown(rect_p(u0, v0, u1, v1), h, mat, "mansard", trim)
    else:
        L.crown(rect_p(u0, v0, u1, v1), h, mat, kind, trim)
    _last_wall[0] = mat
    _count("apt_classic")


def apt_courtyard(L, h):
    rng = L.rng
    mat = pick(rng, MASONRY, _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    zb = L.base_storey(fh, 1)
    # court opens towards a non-street side if any, else the shorter face
    non = [s for s in "snwe" if not L.street.get(s)]
    side = rng.choice(non) if non else rng.choice(["n", "s"])
    if side in "ns":
        wing, depth = max(6.0, L.w * 0.3), max(6.0, L.d * rng.uniform(0.4, 0.6))
    else:
        wing, depth = max(6.0, L.d * 0.3), max(6.0, L.w * rng.uniform(0.4, 0.6))
    poly = ushape_p(L.u0, L.v0, L.u1, L.v1, side, wing, depth)
    L.slab(poly, zb, h, mat, "Roof")
    L.cornice(poly, h, trim, 0.5, 0.9)
    L.parapet(poly, h, trim, 0.9)
    nf = int(h / fh)
    if L.lvl >= 2:
        L.balconies((L.u0, L.v0, L.u1, L.v1), L.street_faces(), fh, int(zb / fh) + 1, nf, trim, "Trim", 1.3, rng.choice([1, 2]))
    # courtyard floor: garden on the base storey roof; tanks / boxes on one wing's roof
    if side == "n":
        L.garden(L.u0 + wing, L.v1 - depth, L.u1 - wing, L.v1, zb, 1)
        wing_rect = (L.u0 + 1, L.v0 + 1, L.u0 + wing - 1, L.v1 - 1)
    elif side == "s":
        L.garden(L.u0 + wing, L.v0, L.u1 - wing, L.v0 + depth, zb, 1)
        wing_rect = (L.u1 - wing + 1, L.v0 + 1, L.u1 - 1, L.v1 - 1)
    elif side == "e":
        L.garden(L.u1 - depth, L.v0 + wing, L.u1, L.v1 - wing, zb, 1)
        wing_rect = (L.u0 + 1, L.v0 + 1, L.u1 - 1, L.v0 + wing - 1)
    else:
        L.garden(L.u0, L.v0 + wing, L.u0 + depth, L.v1 - wing, zb, 1)
        wing_rect = (L.u0 + 1, L.v1 - wing + 1, L.u1 - 1, L.v1 - 1)
    L.roof_clutter(*wing_rect, h, 0.7, 0.5, 0.3)
    _last_wall[0] = mat
    _count("apt_courtyard")


def apt_loft(L, h):
    """cast-iron loft: wide ribbon windows between heavy pilasters, big cornice, tank cluster."""
    rng = L.rng
    mat = pick(rng, RIBBON + ["Terracotta", "Sandstone", "Olive", "Plum"], _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(["Trim", "TrimDark", "Copper", "BaseGreen", "BaseRed"])
    zb = L.base_storey(fh, 1)
    L.box(L.u0, L.v0, L.u1, L.v1, zb, h, mat, "Roof")
    sides = L.street_faces()
    L.fins((L.u0, L.v0, L.u1, L.v1), sides if L.lvl >= 2 else sides[:1], zb, h, rng.uniform(4.5, 7.0) if L.lvl >= 2 else 9.0, trim, 0.7, 0.4, 0.2)
    L.cornice(rect_p(L.u0, L.v0, L.u1, L.v1), h, trim, 0.9, 1.2)
    if L.lvl >= 2:
        L.cornice(rect_p(L.u0, L.v0, L.u1, L.v1), h - 1.2, trim, 0.4, 0.3)
    L.crown(rect_p(L.u0, L.v0, L.u1, L.v1), h, mat, rng.choice(["tanks", "tanks", "garden", "billboard", "flat"]), trim)
    _last_wall[0] = mat
    _count("apt_loft")


def apt_penthouse(L, h):
    """masonry block topped by a set-back glass penthouse with a roof garden."""
    rng = L.rng
    mat = pick(rng, MASONRY, _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(TRIMS)
    zb = L.base_storey(fh, 1)
    hb = snap(h * rng.uniform(0.7, 0.85), fh)
    L.box(L.u0, L.v0, L.u1, L.v1, zb, hb, mat, "Roof")
    L.cornice(rect_p(L.u0, L.v0, L.u1, L.v1), hb, trim, 0.5, 0.8)
    L.parapet(rect_p(L.u0, L.v0, L.u1, L.v1), hb, trim, 1.0)
    i = rng.uniform(3.0, 5.0)
    pu0, pv0, pu1, pv1 = L.u0 + i, L.v0 + i, L.u1 - i, L.v1 - i
    if rng.random() < 0.5:                                      # pulled to the back
        pv0, pv1 = (L.v0 + 1.5, L.v1 - 2 * i) if L.street.get("n") else (L.v0 + 2 * i, L.v1 - 1.5)
    if pu1 - pu0 > 6 and pv1 - pv0 > 6:
        pm = rng.choice(["GlassWhite", "GlassMint", "GlassGold", "Charcoal"])
        L.box(pu0, pv0, pu1, pv1, hb, h, pm, "Roof")
        L.slab(rect_p(pu0 - 0.8, pv0 - 0.8, pu1 + 0.8, pv1 + 0.8), h, h + 0.5, trim, trim, bottom=True)
        if L.lvl >= 2:
            L.balcony_band((pu0, pv0, pu1, pv1), L.street_faces()[:1], fh, int(hb / fh) + 1, int(h / fh), trim, "Trim", 1.2, 1)
        # garden in the leftover strips
        if pv0 - L.v0 > 5:
            L.garden(L.u0 + 0.8, L.v0 + 0.8, L.u1 - 0.8, pv0 - 0.8, hb)
        elif L.v1 - pv1 > 5:
            L.garden(L.u0 + 0.8, pv1 + 0.8, L.u1 - 0.8, L.v1 - 0.8, hb)
        else:
            L.roof_clutter(L.u0 + 1, L.v0 + 1, pu0 - 1, L.v1 - 1, hb, 0.6, 0.3, 0.2)
        L.roof_clutter(pu0 + 1, pv0 + 1, pu1 - 1, pv1 - 1, h, 0.0, 0.5, 0.3)
    else:
        L.crown(rect_p(L.u0, L.v0, L.u1, L.v1), hb, mat, "garden", trim)
    if L.lvl >= 2 and rng.random() < 0.6:
        L.balconies((L.u0, L.v0, L.u1, L.v1), L.street_faces(), fh, int(zb / fh) + 1, int(hb / fh), trim, "Trim", 1.3, rng.choice([1, 2]))
    elif rng.random() < 0.5:
        L.balcony_band((L.u0, L.v0, L.u1, L.v1), L.street_faces()[:1], fh, int(zb / fh) + 1, int(hb / fh), trim, "Trim", 1.2, 2)
    _last_wall[0] = mat
    _count("apt_penthouse")


def apt_mansard(L, h):
    rng = L.rng
    mat = pick(rng, ["Cream", "Peach", "Butter", "Powder", "Rose", "Sandstone", "Lavender", "Mint", "Jade", "Cobalt", "Coral"], _last_wall[0])
    fh = FLOOR[mat]
    h = snap(h, fh)
    trim = rng.choice(["Trim", "Marble", "TrimDark"])
    zb = L.base_storey(fh, 1)
    L.box(L.u0, L.v0, L.u1, L.v1, zb, h, mat, "Roof")
    L.bands(rect_p(L.u0, L.v0, L.u1, L.v1), zb, h, fh * (2 if L.lvl >= 2 else 3), trim, 0.25, 0.25)
    if L.lvl >= 2 and rng.random() < 0.5:
        L.balconies((L.u0, L.v0, L.u1, L.v1), L.street_faces(), fh, int(zb / fh) + 1, int(h / fh), trim, "TrimDark", 1.1, 2)
    elif rng.random() < 0.5:
        L.balcony_band((L.u0, L.v0, L.u1, L.v1), L.street_faces()[:1], fh, int(zb / fh) + 1, int(h / fh), trim, "TrimDark", 1.1, 2)
    L.crown(rect_p(L.u0, L.v0, L.u1, L.v1), h, mat, "mansard", trim)
    _last_wall[0] = mat
    _count("apt_mansard")


# ------------------------------------------------------------------ dispatch
def _seed(x, y):
    return ((int(round(x * 4)) * 73856093) ^ (int(round(y * 4)) * 19349663) ^ 0x5BD1E995) & 0xFFFFFFFF


def build_lot(m, F, u0, v0, u1, v1, h, style, x, y):
    """replace build_city's plain lot with a varied, detailed building (same footprint, same height class)."""
    rng = random.Random(_seed(x, y))
    d = math.hypot(x, y)
    lvl = 2 if d < FULL else 1
    W, D, s = _blk["W"], _blk["D"], _blk["s"]
    split = (v1 - v0) < 40
    street = {"s": abs(v0 - s) < 0.3, "n": D is None or abs(v1 - (D - s)) < 0.3,
              "w": abs(u0 - s) < 0.3, "e": W is not None and abs(u1 - (W - s)) < 0.3}
    if split and street["s"] and street["n"]:
        street["n"] = False
    L = Lot(m, F, u0, v0, u1, v1, x, y, rng, lvl, street)
    w, dd = u1 - u0, v1 - v0
    small = min(w, dd) < 16
    _dispatch(L, h, style, rng, w, dd, small)
    _count("family:" + FAMILY.get(_last_wall[0], "flat"))
    _count("slot:" + str(_last_wall[0]))


def _dispatch(L, h, style, rng, w, dd, small):
    if style == "pencil":
        pencil_tower(L, h)
    elif style == "deco":
        setback_tower(L, h)
    elif style == "glass":
        r = rng.random()
        if small:
            (fin_tower if r < 0.5 else ribbon_tower)(L, h)
        elif r < 0.3:
            podium_tower(L, h, True)
        elif r < 0.45:
            prism_tower(L, h)
        elif r < 0.6:
            ribbon_tower(L, h)
        elif r < 0.75:
            fin_tower(L, h)
        elif r < 0.88 and w > 34:
            twin_slabs(L, h)
        else:
            setback_tower(L, h) if r < 0.94 else podium_tower(L, h, True)
    elif style == "slab":
        r = rng.random()
        if r < 0.35:
            slab_office(L, h)
        elif r < 0.6:
            terrace_tower(L, h)
        elif r < 0.8:
            podium_tower(L, h, False)
        else:
            setback_tower(L, h)
    else:                                                       # apartment 30-95 m
        r = rng.random()
        if r < 0.3:
            apt_classic(L, h)
        elif r < 0.45 and w > 26 and dd > 30:
            apt_courtyard(L, h)
        elif r < 0.6:
            apt_loft(L, h)
        elif r < 0.75:
            apt_penthouse(L, h)
        elif r < 0.85:
            apt_mansard(L, h)
        elif r < 0.93:
            terrace_tower(L, h)
        else:
            apt_classic(L, h)


# ------------------------------------------------------------------ transition ring (RADIUS..RING): recolour + simple crowns
def ring_lot(m_real, scratch, x, y, crown=True):
    """copy build_city's plain building from `scratch` into the tile with its slots recoloured (hash by position):
    glass -> glass family, masonry -> masonry family, roof colour varied, low Concrete-only groups (mech boxes) -> Mech.
    30 % of lots get a parapet or a stepped top (<= 40 tris) on their highest major roof plane."""
    rng = random.Random(_seed(x, y) ^ 0x9E3779B9)
    roof = rng.choice(ROOFS)
    remap, last = {}, None
    for mat in sorted(scratch.groups):
        if mat in PLAIN_GLASS:
            new = pick(rng, GLASS, last)
        elif mat in PLAIN_MASONRY:
            zs = scratch.groups[mat][0][2::3]
            if mat == "Concrete" and zs and max(zs) - min(zs) < 6 * CM:
                new = "Mech"
            else:
                new = pick(rng, MASONRY, last)
        elif mat == "Roof":
            new = roof
        else:
            new = mat
        if new in FAMILY:
            if last is None:
                _count("family:" + FAMILY[new])
                _count("slot:" + new)
            last = new
        remap[mat] = new
    for mat, (P, N, U, I) in scratch.groups.items():
        new = remap[mat]
        P2, N2, U2, I2 = m_real._g(new)
        base = len(P2) // 3
        P2.extend(P)
        N2.extend(N)
        U2.extend(U)
        I2.extend(i + base for i in I)
        m_real._sync(new)
    _count("ring_lot")
    if crown and rng.random() < 0.3:
        _ring_crown(m_real, scratch, rng, remap, roof)


def _ring_crown(m, scratch, rng, remap, roof):
    g = scratch.groups.get("Roof")
    if not g:
        return
    P, N, U, I = g
    levels = {}                                     # roof z -> world bbox (m) of the upward faces at that height
    for t in range(0, len(I), 3):
        ids = I[t:t + 3]
        if N[ids[0] * 3 + 2] < 0.99:
            continue
        z = round(P[ids[0] * 3 + 2] / CM, 2)
        bb = levels.setdefault(z, [1e9, 1e9, -1e9, -1e9])
        for k in ids:
            xx, yy = P[k * 3] / CM, P[k * 3 + 1] / CM
            bb[0], bb[1], bb[2], bb[3] = min(bb[0], xx), min(bb[1], yy), max(bb[2], xx), max(bb[3], yy)
    if not levels:
        return
    areas = {z: (b[2] - b[0]) * (b[3] - b[1]) for z, b in levels.items()}
    amax = max(areas.values())
    cands = [z for z, a in areas.items() if a >= 0.3 * amax and a >= 40]       # the top tier, not a mech box
    if not cands:
        return
    z = max(cands)
    x0, y0, x1, y1 = levels[z]
    above = any(p > (z + 0.05) * CM for grp in scratch.groups.values() for p in grp[0][2::3])
    trim = rng.choice(TRIMS)
    if above or rng.random() < 0.5:                 # parapet ring (40 tris)
        t = 0.35
        for a, b, c, d in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)):
            m.box(a * CM, b * CM, z * CM, c * CM, d * CM, (z + 1.0) * CM, trim)
        _count("ring_crown:parapet")
    else:                                           # two stepped slabs in the body colour (20 tris)
        body = next((remap[k] for k in PLAIN_MASONRY + PLAIN_GLASS if k in remap and remap[k] != "Mech"), trim)
        w, d = x1 - x0, y1 - y0
        for i, f in enumerate((0.1, 0.22)):
            m.box((x0 + w * f) * CM, (y0 + d * f) * CM, (z + 2.5 * i) * CM, (x1 - w * f) * CM, (y1 - d * f) * CM, (z + 2.5 * (i + 1)) * CM, body, roof)
        _count("ring_crown:stepped")
