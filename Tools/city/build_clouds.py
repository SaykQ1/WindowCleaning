"""Stylized cartoon cloud clusters for the cloud deck around the tower (BP_CloudField instances them, 06_level places).
python Tools/city/build_clouds.py -> out/SM_Cloud_0..5.glb (+ manifest "props").

Each cluster = a ring of big round puffs on a flat-ish base plus smaller puffs piled on top (fine icospheres, smooth
per-puff normals so the toon material M_ToonCloud gives every puff its own lit / shade split). Frame: origin at the
centre of the flat base (z = 0 = cloud bottom), about 400 m across and 100-180 m tall at scale 1; the level scales
instances 0.6-1.8. Single material slot "ToonCloud".
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
VARIANTS = 6
NAMES = []
for v in range(VARIANTS):
    rnd = random.Random(1000 + v)
    m = mk.Mesh()
    length = rnd.uniform(28000, 46000)         # cm, long axis (X)
    width = length * rnd.uniform(0.45, 0.7)
    # base ring: big puffs along an ellipse, centres a bit above the base so the bottom is cut flat
    n = rnd.randint(6, 9)
    tall = []
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-0.2, 0.2)
        cx, cy = math.cos(a) * length * 0.32, math.sin(a) * width * 0.32
        r = rnd.uniform(0.17, 0.24) * length
        rz = r * rnd.uniform(0.6, 0.75)
        m.sphere(cx, cy, rz * 0.45, r, rz, "ToonCloud", fine=True, flat_below=0.0)
        tall.append((cx, cy, r, rz))
    # core: one or two dominant puffs in the middle
    for k in range(rnd.randint(1, 2)):
        cx, cy = rnd.uniform(-0.12, 0.12) * length, rnd.uniform(-0.1, 0.1) * width
        r = rnd.uniform(0.26, 0.32) * length
        m.sphere(cx, cy, r * 0.5, r, r * 0.8, "ToonCloud", fine=True, flat_below=0.0)
    # top: small puffs piled on the upper half (cauliflower outline)
    for k in range(rnd.randint(4, 7)):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.0, 0.28)
        cx, cy = math.cos(a) * length * d, math.sin(a) * width * d
        r = rnd.uniform(0.1, 0.17) * length
        m.sphere(cx, cy, rnd.uniform(0.32, 0.5) * length, r, r * 0.85, "ToonCloud", fine=True, flat_below=0.0)
    name = f"SM_Cloud_{v}"
    m.write_glb(os.path.join(OUT, name + ".glb"))
    NAMES.append(name)
    print(name, m.tri_count(), "triangles")
mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf))
d["props"] = sorted(set(d.get("props", [])) | set(NAMES))
json.dump(d, open(mf, "w"), indent=1)
print("clouds ok")
