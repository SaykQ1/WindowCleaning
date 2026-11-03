"""Rope rig pack for the roof rail / trolley hooks / bosun chair, standard library + meshkit only.
python Tools/city/build_rig.py -> out/SM_RailStraight.glb, SM_RailCorner.glb, SM_TrolleyHook.glb, SM_BosunChair.glb
(+ all four in manifest.json "props"). Same teal / orange / cream language as SM_GondolaBody; slots come from
palette_gondola.json (plus Metal, CarTire, CarTrim, WaterBlue, ...).

Local frames (cm, Z up, +X towards the facade):
  SM_RailStraight  100 cm track segment along +Y, origin on the rail centreline at the segment start, z 0 = centreline.
                   Profile: dark top/bottom flanges x -8..8 (z +-5..8), teal web, orange mounting fin out to x -20
                   (z -2..2). Extents: +X 8, -X 20, z -8..8. Flat ends.
  SM_RailCorner    quarter arc of the same profile, radius 40 about the origin, from (40, 0) heading +Y to (0, 40)
                   heading -X; the facade side (+X of the profile) faces the arc centre. 10 segments.
  SM_TrolleyHook   bogie riding on top of the rail (orange wheels on the top flange, teal side plate on the -X side,
                   tongue under the rail), swivel + hex nut, chunky orange carabiner with cream gate, dark thimble.
                   Rope exit point = local (0, 0, -40). Nothing beyond x +8, nothing above z +20.
                   "HookColor" slot (tintable per player): top cap z 18..20 and the stripe on the -X face.
                   "HookPlate" slot: 12 x 8 cm plate facing -X at x = -17 (y -6..6, z -12..-4) for a text render.
  SM_BosunChair    rope grab (teal, dark cam lever) hanging from (0, 0, 0), steel link ring, cream straps through an
                   orange spreader bar (z -36) down to the seat board at z -60 (45 x 25, wood with orange edges), a
                   bucket on a hook on the +Y side, a squeegee in a holster on the -Y side. Within x -30..30, y -35..35.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
TEAL, ORANGE, CREAM, DARK = "GondolaTeal", "GondolaOrange", "GondolaCream", "GondolaDark"
STEEL, RUBBER, WATER, YELLOW = "Metal", "CarTire", "WaterBlue", "HazardYellow"
HOOK_COLOR, HOOK_PLATE, WOOD = "HookColor", "HookPlate", "SeatWood"


def _p3(axis, u, v, a):
    return {"x": (a, u, v), "y": (u, a, v), "z": (u, v, a)}[axis]


def circle(cu, cv, r, n):
    return [(cu + r * math.cos(2 * math.pi * k / n), cv + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


class Builder:
    """mk.Mesh plus the AABB of every placed part (for the clearance self-checks)."""

    def __init__(self):
        self.m = mk.Mesh()
        self.parts = []

    def rec(self, label, pts):
        xs, ys, zs = zip(*pts)
        self.parts.append((label, (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))))

    def tri_out(self, mat, a, b, c, hint):
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(n[i] * hint[i] for i in range(3)) < 0:
            b, c = c, b
        self.m.tri(mat, a, b, c)

    def quad_out(self, mat, a, b, c, d, hint):
        self.tri_out(mat, a, b, c, hint)
        self.tri_out(mat, a, c, d, hint)

    def box(self, mat, x0, y0, z0, x1, y1, z1, label=None):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        z0, z1 = sorted((z0, z1))
        self.m.box(x0, y0, z0, x1, y1, z1, mat, bottom=True)
        self.rec(label or mat, [(x0, y0, z0), (x1, y1, z1)])

    def extrude(self, mat, prof, axis, a0, a1, label=None, caps=True):
        poly = prof if mk.signed_area(prof) > 0 else prof[::-1]
        a0, a1 = sorted((a0, a1))
        ax, neg = _p3(axis, 0, 0, 1), _p3(axis, 0, 0, -1)
        if caps:
            for a, b, c in mk.ear_clip(poly):
                self.tri_out(mat, _p3(axis, a[0], a[1], a1), _p3(axis, b[0], b[1], a1), _p3(axis, c[0], c[1], a1), ax)
                self.tri_out(mat, _p3(axis, a[0], a[1], a0), _p3(axis, b[0], b[1], a0), _p3(axis, c[0], c[1], a0), neg)
        n = len(poly)
        for i in range(n):
            (u0, v0), (u1, v1) = poly[i], poly[(i + 1) % n]
            hint = _p3(axis, v1 - v0, -(u1 - u0), 0)
            self.quad_out(mat, _p3(axis, u0, v0, a0), _p3(axis, u1, v1, a0), _p3(axis, u1, v1, a1), _p3(axis, u0, v0, a1), hint)
        self.rec(label or mat, [_p3(axis, u, v, a) for (u, v) in poly for a in (a0, a1)])

    def cyl(self, mat, axis, cu, cv, r, a0, a1, n=12, label=None):
        self.extrude(mat, circle(cu, cv, r, n), axis, a0, a1, label)

    def ring(self, mat, axis, cu, cv, r_in, r_out, a0, a1, n=16, label=None):
        a0, a1 = sorted((a0, a1))
        ax, neg = _p3(axis, 0, 0, 1), _p3(axis, 0, 0, -1)
        o, i_ = circle(cu, cv, r_out, n), circle(cu, cv, r_in, n)
        for k in range(n):
            o0, o1, i0, i1 = o[k], o[(k + 1) % n], i_[k], i_[(k + 1) % n]
            self.quad_out(mat, _p3(axis, *i0, a1), _p3(axis, *o0, a1), _p3(axis, *o1, a1), _p3(axis, *i1, a1), ax)
            self.quad_out(mat, _p3(axis, *i0, a0), _p3(axis, *o0, a0), _p3(axis, *o1, a0), _p3(axis, *i1, a0), neg)
            self.quad_out(mat, _p3(axis, *o0, a0), _p3(axis, *o1, a0), _p3(axis, *o1, a1), _p3(axis, *o0, a1),
                          _p3(axis, o0[0] - cu, o0[1] - cv, 0))
            self.quad_out(mat, _p3(axis, *i0, a0), _p3(axis, *i1, a0), _p3(axis, *i1, a1), _p3(axis, *i0, a1),
                          _p3(axis, cu - i0[0], cv - i0[1], 0))
        self.rec(label or mat, [_p3(axis, u, v, a) for (u, v) in o for a in (a0, a1)])

    def bar(self, mat, a, b, w, label=None, h=None):
        """rectangular prism of width w (and height h) between points a and b (a strap, a strut)."""
        h = w if h is None else h
        d = [b[i] - a[i] for i in range(3)]
        ln = math.sqrt(sum(c * c for c in d)) or 1.0
        d = [c / ln for c in d]
        ref = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
        u = [d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0]]
        lu = math.sqrt(sum(c * c for c in u))
        u = [c / lu for c in u]
        v = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]

        def P(t, su, sv):
            base = a if t == 0 else b
            return tuple(base[i] + su * (w / 2) * u[i] + sv * (h / 2) * v[i] for i in range(3))
        c = {(t, su, sv): P(t, su, sv) for t in (0, 1) for su in (-1, 1) for sv in (-1, 1)}
        self.quad_out(mat, c[0, -1, -1], c[0, 1, -1], c[0, 1, 1], c[0, -1, 1], tuple(-x for x in d))
        self.quad_out(mat, c[1, -1, -1], c[1, 1, -1], c[1, 1, 1], c[1, -1, 1], tuple(d))
        self.quad_out(mat, c[0, 1, -1], c[1, 1, -1], c[1, 1, 1], c[0, 1, 1], tuple(u))
        self.quad_out(mat, c[0, -1, -1], c[1, -1, -1], c[1, -1, 1], c[0, -1, 1], tuple(-x for x in u))
        self.quad_out(mat, c[0, -1, 1], c[1, -1, 1], c[1, 1, 1], c[0, 1, 1], tuple(v))
        self.quad_out(mat, c[0, -1, -1], c[1, -1, -1], c[1, 1, -1], c[0, 1, -1], tuple(-x for x in v))
        self.rec(label or mat, list(c.values()))

    def sphere(self, mat, cx, cy, cz, r, label=None):
        self.m.sphere(cx, cy, cz, r, r, mat)
        self.rec(label or mat, [(cx - r, cy - r, cz - r), (cx + r, cy + r, cz + r)])

    def bucket(self, mat, cx, cy, z0, z1, r0, r1, label):
        self.m.prism(cx, cy, z0, z1, r0, 10, mat, WATER, r_top=r1)
        self.rec(label, [(cx - r1, cy - r1, z0), (cx + r1, cy + r1, z1)])

    def bounds(self):
        return tuple(min(p[1][k] for p in self.parts) for k in range(3)) + tuple(max(p[1][k + 3] for p in self.parts) for k in range(3))

    def tris(self):
        return self.m.tri_count()


# ================================================================================================ rail profile
# rectangles (x0, z0, x1, z1, mat) in the profile plane; +X = facade side (<= 8), -X = mounting side (>= -20)
RAIL_PROFILE = [(-8, 5, 8, 8, DARK),        # top flange (the orange wheels run on it)
                (-2.5, -6, 2.5, 6, TEAL),    # web (overlaps into the flanges: no coplanar faces)
                (-8, -8, 8, -5, DARK),       # bottom flange
                (-20, -2, -7, 2, ORANGE)]    # mounting fin towards the roof brackets
RAIL_X_MAX, RAIL_X_MIN, RAIL_Z = 8, -20, 8


def rail_straight():
    b = Builder()
    for x0, z0, x1, z1, mat in RAIL_PROFILE:
        b.box(mat, x0, 0, z0, x1, 100, z1, "rail")
    return b


def rail_corner(segs=10, R=40.0):
    """sweep of the profile rectangles about the origin: profile x -> radius R - x, from angle 0 (+X) to 90 deg (+Y)."""
    b = Builder()
    for x0, z0, x1, z1, mat in RAIL_PROFILE:
        rect = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]           # CCW in (x, z)

        def at(px, pz, k):
            t = math.pi / 2 * k / segs
            return ((R - px) * math.cos(t), (R - px) * math.sin(t), pz)
        for k in range(segs):
            t0, t1 = math.pi / 2 * k / segs, math.pi / 2 * (k + 1) / segs
            for i in range(4):
                (u0, v0), (u1, v1) = rect[i], rect[(i + 1) % 4]
                nx, nz = v1 - v0, -(u1 - u0)                      # outward in profile space
                tm = (t0 + t1) / 2
                hint = (-nx * math.cos(tm), -nx * math.sin(tm), nz)
                b.quad_out(mat, at(u0, v0, k), at(u1, v1, k), at(u1, v1, k + 1), at(u0, v0, k + 1), hint)
        b.quad_out(mat, at(*rect[0], 0), at(*rect[1], 0), at(*rect[2], 0), at(*rect[3], 0), (0, -1, 0))
        b.quad_out(mat, at(*rect[0], segs), at(*rect[1], segs), at(*rect[2], segs), at(*rect[3], segs), (-1, 0, 0))
        b.rec("rail", [at(u, v, k) for (u, v) in rect for k in range(segs + 1)])
    return b


# ================================================================================================ trolley hook
def trolley_hook():
    b = Builder()
    # bogie: two orange wheels on the top flange (rail top z = 8), axles into the side plate
    for y in (-9, 9):
        b.cyl(ORANGE, "x", y, 12.5, 4.5, -4, 4, 12, "wheel")
        b.cyl(DARK, "x", y, 12.5, 2.2, -4.6, 4.6, 8, "wheel_hub")
        b.cyl(STEEL, "x", y, 12.5, 1.4, -12, 5, 8, "axle")
        b.box(ORANGE, -5, y - 5.5, 16.5, 5, y + 5.5, 18, "wheel_guard")   # mudguard over each wheel
    b.box(DARK, -13, -14, 8, -9, 14, 18, "axle_bracket")
    # carriage: side plate on the -X side, tongue under the rail, tintable cap + stripe, name plate
    b.box(TEAL, -16, -14, -14, -10, 14, 18, "side_plate")
    b.box(TEAL, -16, -12, -16, 8, 12, -10, "tongue")
    b.box(ORANGE, -16.4, -12.4, -16.4, 8, 12.4, -14, "tongue_lip")
    b.box(HOOK_COLOR, -17, -15, 18, -9, 15, 20, "cap")
    b.box(HOOK_COLOR, -16.6, -14, 3, -16, 14, 8, "stripe")
    b.box(HOOK_PLATE, -17, -6, -12, -16.5, 6, -4, "plate")
    for y in (-11, 11):                                                    # bolt heads on the side plate
        for z in (-10, 12):
            b.cyl(DARK, "x", y, z, 1.4, -17.2, -16, 6, "bolt")
    # swivel + hex nut under the tongue, carabiner, thimble; rope leaves at (0, 0, -40)
    b.cyl(DARK, "z", 0, 0, 4.5, -24, -16, 10, "swivel")
    b.cyl(STEEL, "z", 0, 0, 5.5, -21, -18, 6, "swivel_nut")
    b.ring(ORANGE, "y", 0, -32, 5, 8, -1.8, 1.8, 16, "carabiner")        # n % 4 == 0: a vertex sits at the bottom
    b.box(CREAM, 5, -1.2, -35, 8, 1.2, -27, "carabiner_gate")
    b.ring(DARK, "y", 0, -36, 2, 4, -1.2, 1.2, 8, "thimble")
    return b


ROPE_EXIT = (0, 0, -40)


# ================================================================================================ bosun chair
def bosun_chair():
    b = Builder()
    b.box(TEAL, -4, -3, -12, 4, 3, 0, "rope_grab")                        # rope grab body on the rope
    b.box(DARK, -8, -1.5, -10, -4, 1.5, -2, "rope_grab")                   # cam lever (away from the facade)
    b.cyl(STEEL, "z", 0, 0, 1.4, -12, 0, 8, "rope_grab")                   # rope stub through the grab
    b.ring(STEEL, "x", 0, -16, 2.5, 4.5, -1.2, 1.2, 12, "link_ring")
    spreader = (0, -12, -36), (0, 12, -36)
    b.box(ORANGE, -1.8, -14, -38, 1.8, 14, -34, "spreader_bar")
    for sy in (-1, 1):                                                     # straps: ring -> spreader -> seat corners
        b.bar(CREAM, (0, 0, -18), (0, sy * 12, -35), 2.6, "strap", 0.8)
        for sx in (-1, 1):
            b.bar(CREAM, (0, sy * 12, -37), (sx * 10, sy * 21, -58), 2.6, "strap", 0.8)
    b.box(WOOD, -12.5, -22.5, -62, 12.5, 22.5, -58, "seat")                # seat board, orange edge strips
    for sy in (-1, 1):
        b.box(ORANGE, -13.5, sy * 22.5, -62.5, 13.5, sy * 24, -57.5, "seat_edge")
    for sx in (-1, 1):
        b.box(ORANGE, sx * 12.5, -24, -62.5, sx * 13.5, 24, -57.5, "seat_edge")
    for sx in (-1, 1):                                                     # strap anchors on the seat corners
        for sy in (-1, 1):
            b.cyl(DARK, "z", sx * 10, sy * 21, 2, -62.6, -57.4, 8, "seat_bolt")
    # bucket on a hook on the +Y side (hangs below the seat edge)
    b.cyl(DARK, "y", 0, -57, 1.2, 22, 29, 8, "hook")
    b.cyl(DARK, "z", 0, 28.5, 1.2, -62, -57, 8, "hook")
    b.cyl(STEEL, "z", 0, 28, 0.8, -66, -61, 6, "cord")
    b.bucket(CREAM, 0, 28, -82, -66, 6, 7, "bucket")
    b.bar(STEEL, (-6.5, 28, -67), (6.5, 28, -67), 1.0, "bucket_handle")
    # squeegee in a holster on the -Y side
    b.box(TEAL, -3, -28, -70, 3, -24.2, -58, "holster")
    b.cyl(STEEL, "z", 0, -26, 1.0, -74, -38, 8, "squeegee")
    b.box(RUBBER, -8, -27.5, -38, 8, -24.5, -35, "squeegee")
    b.box(CREAM, -2, -27, -36, 2, -25, -33, "squeegee")
    return b


HANG_POINT = (0, 0, 0)

# ================================================================================================ build + self-check
MESHES = {"SM_RailStraight": (rail_straight(), 150), "SM_RailCorner": (rail_corner(), 400),
          "SM_TrolleyHook": (trolley_hook(), 2500), "SM_BosunChair": (bosun_chair(), 2000)}
bad = []
for name, (b, budget) in MESHES.items():
    if b.tris() > budget:
        bad.append(f"{name}: {b.tris()} tris > {budget}")
x0, y0, z0, x1, y1, z1 = MESHES["SM_RailStraight"][0].bounds()
if not (x1 <= RAIL_X_MAX and x0 >= RAIL_X_MIN and z0 >= -RAIL_Z and z1 <= RAIL_Z and y0 >= 0 and y1 <= 100):
    bad.append(f"rail straight envelope {MESHES['SM_RailStraight'][0].bounds()}")
cx0, cy0, cz0, cx1, cy1, cz1 = MESHES["SM_RailCorner"][0].bounds()
if not (cx0 >= -0.01 and cy0 >= -0.01 and cx1 <= 40 - RAIL_X_MIN + 0.01 and cy1 <= 40 - RAIL_X_MIN + 0.01
        and cz0 >= -RAIL_Z and cz1 <= RAIL_Z):
    bad.append(f"rail corner envelope {MESHES['SM_RailCorner'][0].bounds()}")
tx0, ty0, tz0, tx1, ty1, tz1 = MESHES["SM_TrolleyHook"][0].bounds()
if not (tx1 <= 8 and tz1 <= 20 and tz0 >= -40):
    bad.append(f"trolley envelope {MESHES['SM_TrolleyHook'][0].bounds()}")
for label, bb in MESHES["SM_TrolleyHook"][0].parts:            # the rope must leave at exactly (0, 0, -40)
    if label in ("carabiner", "thimble") and abs(bb[2] - ROPE_EXIT[2]) > 0.01:
        bad.append(f"trolley {label} bottom {bb[2]} != {ROPE_EXIT[2]}")
bx0, by0, bz0, bx1, by1, bz1 = MESHES["SM_BosunChair"][0].bounds()
if not (bx0 >= -30 and bx1 <= 30 and by0 >= -35 and by1 <= 35 and bz1 <= 0):
    bad.append(f"chair envelope {MESHES['SM_BosunChair'][0].bounds()}")
assert not bad, "\n".join(bad)

mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf)) if os.path.exists(mf) else {"tiles": []}
for name, (b, _budget) in MESHES.items():
    b.m.write_glb(os.path.join(OUT, name + ".glb"))
d["props"] = sorted(set(d.get("props", [])) | set(MESHES))
json.dump(d, open(mf, "w"), indent=1)
print("rig ok", ", ".join(f"{n} {b.tris()}" for n, (b, _) in MESHES.items()))
