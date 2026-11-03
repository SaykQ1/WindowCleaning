"""Toon car meshes for BP_Traffic (standard library only): python Tools/city/build_cars.py -> out/SM_Car.glb, SM_Taxi.glb.
Origin = centre of the car on the ground, forward = +X. Sedan body colour comes from per-instance custom data (M_CarBody)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
CM = 100.0


def b(m, x0, y0, z0, x1, y1, z1, mat):
    m.box(x0 * CM, y0 * CM, z0 * CM, x1 * CM, y1 * CM, z1 * CM, mat, bottom=True)


def car(body, taxi=False):
    m = mk.Mesh()
    L, W = 4.6, 1.86
    b(m, -L / 2, -W / 2, 0.32, L / 2, W / 2, 0.95, body)                         # lower body
    b(m, -L / 2 + 0.25, -W / 2 + 0.02, 0.95, L / 2 - 0.35, W / 2 - 0.02, 1.08, body)   # shoulder line
    b(m, -0.95, -W / 2 + 0.12, 1.08, 0.75, W / 2 - 0.12, 1.50, "CarGlass")       # cabin (windows)
    b(m, -0.85, -W / 2 + 0.16, 1.50, 0.65, W / 2 - 0.16, 1.56, body)             # roof
    for sx in (-1, 1):                                                           # wheels
        for sy in (-1, 1):
            cx, cy = sx * 1.45, sy * (W / 2 - 0.08)
            b(m, cx - 0.34, cy - 0.13, 0.0, cx + 0.34, cy + 0.13, 0.66, "CarTire")
    for sy in (-1, 1):                                                           # head + tail lights
        b(m, L / 2 - 0.02, sy * 0.62 - 0.2, 0.68, L / 2 + 0.02, sy * 0.62 + 0.2, 0.85, "CarHeadlight")
        b(m, -L / 2 - 0.02, sy * 0.62 - 0.2, 0.68, -L / 2 + 0.02, sy * 0.62 + 0.2, 0.85, "CarTaillight")
    b(m, L / 2 - 0.05, -0.6, 0.35, L / 2 + 0.05, 0.6, 0.55, "CarTire")          # bumpers
    b(m, -L / 2 - 0.05, -0.6, 0.35, -L / 2 + 0.05, 0.6, 0.55, "CarTire")
    if taxi:
        b(m, -0.3, -0.35, 1.56, 0.3, 0.35, 1.82, "TaxiSign")
        b(m, -L / 2 + 0.3, -W / 2 - 0.01, 0.55, L / 2 - 0.3, -W / 2 + 0.01, 0.62, "CarTire")   # checker stripe
        b(m, -L / 2 + 0.3, W / 2 - 0.01, 0.55, L / 2 - 0.3, W / 2 + 0.01, 0.62, "CarTire")
    return m


car("CarBody").write_glb(os.path.join(OUT, "SM_Car.glb"))
car("TaxiBody", taxi=True).write_glb(os.path.join(OUT, "SM_Taxi.glb"))
mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf))
d["props"] = sorted(set(d.get("props", [])) | {"SM_Car", "SM_Taxi"})
json.dump(d, open(mf, "w"), indent=1)
print("cars ok")
