"""Exposed structure for OUR tower: corner piers, a column on every pane joint, a beam on every floor.
python Tools/city/build_tower_frame.py -> out/SM_TowerFrame_Base.glb + SM_TowerFrame_Seg.glb (placed by 06_level).

Must match 06_level.py: tower x 0..2320, y -1160..1160; glass panes on a 320 cm pitch (front/back joints at
y = -960 + 320k, sides at x = 200 + 320k) and 270 cm rows starting at z = 540. Columns and beams are exactly one frame
joint wide (20 cm), so they never hide cleanable glass; they stand 30 cm proud of the facade (the rope rail is 40 cm out,
hanging players ~70 cm). Segments are 9720 cm tall (18 floors), placed end to end up the shaft.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
W, H = 2320.0, 1160.0
OUT_D, IN_D = 30.0, 5.0              # proud of the face / sunk into it
JW = 10.0                            # half joint width
PIER = 212.0                         # corner pier width along each face (corner -> first pane joint + half joint)
SEG = 9720.0


def segment(base):
    m = mk.Mesh()
    b = lambda x0, y0, z0, x1, y1, z1, mat="Pier": m.box(min(x0, x1), min(y0, y1), z0, max(x0, x1), max(y0, y1), z1, mat, bottom=True)
    for cx, sx in ((0.0, -1), (W, 1)):                       # corner piers (L-shaped blocks proud of both faces)
        for cy, sy in ((-H, -1), (H, 1)):
            b(cx + sx * OUT_D, cy + sy * OUT_D, 0, cx - sx * PIER, cy - sy * PIER, SEG)
    for y in (-640.0, -320.0, 0.0, 320.0, 640.0):           # columns on every pane joint, front + back
        z0 = 1890.0 if (base and -1060 < y < -340) else 0.0    # the five-floor entrance (y -1160..-300) stays open
        b(-OUT_D, y - JW, z0, IN_D, y + JW, SEG)
        b(W - IN_D, y - JW, 0, W + OUT_D, y + JW, SEG)
    for x in (520.0, 840.0, 1160.0, 1480.0, 1800.0):        # columns on every pane joint, sides
        b(x - JW, -H - OUT_D, 0, x + JW, -H + IN_D, SEG)
        b(x - JW, H - IN_D, 0, x + JW, H + OUT_D, SEG)
    z = 810.0 if base else 0.0                               # beams on every floor (pane row joints 540 + 270k), not across the entrance
    while z < SEG:
        b(-OUT_D, -H + PIER, z - JW, IN_D, H - PIER, z + JW, "Beam")
        b(W - IN_D, -H + PIER, z - JW, W + OUT_D, H - PIER, z + JW, "Beam")
        b(PIER, -H - OUT_D, z - JW, W - PIER, -H + IN_D, z + JW, "Beam")
        b(PIER, H - IN_D, z - JW, W - PIER, H + OUT_D, z + JW, "Beam")
        z += 270.0
    return m


segment(True).write_glb(os.path.join(OUT, "SM_TowerFrame_Base.glb"))
segment(False).write_glb(os.path.join(OUT, "SM_TowerFrame_Seg.glb"))
mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf))
d["props"] = sorted(set(d.get("props", [])) | {"SM_TowerFrame_Base", "SM_TowerFrame_Seg"})
json.dump(d, open(mf, "w"), indent=1)
print("tower frame ok")
