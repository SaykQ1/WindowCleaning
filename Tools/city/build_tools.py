"""Hand tools of DT_Tools as held meshes for BP_CleanerCharacter's `Tool` component, standard library + meshkit only.
python Tools/city/build_tools.py -> out/SM_Tool_Sponge, SM_Tool_SqueegeeSmall, SM_Tool_SqueegeeLarge,
SM_Tool_SqueegeeDouble, SM_Tool_BrushBody, SM_Tool_BrushDisc (.glb) + all six in manifest.json "props".

Frame for every tool (cm): origin = contact point on the glass, +X towards the glass (nothing beyond x = +1), the
handle extends to -X, blade length along Y centred on 0, up = +Z. Everything inside x -60..+1, y +-55, z +-35.
Authored at the DT_Tools sizes at scale 1 (NOMINAL below): the BP scales by Radius / nominal radius.
  Sponge          24 x 24 x 8 yellow block, green scrub face at x = 0, chamfered edges, glove on the back.
  SqueegeeSmall   30 cm blade (Radius 15, Thickness 3): rubber lip at x 0.5 in a steel channel, orange T handle,
                  cream grip with the glove, orange cuff.
  SqueegeeLarge   50 cm blade (25 / 3) + a teal pole stub trailing behind the grip to x -56.
  SqueegeeDouble  two 50 cm blades 6 cm apart (25 / 6) on one head, Y-shaped orange yoke.
  BrushBody       teal motor housing (x -29..-10.5 on the axis), orange handle arm up to a cream grip at z 24 with the
                  glove, red trigger, blue hose stub. Nothing in x > -10.5 so the disc can spin in front of it.
  BrushDisc       60 cm bristle disc (Radius 30), origin on its axis, bristle face at x = 0, 16 radial stripes in two
                  colours, orange backing plate and dark hub (x -10..0). The BP rotates it about X.
  ElectricCleaner 100 cm motor roller (Radius 50, Thickness 8): striped bristle roller in a teal hood with a dark motor
                  pod and red power lamp, two orange arms to a crossbar grip, blue cable trailing back. (2026-12-20, tier 6)
  FoamJet         prototype foam wand (Radius 50 nominal, round, no blade): a wide oval dish (100 x 64) with a ring of blue foam
                  nozzles round a cream emitter, a teal reactor can and fins behind it, red/blue lamps, orange grip
                  stick. "Futuristic / experimental" (GDD 8.2, tier 7, 2026-12-20).
Gloves (exported apart as SM_Tool_<name>_Glove, same frame; the BP shows them to the owner only, other players see
the avatar's own hand holding the tool): orange rubber mitt made of four finger rings around the grip (hammer grip), a thumb along the top, a knuckle
block (no cuff band: the gloves are unused now and their cream wrist ring floated by the avatar's hand), so the hand reads from the first-person camera (looking +X at the back of the hand).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
TEAL, ORANGE, CREAM, DARK, STEEL = "GondolaTeal", "GondolaOrange", "GondolaCream", "GondolaDark", "Metal"
YELLOW, GREEN, GLOVE, RUBBER = "SpongeYellow", "ScrubGreen", "GloveOrange", "RubberDark"
BRISTLE_A, BRISTLE_B, WATER, RED = "BristleA", "BristleB", "WaterBlue", "RedLamp"


def _p3(axis, u, v, a):
    return {"x": (a, u, v), "y": (u, a, v), "z": (u, v, a)}[axis]


def circle(cu, cv, r, n):
    return [(cu + r * math.cos(2 * math.pi * k / n), cv + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rounded_rect(cu, cv, hu, hv, c):
    """rectangle of half sizes hu, hv around (cu, cv) with corners chamfered by c (octagon)."""
    return [(cu + hu - c, cv - hv), (cu + hu, cv - hv + c), (cu + hu, cv + hv - c), (cu + hu - c, cv + hv),
            (cu - hu + c, cv + hv), (cu - hu, cv + hv - c), (cu - hu, cv - hv + c), (cu - hu + c, cv - hv)]


class Builder:
    def __init__(self):
        self.m = mk.Mesh()
        self.gm = mk.Mesh()   # the glove, exported on its own (SM_Tool_*_Glove): only the owner sees it
        self.parts = []

    def _mesh(self, mat):
        return self.gm if mat == GLOVE else self.m

    def rec(self, label, pts):
        xs, ys, zs = zip(*pts)
        self.parts.append((label, (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))))

    def tri_out(self, mat, a, b, c, hint):
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(n[i] * hint[i] for i in range(3)) < 0:
            b, c = c, b
        self._mesh(mat).tri(mat, a, b, c)

    def quad_out(self, mat, a, b, c, d, hint):
        self.tri_out(mat, a, b, c, hint)
        self.tri_out(mat, a, c, d, hint)

    def box(self, mat, x0, y0, z0, x1, y1, z1, label=None):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        z0, z1 = sorted((z0, z1))
        self._mesh(mat).box(x0, y0, z0, x1, y1, z1, mat, bottom=True)
        self.rec(label or mat, [(x0, y0, z0), (x1, y1, z1)])

    def extrude(self, mat, prof, axis, a0, a1, label=None):
        poly = prof if mk.signed_area(prof) > 0 else prof[::-1]
        a0, a1 = sorted((a0, a1))
        ax, neg = _p3(axis, 0, 0, 1), _p3(axis, 0, 0, -1)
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

    def ring(self, mat, axis, cu, cv, r_in, r_out, a0, a1, n=12, label=None):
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
        self._mesh(mat).sphere(cx, cy, cz, r, r, mat)
        self.rec(label or mat, [(cx - r, cy - r, cz - r), (cx + r, cy + r, cz + r)])

    def bounds(self):
        return tuple(min(p[1][k] for p in self.parts) for k in range(3)) + tuple(max(p[1][k + 3] for p in self.parts) for k in range(3))

    def tris(self):
        return self.m.tri_count() + self.gm.tri_count()


# ================================================================================================ shared pieces
def glove(b, x_tip, x_wrist, gr, z=0.0):
    """orange rubber mitt gripping a grip of radius gr that runs along X from x_tip (towards the tool) to x_wrist."""
    n = 4
    pitch = (x_wrist - x_tip) / n
    for k in range(n):                                                   # four fingers wrapped around the grip
        x0 = x_tip + k * pitch + 0.3
        b.ring(GLOVE, "x", 0, z, gr - 0.2, gr + 2.6, x0, x0 + pitch - 0.6, 10, "glove")
    b.box(GLOVE, x_tip + 0.5, -gr - 2.2, z - gr - 3.5, x_wrist - 0.5, gr - 1.0, z + gr - 1.0, "glove")   # knuckle/palm block
    b.cyl(GLOVE, "x", 0.6, z + gr + 1.4, 1.9, x_tip - 4, x_wrist - pitch, 8, "glove")                   # thumb along the top
    b.sphere(GLOVE, x_tip - 4, 0.6, z + gr + 1.4, 1.9, "glove")
    b.cyl(GLOVE, "x", 0, z, gr + 2.4, x_wrist - 0.5, x_wrist + 8, 10, "glove")                            # wrist


def handle(b, x_head, grip_len=12.0, stub_to=None):
    """orange stem from the head to a cream grip with the glove; optional teal pole stub trailing behind."""
    b.cyl(ORANGE, "x", 0, 0, 2.6, x_head, x_head - 15, 10, "stem")
    gx1, gx0 = x_head - 15, x_head - 15 - grip_len
    b.cyl(CREAM, "x", 0, 0, 3.0, gx0, gx1, 10, "grip")
    b.ring(ORANGE, "x", 0, 0, 2.9, 3.8, gx1 - 1.6, gx1, 10, "grip_collar")
    if stub_to is None:
        b.sphere(ORANGE, gx0, 0, 0, 3.4, "grip_end")
    else:
        b.cyl(TEAL, "x", 0, 0, 2.2, gx0, stub_to, 10, "pole_stub")
        b.cyl(ORANGE, "x", 0, 0, 2.6, stub_to, stub_to + 2, 10, "pole_cap")
    glove(b, gx0 + 0.5, gx1 - 0.5, 3.0)


def squeegee_head(b, half_len, blades=((0.0, 3.0),)):
    """steel channel with rubber lips; blades = (centre z, thickness z). Lip tips at x = +0.5."""
    zs = [c - t / 2 for c, t in blades] + [c + t / 2 for c, t in blades]
    z0, z1 = min(zs) - 1.5, max(zs) + 1.5
    b.box(STEEL, -8, -half_len - 1.5, z0, -3, half_len + 1.5, z1, "channel")
    for c, t in blades:
        b.box(RUBBER, -4, -half_len, c - t / 2, 0.5, half_len, c + t / 2, "blade")
    for s in (-1, 1):                                                    # orange end caps
        b.box(ORANGE, -8.5, s * (half_len + 1.5), z0 - 0.5, -2.5, s * (half_len + 3.5), z1 + 0.5, "end_cap")
    b.box(ORANGE, -9, -5, z0 - 0.5, -7.5, 5, z1 + 0.5, "head_plate")     # plate where the handle meets the channel


# ================================================================================================ tools
def sponge():
    b = Builder()
    body = rounded_rect(0, 0, 12, 12, 3)
    inset = rounded_rect(0, 0, 11, 11, 2.6)
    b.extrude(YELLOW, body, "x", -7, -1, "sponge")
    b.extrude(YELLOW, inset, "x", -8, -7, "sponge")                     # chamfered back
    b.extrude(GREEN, inset, "x", -1, 0, "scrub")                         # green scrub face on the glass
    b.box(GLOVE, -14, -8, -11, -8, 8, 4, "glove")                        # palm pressed on the back
    for y in (-6, -2, 2, 6):                                             # fingers reaching over the top edge
        b.cyl(GLOVE, "z", -11, y, 1.9, 2, 13.5, 8, "glove")
        b.sphere(GLOVE, -11, y, 13.5, 1.9, "glove")
    b.cyl(GLOVE, "y", -11, -2, 1.9, 8, 15.5, 8, "glove")                 # thumb along the side
    b.sphere(GLOVE, -11, 15.5, -2, 1.9, "glove")
    b.cyl(GLOVE, "x", 0, -3, 5.4, -24, -13.5, 10, "glove")               # wrist
    return b


def squeegee_small():
    b = Builder()
    squeegee_head(b, 15)
    handle(b, -8.5)
    return b


def squeegee_large():
    b = Builder()
    squeegee_head(b, 25)
    handle(b, -8.5, stub_to=-56)
    return b


def squeegee_double():
    b = Builder()
    squeegee_head(b, 25, blades=((-3.0, 3.0), (3.0, 3.0)))
    for s in (-1, 1):                                                    # Y yoke from the channel to the stem
        b.bar(ORANGE, (-8.5, s * 14, 0), (-17, 0, 0), 3.2, "yoke")
    b.box(ORANGE, -9, -16, -4, -7.5, 16, 4, "yoke_plate")
    b.sphere(ORANGE, -17, 0, 0, 2.6, "yoke")
    handle(b, -16)
    return b


def brush_body():
    b = Builder()
    b.cyl(TEAL, "x", 0, 0, 14, -26, -12, 14, "housing")
    b.ring(ORANGE, "x", 0, 0, 14, 15.2, -22, -18, 14, "housing_band")
    b.cyl(DARK, "x", 0, 0, 12, -29, -26, 14, "rear_cap")
    b.cyl(DARK, "x", 0, 0, 3.2, -12, -10.5, 8, "shaft")
    for y in (-6, -2, 2, 6):                                             # vent slots on top of the housing
        b.box(CREAM, -17, y - 0.8, 13.4, -13, y + 0.8, 14.6, "vent")
    b.bar(ORANGE, (-19, 0, 11), (-31, 0, 23), 4.4, "handle_arm")          # arm up to the grip
    b.bar(ORANGE, (-27, 0, 6), (-33, 0, 22), 3.2, "handle_brace")
    gx1, gx0 = -31, -43
    b.cyl(CREAM, "x", 0, 24, 3.0, gx0, gx1, 10, "grip")
    b.ring(ORANGE, "x", 0, 24, 2.9, 3.8, gx1 - 1.6, gx1, 10, "grip_collar")
    b.sphere(ORANGE, gx0, 0, 24, 3.4, "grip_end")
    b.box(RED, -33, -1.5, 18, -29, 1.5, 21.4, "trigger")
    glove(b, gx0 + 0.5, gx1 - 0.5, 3.0, z=24)
    b.cyl(WATER, "x", 0, -9, 2.0, -42, -28, 8, "hose")                   # hose stub out of the back, down
    b.cyl(DARK, "x", 0, -9, 2.6, -31, -28, 8, "hose_fitting")
    b.sphere(DARK, -42, 0, -9, 2.3, "hose_elbow")
    b.cyl(WATER, "z", -42, 0, 2.0, -18, -9, 8, "hose")
    return b


def brush_disc():
    b = Builder()
    n = 16
    pts = circle(0, 0, 30, n)
    for k in range(n):                                                   # radial bristle sectors in two colours
        mat = BRISTLE_A if k % 2 == 0 else BRISTLE_B
        b.extrude(mat, [(0, 0), pts[k], pts[(k + 1) % n]], "x", -6, 0, "bristles")
    b.cyl(ORANGE, "x", 0, 0, 31, -8, -6, n, "backing")
    b.cyl(DARK, "x", 0, 0, 6, -10, -8, 10, "hub")
    return b


def electric_cleaner():
    b = Builder()
    n = 14
    for k in range(n):                                                   # roller: 14 bristle bands in two colours
        y0 = -50 + k * (100.0 / n)
        b.cyl(BRISTLE_A if k % 2 == 0 else BRISTLE_B, "y", -8, 0, 8, y0, y0 + 100.0 / n, 12, "roller")
    b.cyl(DARK, "y", -8, 0, 3, -52, 52, 8, "axle")
    b.box(TEAL, -20, -53, 6, -4, 53, 10, "hood")                         # hood over the roller
    b.box(TEAL, -20, -53, -10, -16, 53, 10, "hood_back")
    for s in (-1, 1):
        b.box(ORANGE, -18, s * 53, -9, -2, s * 55, 9, "end_plate")
    b.cyl(DARK, "x", 0, 2, 7, -34, -20, 12, "motor")                     # motor pod behind the hood
    b.sphere(RED, -27, 0, 9.5, 2.0, "power_lamp")
    for s in (-1, 1):                                                    # two arms to a crossbar grip
        b.bar(ORANGE, (-20, s * 16, 0), (-46, s * 9, 0), 3.4, "arm")
    gx = -48
    b.cyl(CREAM, "y", gx, 0, 3.0, -10, 10, 10, "grip")
    b.sphere(ORANGE, gx, -10, 0, 3.4, "grip_end")
    b.sphere(ORANGE, gx, 10, 0, 3.4, "grip_end")
    b.cyl(WATER, "x", 0, -6, 1.8, -58, -34, 8, "cable")                  # power cable out of the back
    return b


def foam_jet():
    b = Builder()
    ell = lambda ry, rz, n: [(ry * math.cos(2 * math.pi * k / n), rz * math.sin(2 * math.pi * k / n)) for k in range(n)]
    b.extrude(CREAM, ell(50, 32, 24), "x", -5, -2, "dish")              # wide oval dish facing the glass (z within the frame)
    b.extrude(TEAL, ell(50, 32, 24), "x", -7, -5, "dish_back")
    for k in range(12):                                                  # oval ring of foam nozzles
        a = 2 * math.pi * k / 12
        b.cyl(WATER, "x", 36 * math.cos(a), 21 * math.sin(a), 3.2, -2, -0.2, 8, "nozzle")
    b.cyl(WATER, "x", 0, 0, 10, -2, -0.2, 12, "emitter")                 # centre emitter
    b.cyl(TEAL, "x", 0, 0, 13, -24, -5, 14, "reactor")                   # reactor can behind the dish
    b.ring(ORANGE, "x", 0, 0, 13, 14.5, -18, -14, 14, "reactor_band")
    for k in range(4):                                                   # cooling fins
        a = 2 * math.pi * (k + 0.5) / 4
        b.bar(DARK, (-22, 13 * math.cos(a), 13 * math.sin(a)), (-22, 24 * math.cos(a), 24 * math.sin(a)), 2.0, "fin", h=10)
    b.sphere(RED, -24, 0, 13.5, 2.2, "lamp")
    b.sphere(WATER, -24, 0, -13.5, 2.2, "lamp")
    b.cyl(ORANGE, "x", 0, 0, 2.8, -40, -24, 10, "stem")                   # grip stick straight back
    b.cyl(CREAM, "x", 0, 0, 3.0, -54, -40, 10, "grip")
    b.sphere(ORANGE, -54, 0, 0, 3.4, "grip_end")
    return b


NOMINAL = {"SM_Tool_Sponge": (12.0, 8.0), "SM_Tool_SqueegeeSmall": (15.0, 3.0), "SM_Tool_SqueegeeLarge": (25.0, 3.0),
           "SM_Tool_SqueegeeDouble": (25.0, 6.0), "SM_Tool_BrushBody": (30.0, 0.0), "SM_Tool_BrushDisc": (30.0, 0.0),
           "SM_Tool_ElectricCleaner": (50.0, 8.0), "SM_Tool_FoamJet": (50.0, 0.0)}
MESHES = {"SM_Tool_Sponge": sponge(), "SM_Tool_SqueegeeSmall": squeegee_small(), "SM_Tool_SqueegeeLarge": squeegee_large(),
          "SM_Tool_SqueegeeDouble": squeegee_double(), "SM_Tool_BrushBody": brush_body(), "SM_Tool_BrushDisc": brush_disc(),
          "SM_Tool_ElectricCleaner": electric_cleaner(), "SM_Tool_FoamJet": foam_jet()}
BUDGET = {"SM_Tool_Sponge": 1200, "SM_Tool_SqueegeeSmall": 1200, "SM_Tool_SqueegeeLarge": 1200, "SM_Tool_SqueegeeDouble": 1200,
          "SM_Tool_ElectricCleaner": 2500, "SM_Tool_FoamJet": 2500}

# ================================================================================================ self-check
bad = []
for name, b in MESHES.items():
    x0, y0, z0, x1, y1, z1 = b.bounds()
    if not (x0 >= -60 and x1 <= 1 and y0 >= -55 and y1 <= 55 and z0 >= -35 and z1 <= 35):
        bad.append(f"{name} outside the tool frame: {b.bounds()}")
    if name in BUDGET and b.tris() > BUDGET[name]:
        bad.append(f"{name}: {b.tris()} tris > {BUDGET[name]}")
if MESHES["SM_Tool_BrushBody"].tris() + MESHES["SM_Tool_BrushDisc"].tris() > 2500:
    bad.append("brush over 2500 tris")
if MESHES["SM_Tool_BrushBody"].bounds()[3] > -10.5:
    bad.append("brush body reaches into the disc")
for name in ("SM_Tool_SqueegeeSmall", "SM_Tool_SqueegeeLarge", "SM_Tool_SqueegeeDouble"):
    r = NOMINAL[name][0]
    bl = [bb for label, bb in MESHES[name].parts if label == "blade"]
    if not bl or any(abs(bb[1] + r) > 0.01 or abs(bb[4] - r) > 0.01 for bb in bl):
        bad.append(f"{name}: blade length != 2 * {r}")
assert not bad, "\n".join(bad)

mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf)) if os.path.exists(mf) else {"tiles": []}
GLOVES = [n + "_Glove" for n, b in MESHES.items() if b.gm.tri_count()]
for name, b in MESHES.items():
    b.m.write_glb(os.path.join(OUT, name + ".glb"))
    if b.gm.tri_count():
        b.gm.write_glb(os.path.join(OUT, name + "_Glove.glb"))
d["props"] = sorted(set(d.get("props", [])) | set(MESHES) | set(GLOVES))
json.dump(d, open(mf, "w"), indent=1)
print("tools ok", ", ".join(f"{n} {b.tris()}" for n, b in MESHES.items()))
for name, b in MESHES.items():
    r, t = NOMINAL[name]
    print(f"  {name}: nominal Radius {r:g} Thickness {t:g}; max x {b.bounds()[3]:.2f}; bounds {tuple(round(v, 1) for v in b.bounds())}")
