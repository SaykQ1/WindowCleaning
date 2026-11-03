"""Gondola (building-maintenance cradle) body for BP_Gondola, standard library + meshkit only.
python Tools/city/build_gondola.py -> out/SM_GondolaBody.glb (+ "SM_GondolaBody" in manifest.json "props").

Gondola local space, cm. Origin = top of the walkable floor at the centre. +X points AT the building (the open side the
players step off onto their ropes), -X is the outer side, Y runs along the facade. Style: bright, chunky, toy-like
industrial cradle (teal panels, safety-orange frame, cream trims, hazard stripes), flat materials, no outlines.

Layout (all numbers below are what the Blueprint relies on):
  floor         x -100..100, y -250..250, top z = 0, slab down to z -25; nothing above 0.5 cm on x -80..80, y -220..220
                except the console (documented below); +X edge (x 84..100) is a flush yellow/black hazard band.
  walls         solid outer wall x -100..-90 to z 102 (+ cream handrail to z 110); open railings on y = +-240..250
                (kick panel to z 60, posts, mid rail z 84, handrail z 102..110). +X side fully open for y -230..230.
  console       body x -90..-50, y 115..185, z 0..102; UP/DOWN button bezels on the +X face: cream rings, hole r 9,
                centres (y 130, z 78) and (y 170, z 78), bezel front x = -47, recess floor x = -49.5. E-stop on the desk.
  shop screen   housing x -98..-85, y -200..-80, z 84..182 (+ orange hood to z 188); opening y -195..-85, z 90..170,
                bezel front x = -85, dark recess back at x = -90 (screen component goes at x ~ -88 facing +X).
  name plate    exterior of the outer wall: cream panel x -103..-100.2, y -118..118, z 42..90 (text at x ~ -103.5, yaw 180).
  suspension    two orange masts at y = +-215 (x -104..-86) up to z 206, top arms to x 50 (z 190..206), hoist housings
                x 8..50, z 190..238 with amber beacons, wire ropes from z 241 to 382 at (x 29, y +-215), safety ropes at
                (x -95, y +-215), work lights pointing +X ending at x 65 (z 191..205). All four ropes enter sheave
                blocks under an orange spreader yoke (frame x -102..36, y -222..222, z 390..410, lifting eye to z 432);
                nothing above the yoke.
  +X corners    chunky 10x10 posts at (x 90..100, y +-240..250, z 60..112) frame the open boarding edge.
  under floor   chassis rails/cross members z -40..-25, pump box z -58..-25 (x -40..40), lockers z -55..-25 (x <= -60),
                four rubber bumper rollers on arms reaching x 136 at z -38..-18.
Self-check at the end: nothing inside the open walkway volume (x 90..200, y -230..230, z 0..190), nothing above 3 cm on
the floor area (x -80..80, y -220..220) except the floor ribs (<= 0.5 cm) and the console footprint.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
NAME = "SM_GondolaBody"

TEAL, ORANGE, CREAM, DARK, DECK = "GondolaTeal", "GondolaOrange", "GondolaCream", "GondolaDark", "GondolaDeck"
YELLOW, BLACK, RUBBER, WATER = "HazardYellow", "CarTrim", "CarTire", "WaterBlue"
AMBER, RED, LENS, STEEL, LAMP = "AmberLamp", "RedLamp", "LampLens", "Metal", "LampHead"

m = mk.Mesh()
PARTS = []          # (label, aabb) of every primitive placed, for the self-check


def _rec(label, pts):
    xs, ys, zs = zip(*pts)
    PARTS.append((label, (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))))


def tri_out(mat, a, b, c, hint):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if sum(n[i] * hint[i] for i in range(3)) < 0:
        b, c = c, b
    m.tri(mat, a, b, c)


def quad_out(mat, a, b, c, d, hint):
    tri_out(mat, a, b, c, hint)
    tri_out(mat, a, c, d, hint)


def box(mat, x0, y0, z0, x1, y1, z1, label=None):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    m.box(x0, y0, z0, x1, y1, z1, mat, bottom=True)
    _rec(label or mat, [(x0, y0, z0), (x1, y1, z1)])


def _p3(axis, u, v, a):
    return {"x": (a, u, v), "y": (u, a, v), "z": (u, v, a)}[axis]


def extrude(mat, prof, axis, a0, a1, label=None):
    """2D profile (u, v) in the plane normal to `axis` ('x': (y, z), 'y': (x, z), 'z': (x, y)) extruded a0..a1."""
    poly = prof if mk.signed_area(prof) > 0 else prof[::-1]
    a0, a1 = sorted((a0, a1))
    ax = _p3(axis, 0, 0, 1)
    neg = _p3(axis, 0, 0, -1)
    for a, b, c in mk.ear_clip(poly):
        tri_out(mat, _p3(axis, a[0], a[1], a1), _p3(axis, b[0], b[1], a1), _p3(axis, c[0], c[1], a1), ax)
        tri_out(mat, _p3(axis, a[0], a[1], a0), _p3(axis, b[0], b[1], a0), _p3(axis, c[0], c[1], a0), neg)
    n = len(poly)
    for i in range(n):
        (u0, v0), (u1, v1) = poly[i], poly[(i + 1) % n]
        hint = _p3(axis, v1 - v0, -(u1 - u0), 0)             # outward normal of a CCW edge
        quad_out(mat, _p3(axis, u0, v0, a0), _p3(axis, u1, v1, a0), _p3(axis, u1, v1, a1), _p3(axis, u0, v0, a1), hint)
    _rec(label or mat, [_p3(axis, u, v, a) for (u, v) in poly for a in (a0, a1)])


def circle(cu, cv, r, n):
    return [(cu + r * math.cos(2 * math.pi * k / n), cv + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def cyl(mat, axis, cu, cv, r, a0, a1, n=12, label=None):
    """cylinder along `axis`, centre (cu, cv) in the other two axes (same order as extrude)."""
    extrude(mat, circle(cu, cv, r, n), axis, a0, a1, label)


def ring(mat, axis, cu, cv, r_in, r_out, a0, a1, n=16, label=None):
    """annular bezel along `axis` (two flat annuli + outer and inner walls)."""
    a0, a1 = sorted((a0, a1))
    ax, neg = _p3(axis, 0, 0, 1), _p3(axis, 0, 0, -1)
    o, i_ = circle(cu, cv, r_out, n), circle(cu, cv, r_in, n)
    for k in range(n):
        o0, o1, i0, i1 = o[k], o[(k + 1) % n], i_[k], i_[(k + 1) % n]
        quad_out(mat, _p3(axis, *i0, a1), _p3(axis, *o0, a1), _p3(axis, *o1, a1), _p3(axis, *i1, a1), ax)
        quad_out(mat, _p3(axis, *i0, a0), _p3(axis, *o0, a0), _p3(axis, *o1, a0), _p3(axis, *i1, a0), neg)
        quad_out(mat, _p3(axis, *o0, a0), _p3(axis, *o1, a0), _p3(axis, *o1, a1), _p3(axis, *o0, a1),
                 _p3(axis, o0[0] - cu, o0[1] - cv, 0))
        quad_out(mat, _p3(axis, *i0, a0), _p3(axis, *i1, a0), _p3(axis, *i1, a1), _p3(axis, *i0, a1),
                 _p3(axis, cu - i0[0], cv - i0[1], 0))
    _rec(label or mat, [_p3(axis, u, v, a) for (u, v) in o for a in (a0, a1)])


def sphere(mat, cx, cy, cz, r, rz=None, label=None):
    rz = r if rz is None else rz
    m.sphere(cx, cy, cz, r, rz, mat)
    _rec(label or mat, [(cx - r, cy - r, cz - rz), (cx + r, cy + r, cz + rz)])


def bucket(mat, cx, cy, z0, z1, r0, r1, label):
    m.prism(cx, cy, z0, z1, r0, 12, mat, WATER, r_top=r1)
    _rec(label, [(cx - r1, cy - r1, z0), (cx + r1, cy + r1, z1)])


def hazard(x0, y0, z0, x1, y1, z1, along, step=25.0):
    """alternating yellow / black blocks along axis `along` ('x' or 'y') filling the given box."""
    lo, hi = (x0, x1) if along == "x" else (y0, y1)
    k, a = 0, lo
    while a < hi - 0.01:
        b = min(a + step, hi)
        mat = YELLOW if k % 2 == 0 else BLACK
        if along == "x":
            box(mat, a, y0, z0, b, y1, z1, "hazard")
        else:
            box(mat, x0, a, z0, x1, b, z1, "hazard")
        k, a = k + 1, b


# ============================================================================================== floor slab + deck
extrude(DARK, [(-100, -2), (100, -2), (100, -18), (94, -25), (-94, -25), (-100, -18)], "y", -250, 250, "slab")
box(DECK, -100, -250, -2, 84, 250, 0, "deck")
hazard(84, -250, -2, 100, 250, 0, "y")                                   # flush edge band at the open side
for k in range(19):                                                      # anti-slip ribs, 0.5 cm
    y = -225 + 25 * k
    box(DARK, -84, y - 1.5, 0, 84, y + 1.5, 0.5, "rib")
hazard(-100.6, -250, -22, -100, 250, -4, "y")                            # slab side stripes
hazard(100, -250, -22, 100.6, 250, -4, "y")
hazard(-100, -250.6, -22, 100, -250, -4, "x")
hazard(-100, 250, -22, 100, 250.6, -4, "x")

# ============================================================================================== walls + railings
box(TEAL, -100, -250, 0, -90, 250, 102, "wall_out")
box(ORANGE, -101, -250, 14, -100, 250, 26, "wall_band")                 # racing stripe, outer face
box(ORANGE, -90, -250, 14, -89.4, 250, 26, "wall_band")                 # ... and on the inner face
box(CREAM, -101.5, -251, 100, -88.5, 251, 102.5, "wall_cap")            # crown cap under the handrail
for y in (-150, 150):                                                    # exterior ribs
    box(CREAM, -102.5, y - 2.5, 4, -100, y + 2.5, 100, "wall_rib")
cyl(CREAM, "y", -95, 106, 4, -250, 250, 10, "handrail")
for s in (-1, 1):
    yw = s * 245                                                         # side walls: kick panel + open railing
    box(TEAL, -100, s * 240, 0, 100, s * 250, 60, "wall_side")
    box(CREAM, -100, s * 238, 58, 100, s * 252, 62, "wall_cap")
    box(ORANGE, -100, s * 250, 14, 100, s * 251, 26, "wall_band")
    for x in (-95, -30, 35):
        cyl(DARK, "z", x, yw, 3.5, 60, 106, 10, "post")
    box(DARK, 90, s * 240, 60, 100, s * 250, 110, "corner_post")         # chunky 10x10 post framing the boarding gap
    box(CREAM, 89, s * 239, 108, 101, s * 251, 112, "corner_post")
    box(ORANGE, 89.4, s * 239.4, 64, 100.6, s * 250.6, 74, "corner_post")
    cyl(ORANGE, "x", yw, 84, 2.5, -97, 92, 10, "midrail")
    cyl(CREAM, "x", yw, 106, 4, -100, 92, 10, "handrail")
    sphere(CREAM, -95, yw, 106, 5, label="rail_knob")
    cyl(RUBBER, "z", -98, s * 248, 6, -24, 100, 10, "corner_bumper")

# name plate on the outer wall (lettering = text component)
box(CREAM, -103, -118, 42, -100.2, 118, 90, "name_plate")
for z0, z1 in ((38, 42), (90, 94)):
    box(ORANGE, -103.5, -122, z0, -100.2, 122, z1, "name_frame")
for y0, y1 in ((-122, -118), (118, 122)):
    box(ORANGE, -103.5, y0, 38, -100.2, y1, 94, "name_frame")

# ============================================================================================== suspension frame
for s in (-1, 1):
    ym = s * 215
    box(ORANGE, -104, ym - 8, 0, -86, ym + 8, 206, "mast")
    box(ORANGE, -104, ym - 8, 190, 50, ym + 8, 206, "arm")
    box(CREAM, -106, ym - 10, 186, -84, ym + 10, 208, "mast_knee")        # corner block of the stirrup
    box(YELLOW, -104.6, ym - 8.6, 28, -85.4, ym + 8.6, 40, "mast_band")   # yellow band at the mast base
    for z in (120, 160):                                                  # hex bolt heads on the outer face
        for dy in (-4, 4):
            cyl(DARK, "x", ym + dy, z, 1.6, -105.5, -104, 6, "bolt")
    box(DARK, 8, ym - 12, 190, 50, ym + 12, 238, "hoist")
    box(CREAM, 50, ym - 9, 196, 51, ym + 9, 232, "hoist_plate")
    for z in (204, 212, 220):
        box(DARK, 51, ym - 6, z, 51.6, ym + 6, z + 3, "hoist_vent")
    box(YELLOW, 8, ym - 12.6, 226, 50, ym + 12.6, 232, "hoist_stripe")
    cyl(DARK, "z", 29, ym, 5, 238, 241, 10, "beacon_base")
    sphere(AMBER, 29, ym, 247, 7, label="beacon")
    cyl(STEEL, "z", 29, ym, 1.8, 241, 382, 8, "wire_rope")
    box(DARK, -100, ym - 5, 206, -90, ym + 5, 214, "rope_bracket")
    cyl(STEEL, "z", -95, ym, 1.5, 214, 382, 8, "safety_rope")
    for x in (29, -95):                                                   # sheave blocks where the ropes enter the yoke
        box(DARK, x - 7, ym - 9, 380, x + 7, ym + 9, 392, "yoke_sheave")
        cyl(CREAM, "y", x, 386, 4.5, ym - 10, ym + 10, 10, "yoke_sheave")
    cyl(LAMP, "x", ym, 198, 7, 50, 64, 10, "work_light")
    cyl(LENS, "x", ym, 198, 5.5, 64, 65, 10, "work_light_lens")
    cyl(CREAM, "z", -83, ym, 2, 112, 150, 8, "grab_handle")
    for z in (114, 148):
        box(CREAM, -86, ym - 2, z - 2, -83, ym + 2, z + 2, "grab_handle")
# spreader yoke: rectangular orange frame the four ropes hang from (nothing above it)
for x0, x1, y0, y1 in ((-102, -88, -222, 222), (22, 36, -222, 222), (-102, 36, -222, -208), (-102, 36, 208, 222)):
    box(ORANGE, x0, y0, 390, x1, y1, 410, "yoke")
for x in (-95, 29):
    box(YELLOW, x - 7.6, -222.6, 396, x + 7.6, 222.6, 404, "yoke_band")  # yellow bands along the long beams
box(CREAM, -40, -12, 408, -26, 12, 414, "yoke_eye")                     # lifting lug on top
ring(CREAM, "y", -33, 422, 5, 10, -3, 3, 12, "yoke_eye")
cyl(ORANGE, "y", -95, 200, 3.5, -207, 207, 10, "cross_tube")
cyl(WATER, "z", -104.5, -75, 3, -40, 50, 8, "water_pipe")                # pump line up the outer face
box(ORANGE, -107, -78, 48, -102, -72, 56, "pipe_elbow")
for z in (-20, 20):
    box(DARK, -106, -79, z - 2, -100, -71, z + 2, "pipe_bracket")

# ============================================================================================== shop screen housing
box(DARK, -98, -200, 84, -90, -80, 182, "screen_back")
box(DARK, -90, -200, 170, -85, -80, 182, "screen_bezel")
box(DARK, -90, -200, 84, -85, -80, 90, "screen_bezel")
box(DARK, -90, -200, 90, -85, -195, 170, "screen_bezel")
box(DARK, -90, -85, 90, -85, -80, 170, "screen_bezel")
box("CarGlass", -90, -195, 90, -89.6, -85, 170, "screen_recess")
box(ORANGE, -98, -202, 182, -80, -78, 188, "screen_hood")
box(CREAM, -85, -198, 86, -84.4, -82, 88.5, "screen_trim")
sphere(AMBER, -84, -90, 191, 3, label="screen_lamp")

# ============================================================================================== control console
box(DARK, -90, 120, 0, -56, 180, 60, "console")
box(TEAL, -90, 115, 60, -50, 185, 96, "console")
extrude(CREAM, [(-92, 96), (-92, 102), (-50, 102), (-46, 98), (-46, 96)], "y", 113, 187, "console")
for y in (130, 170):                                                    # UP / DOWN button bezels (+X face)
    ring(CREAM, "x", y, 78, 9, 13, -50, -47, 16, "console")
    cyl(DARK, "x", y, 78, 8.8, -50, -49.5, 16, "console")
ring(YELLOW, "z", -72, 150, 8.5, 12, 102, 103.5, 16, "console")         # e-stop collar
cyl(RED, "z", -72, 150, 8, 102, 108, 12, "console")
for y, mat in ((164, AMBER), (172, LENS), (180, RED)):                  # indicator lamps
    cyl(mat, "z", -82, y, 2.5, 102, 105, 8, "console")
box(DARK, -84, 118, 102, -78, 128, 103, "console")                     # label plate

# ============================================================================================== fittings along the walls
box(DARK, -90, -62, 0, -80.5, 62, 3, "tank")                            # flat water tank, outer wall
box(WATER, -89.5, -60, 3, -81, 60, 52, "tank")
for y in (-48, 48):
    box(CREAM, -90, y - 2, 0, -80, y + 2, 54, "tank")
cyl(ORANGE, "z", -85, 0, 5, 52, 57, 10, "tank")
box(CREAM, -81, -3, 8, -80.6, 3, 48, "tank")
cyl(RED, "z", -85, -75, 5, 2, 40, 10, "extinguisher")                   # fire extinguisher
cyl(DARK, "z", -85, -75, 2, 40, 48, 8, "extinguisher")
box(DARK, -90, -78, 20, -84, -72, 24, "extinguisher")
box(CREAM, -90, 70, 70, -84, 100, 92, "first_aid")                      # first-aid box
box(RED, -84, 83.5, 74, -83.4, 86.5, 88, "first_aid")
box(RED, -84, 78, 79.5, -83.4, 92, 82.5, "first_aid")
for x in (-70, -48):                                                    # buckets, -Y wall
    bucket(CREAM, x, -230.5, 0, 30, 8.5, 9.5, "bucket")
box(ORANGE, -80, 221, 0, -20, 239, 22, "toolbox")                       # toolbox, +Y wall
for x in (-70, -34):
    box(DARK, x, 220.5, 10, x + 4, 221, 18, "toolbox")
cyl(CREAM, "x", 230, 25, 1.5, -60, -40, 8, "toolbox")
for x in (-60, -40):
    box(CREAM, x - 1, 229, 22, x + 1, 231, 25, "toolbox")
for x in (0, 15, 30):                                                   # squeegees hanging on the mid rail
    cyl(STEEL, "z", x, 234, 1.2, 18, 86, 8, "squeegee")
    box(RUBBER, x - 11, 232, 86, x + 11, 235.5, 90, "squeegee")
    cyl(CREAM, "y", x, 84, 1, 234, 240, 8, "squeegee")
cyl(WATER, "y", 60, 50, 15, 226, 238, 16, "hose_reel")                  # hose reel, +Y wall
cyl(CREAM, "y", 60, 50, 6, 224, 240, 10, "hose_reel")
box(DARK, 57, 238, 30, 63, 240, 70, "hose_reel")
cyl("Gold", "y", 60, 29, 3, 226, 234, 8, "hose_reel")

# ============================================================================================== under the floor
for x0, x1 in ((-92, -76), (76, 92)):
    box(DARK, x0, -240, -40, x1, 240, -25, "chassis")
for y in (-200, -100, 0, 100, 200):
    box(DARK, -76, y - 6, -38, 76, y + 6, -25, "chassis")
box(ORANGE, -40, -60, -58, 40, 60, -25, "pump")
for y in (-40, -20, 0, 20, 40):
    box(DARK, -40.6, y - 4, -52, 40.6, y + 4, -32, "pump_vent")
for s in (-1, 1):
    box(DARK, -98, s * 130, -55, -60, s * 230, -25, "locker")
    box(CREAM, -98.6, s * 175, -45, -98, s * 185, -35, "locker_latch")
for yc in (-200, -70, 70, 200):                                         # bumper rollers touching the facade
    box(DARK, 86, yc - 5, -34, 122, yc + 5, -22, "roller_arm")
    cyl(RUBBER, "y", 126, -28, 10, yc - 9, yc + 9, 12, "roller")
    cyl(STEEL, "y", 126, -28, 4, yc - 11, yc + 11, 8, "roller_hub")

# ============================================================================================== self-check
def overlaps(bb, x0, y0, z0, x1, y1, z1):
    return bb[0] < x1 and bb[3] > x0 and bb[1] < y1 and bb[4] > y0 and bb[2] < z1 and bb[5] > z0


LOW_OK = {"rib"}                                                     # intentionally on the floor, must stay <= 3 cm
CONSOLE = (-92, 110, -46, 190)                                       # x0, y0, x1, y1 footprint allowed by the GDD
bad = []
for label, bb in PARTS:
    if overlaps(bb, 90, -230, 0, 200, 230, 190):
        bad.append(f"open side: {label} {bb}")
    if overlaps(bb, -80, -220, 0.0, 80, 220, 1e9) and bb[5] > 0:   # anything rising above the floor area
        if label in LOW_OK and bb[5] <= 3:
            continue
        if label == "console" and bb[0] >= CONSOLE[0] and bb[1] >= CONSOLE[1] and bb[3] <= CONSOLE[2] and bb[4] <= CONSOLE[3]:
            continue
        if bb[2] >= 184:                                             # overhead (arms, hoists, ropes)
            continue
        bad.append(f"floor area: {label} {bb}")
    if bb[3] > 60 and bb[2] < -40:
        bad.append(f"hangs too low at the building side: {label} {bb}")
assert not bad, "\n".join(bad)
assert m.tri_count() <= 15000, m.tri_count()

m.write_glb(os.path.join(OUT, NAME + ".glb"))
mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf)) if os.path.exists(mf) else {"tiles": []}
d["props"] = sorted(set(d.get("props", [])) | {NAME})
json.dump(d, open(mf, "w"), indent=1)
print("gondola ok", m.tri_count(), "triangles,", len(PARTS), "parts, slots:", ", ".join(sorted(m.groups)))
