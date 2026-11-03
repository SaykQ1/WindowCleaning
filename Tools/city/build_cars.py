"""Toon vehicles for BP_Traffic (standard library only): python Tools/city/build_cars.py -> out/SM_<Vehicle>.glb.
Origin = centre of the vehicle on the ground, forward = +X, metres in the builder (written in cm).
Bodies are side profiles extruded across the width (hood slope, raked windscreen, trunk), a narrower glass greenhouse,
cylinder wheels with hub caps, lights, grille, mirrors, plates. Paint: "CarBody" slot = per-instance custom data colour
(M_CarBody); taxis / buses have fixed liveries.
VEHICLES[name] = half length (m): BP_Traffic uses it for following distance and stop lines (06_level reads it).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CM = 100.0


def P(x, y, z):
    return (x * CM, y * CM, z * CM)


def tri_out(m, mat, a, b, c, hint):
    """triangle oriented so its normal agrees with `hint` (a direction)."""
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if sum(n[i] * hint[i] for i in range(3)) < 0:
        b, c = c, b
    m.tri(mat, a, b, c)


def quad_out(m, mat, a, b, c, d, hint):
    tri_out(m, mat, a, b, c, hint)
    tri_out(m, mat, a, c, d, hint)


def extrude_y(m, mat, prof, y0, y1):
    """side profile [(x, z)...] extruded from y0 to y1 (m)."""
    poly = prof if mk.signed_area(prof) > 0 else prof[::-1]
    for a, b, c in mk.ear_clip(poly):
        tri_out(m, mat, P(a[0], y1, a[1]), P(b[0], y1, b[1]), P(c[0], y1, c[1]), (0, 1, 0))
        tri_out(m, mat, P(a[0], y0, a[1]), P(b[0], y0, b[1]), P(c[0], y0, c[1]), (0, -1, 0))
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    for i in range(len(poly)):
        (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % len(poly)]
        mx, mz = (x0 + x1) / 2 - cx, (z0 + z1) / 2 - cz
        ex, ez = x1 - x0, z1 - z0
        nx, nz = ez, -ex                                   # perpendicular in the x-z plane, pick the outward one
        if nx * mx + nz * mz < 0:
            nx, nz = -nx, -nz
        quad_out(m, mat, P(x0, y0, z0), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z0), (nx, 0, nz))


def box(m, mat, x0, y0, z0, x1, y1, z1):
    m.box(min(x0, x1) * CM, min(y0, y1) * CM, min(z0, z1) * CM, max(x0, x1) * CM, max(y0, y1) * CM, max(z0, z1) * CM, mat, bottom=True)


def wheel(m, x, y_in, y_out, r, z=None):
    """cylinder along Y (tyre) + hub cap disc on the outside."""
    z = r if z is None else z
    n = 14
    pts = [(x + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    extrude_y(m, "CarTire", pts, min(y_in, y_out), max(y_in, y_out))
    s = 1 if y_out > y_in else -1
    hub = [(x + r * 0.55 * math.cos(2 * math.pi * k / 10), z + r * 0.55 * math.sin(2 * math.pi * k / 10)) for k in range(10)]
    extrude_y(m, "CarHub", hub, y_out if s > 0 else y_out - 0.01, y_out + 0.01 if s > 0 else y_out)


def lights_and_trim(m, L, W, z_lamp, z_bumper, front_x=None, rear_x=None):
    fx = L / 2 if front_x is None else front_x
    rx = -L / 2 if rear_x is None else rear_x
    for s in (-1, 1):
        box(m, "CarHeadlight", fx - 0.04, s * (W / 2 - 0.12), z_lamp - 0.07, fx + 0.03, s * (W / 2 - 0.42), z_lamp + 0.07)
        box(m, "CarTaillight", rx - 0.03, s * (W / 2 - 0.08), z_lamp - 0.06, rx + 0.04, s * (W / 2 - 0.40), z_lamp + 0.08)
    box(m, "CarTrim", fx - 0.03, -0.35, z_lamp - 0.08, fx + 0.035, 0.35, z_lamp + 0.05)               # grille
    box(m, "CarTrim", fx - 0.05, -W / 2 + 0.05, z_bumper - 0.12, fx + 0.06, W / 2 - 0.05, z_bumper)  # bumpers
    box(m, "CarTrim", rx - 0.06, -W / 2 + 0.05, z_bumper - 0.12, rx + 0.05, W / 2 - 0.05, z_bumper)
    for x in (fx + 0.035, rx - 0.035):                                                              # plates
        box(m, "CarPlate", x - 0.01, -0.22, z_bumper + 0.02, x + 0.01, 0.22, z_bumper + 0.14)


def sedan(body="CarBody", taxi=False):
    m = mk.Mesh()
    L, W = 4.7, 1.82
    prof = [(-2.35, 0.32), (2.35, 0.32), (2.40, 0.58), (2.28, 0.80), (1.05, 0.93), (-1.75, 0.97), (-2.30, 0.90), (-2.40, 0.60)]
    extrude_y(m, body, prof, -W / 2, W / 2)
    green = [(1.05, 0.93), (0.20, 1.42), (-0.85, 1.44), (-1.75, 0.97)]
    extrude_y(m, "CarGlass", green, -W / 2 + 0.10, W / 2 - 0.10)
    box(m, body, -0.95, -W / 2 + 0.10, 1.42, 0.25, W / 2 - 0.10, 1.48)                               # roof skin
    for x0, x1, z1 in ((-0.32, -0.22, 1.43), (0.98, 1.06, 0.95)):                                   # B pillar, cowl
        box(m, body, x0, -W / 2 + 0.09, 0.92, x1, W / 2 - 0.09, z1)
    for s in (-1, 1):
        box(m, "CarTrim", 0.85, s * (W / 2), 0.88, 1.0, s * (W / 2 + 0.12), 0.98)                   # mirrors
        box(m, "CarTrim", -1.6, s * (W / 2 + 0.005), 0.42, 1.9, s * (W / 2 + 0.012), 0.45)          # sill line
        box(m, "CarTrim", -0.27, s * (W / 2 + 0.005), 0.45, -0.25, s * (W / 2 + 0.012), 0.93)       # door line
        for x in (-1.45, 1.45):
            wheel(m, x, s * (W / 2 - 0.15), s * (W / 2 + 0.03), 0.34)
    lights_and_trim(m, L, W, 0.70, 0.52)
    if taxi:
        box(m, "TaxiSign", -0.40, -0.32, 1.48, 0.25, 0.32, 1.72)
        box(m, "TaxiSignText", 0.25, -0.26, 1.53, 0.26, 0.26, 1.67)
        box(m, "TaxiSignText", -0.41, -0.26, 1.53, -0.40, 0.26, 1.67)
        for s in (-1, 1):                                                                           # checker band
            for i in range(26):
                if i % 2 == 0:
                    box(m, "CarTrim", -2.0 + i * 0.15, s * (W / 2 + 0.006), 0.60, -2.0 + (i + 1) * 0.15, s * (W / 2 + 0.013), 0.66)
    return m


def suv():
    m = mk.Mesh()
    L, W = 4.9, 1.95
    prof = [(-2.45, 0.42), (2.45, 0.42), (2.50, 0.70), (2.40, 1.05), (1.30, 1.18), (-2.40, 1.20), (-2.50, 0.75)]
    extrude_y(m, "CarBody", prof, -W / 2, W / 2)
    green = [(1.30, 1.18), (0.55, 1.78), (-2.25, 1.80), (-2.40, 1.20)]
    extrude_y(m, "CarGlass", green, -W / 2 + 0.10, W / 2 - 0.10)
    box(m, "CarBody", -2.28, -W / 2 + 0.10, 1.78, 0.55, W / 2 - 0.10, 1.84)
    box(m, "CarTrim", -2.0, -W / 2 + 0.2, 1.84, 0.3, -W / 2 + 0.25, 1.88)                           # roof rails
    box(m, "CarTrim", -2.0, W / 2 - 0.25, 1.84, 0.3, W / 2 - 0.2, 1.88)
    for x0, x1 in ((-0.55, -0.45), (-1.70, -1.60)):
        box(m, "CarBody", x0, -W / 2 + 0.09, 1.15, x1, W / 2 - 0.09, 1.79)
    for s in (-1, 1):
        box(m, "CarTrim", 1.05, s * (W / 2), 1.12, 1.2, s * (W / 2 + 0.13), 1.24)
        box(m, "CarTrim", -2.0, s * (W / 2 + 0.005), 0.42, 2.0, s * (W / 2 + 0.03), 0.62)           # cladding
        for x in (-1.55, 1.55):
            wheel(m, x, s * (W / 2 - 0.15), s * (W / 2 + 0.05), 0.40)
    lights_and_trim(m, L, W, 0.90, 0.62)
    return m


def van():
    m = mk.Mesh()
    L, W = 5.6, 2.05
    prof = [(-2.80, 0.42), (2.80, 0.42), (2.85, 0.75), (2.70, 1.10), (2.10, 1.35), (1.70, 2.35), (-2.80, 2.40)]
    extrude_y(m, "CarBody", prof, -W / 2, W / 2)
    green = [(2.10, 1.35), (1.75, 2.20), (1.20, 2.22), (1.20, 1.35)]                                  # cab windows
    extrude_y(m, "CarGlass", green, -W / 2 - 0.01, W / 2 + 0.01)
    for s in (-1, 1):
        box(m, "CarTrim", 1.10, s * (W / 2 + 0.005), 0.45, 1.13, s * (W / 2 + 0.012), 2.25)          # sliding door line
        box(m, "CarTrim", 1.75, s * (W / 2), 1.30, 1.92, s * (W / 2 + 0.16), 1.48)
        box(m, "VanStripe", -2.6, s * (W / 2 + 0.006), 1.20, 1.0, s * (W / 2 + 0.013), 1.45)
        for x in (-1.85, 1.85):
            wheel(m, x, s * (W / 2 - 0.15), s * (W / 2 + 0.04), 0.38)
    box(m, "CarTrim", -2.82, -0.02, 0.6, -2.80, 0.02, 2.3)                                           # rear door split
    lights_and_trim(m, L, W, 0.95, 0.62)
    return m


def bus():
    m = mk.Mesh()
    L, W = 12.0, 2.55
    prof = [(-6.0, 0.35), (6.0, 0.35), (6.05, 0.8), (5.95, 3.05), (-5.95, 3.10), (-6.05, 0.8)]
    extrude_y(m, "BusBody", prof, -W / 2, W / 2)
    for s in (-1, 1):
        box(m, "CarGlass", -5.6, s * (W / 2 + 0.005), 1.35, 5.6, s * (W / 2 + 0.015), 2.55)          # window band
        for x in range(-5, 6, 2):
            box(m, "BusBody", x - 0.06, s * (W / 2 + 0.006), 1.35, x + 0.06, s * (W / 2 + 0.02), 2.55)
        box(m, "BusStripe", -5.9, s * (W / 2 + 0.006), 0.95, 5.9, s * (W / 2 + 0.016), 1.18)
        for x in (-3.6, 4.0):
            wheel(m, x, s * (W / 2 - 0.20), s * (W / 2 + 0.04), 0.50)
    box(m, "CarGlass", 5.95, -W / 2 + 0.15, 1.2, 6.06, W / 2 - 0.15, 2.85)                           # windscreen
    box(m, "BusSign", 5.97, -0.9, 2.72, 6.07, 0.9, 2.98)                                             # destination sign
    box(m, "CarTrim", -3.0, -0.9, 3.10, 1.5, 0.9, 3.30)                                              # roof unit
    lights_and_trim(m, L, W, 0.85, 0.65, front_x=6.05, rear_x=-6.05)
    return m


VEHICLES = {"SM_Car": (sedan(), 2.45), "SM_Taxi": (sedan("TaxiBody", taxi=True), 2.45), "SM_Suv": (suv(), 2.55),
            "SM_Van": (van(), 2.9), "SM_Bus": (bus(), 6.1)}
for name, (mesh, _half) in VEHICLES.items():
    mesh.write_glb(os.path.join(OUT, name + ".glb"))
    print(name, mesh.tri_count(), "triangles")
mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf))
d["props"] = sorted(set(d.get("props", [])) | set(VEHICLES))
d["vehicles"] = {n: h for n, (_m, h) in VEHICLES.items()}
json.dump(d, open(mf, "w"), indent=1)
print("cars ok")
