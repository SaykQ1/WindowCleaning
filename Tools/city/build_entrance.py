"""Grand street entrance of OUR tower (front face, x = 0, building in +X), left of the gondola (gondola y -250..250).
python Tools/city/build_entrance.py -> out/SM_TowerEntranceGrand.glb (placed at the origin by 06_level, world coords).

Two granite pylons five floors tall on the frame lines, a deep canopy slab at the top of the door zone with a gold
fascia (06_level adds the name lettering), two revolving door drums + a glass door wall between them, wide granite
steps, planters with trees, flag poles and street bollards. Kept clear of: the gondola strip (y > -280), cleanable
glass (pylons sit on the corner pier / frame column lines y = -1160..-948 and y = -330..-310, canopy below the first
pane row at 5.4 m).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
m = mk.Mesh()


def b(x0, y0, z0, x1, y1, z1, mat):
    m.box(min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1), mat, bottom=True)


Y0, Y1 = -1160.0, -300.0                 # entrance span along the face (cm)
LOBBY_H = 1890.0                         # five floors
# pylons (granite, proud of the facade), fluted with gold reveals
for ya, yb in ((Y0 - 10, -948.0), (-345.0, Y1 + 5)):
    b(-160, ya, 0, 0, yb, LOBBY_H, "Granite")
    b(-175, ya - 10, LOBBY_H - 80, 0, yb + 10, LOBBY_H, "Granite")                    # capital
    for z in range(300, int(LOBBY_H) - 100, 300):
        b(-162, ya, z, -158, yb, z + 8, "Gold")
# canopy: deep slab over the doors, gold fascia, soffit lights
b(-520, Y0 + 40, 450, 0, Y1 - 15, 530, "Granite")
b(-524, Y0 + 40, 455, -518, Y1 - 15, 525, "Gold")
for y in range(int(Y0) + 120, int(Y1) - 60, 140):
    b(-480, y, 446, -80, y + 60, 450, "LampHead")
# canopy tie rods to the pylons
for y in (Y0 + 120, Y1 - 90):
    for k in range(10):
        t0, t1 = k / 10, (k + 1) / 10
        x0, z0 = -500 * (1 - t0), 530 + 600 * t0
        x1, z1 = -500 * (1 - t1), 530 + 600 * t1
        b(min(x0, x1) - 4, y - 4, min(z0, z1), max(x0, x1) + 4, y + 4, max(z0, z1) + 6, "Metal")
# revolving doors: glass drums with metal caps + a glass door wall
for cy in (-880.0, -470.0):
    m.prism(-120, cy, 0, 300, 140, 20, "CarGlass", "Metal")
    m.prism(-120, cy, 300, 330, 150, 20, "Metal", "Metal")
    m.prism(-120, cy, 0, 4, 150, 20, "Metal", "Metal")
    b(-123, cy - 3, 4, -117, cy + 3, 300, "Metal")                                        # centre post
    b(-260, cy - 3, 4, 20, cy + 3, 300, "CarGlass")                                       # door wings
    b(-123, cy - 140, 4, -117, cy + 140, 300, "CarGlass")
b(-40, -820, 0, -20, -530, 430, "CarGlass")                                               # glass wall between drums
for y in (-820, -722, -625, -530):
    b(-45, y - 4, 0, -15, y + 4, 430, "Metal")
# steps (three wide granite steps out to the sidewalk)
for i, h in enumerate((45.0, 30.0, 15.0)):
    b(-300 - i * 70, Y0 + 20, 0, 0, Y1 - 10, h, "Granite")
# planters with trees either side of the steps, bollards along the curb, flag poles
for py in (Y0 + 80, Y1 - 60):
    b(-620, py - 70, 0, -480, py + 70, 70, "Granite")
    b(-610, py - 60, 70, -490, py + 60, 72, "Grass")
    m.prism(-550, py, 72, 240, 9, 6, "Bark", "Bark")
    m.sphere(-550, py, 330, 115, 100, "TreesLight")
for k in range(9):
    y = Y0 + 40 + k * (Y1 - Y0 - 80) / 8
    m.prism(-760, y, 0, 95, 13, 10, "Metal", "Metal")
    m.sphere(-760, y, 95, 13, 13, "Metal")
for fy, col in ((Y0 + 30, "FlagRed"), (Y0 + 120, "FlagBlue"), (Y0 + 210, "FlagWhite")):
    m.prism(-700, fy, 0, 1300, 6, 8, "Metal", "Metal")
    m.sphere(-700, fy, 1305, 9, 9, "Gold")
    b(-700, fy - 2, 1050, -700 + 230, fy + 2, 1200, col)
m.write_glb(os.path.join(OUT, "SM_TowerEntranceGrand.glb"))
mf = os.path.join(OUT, "manifest.json")
d = json.load(open(mf))
d["props"] = sorted(set(d.get("props", [])) | {"SM_TowerEntranceGrand"})
json.dump(d, open(mf, "w"), indent=1)
print("entrance ok", m.tri_count(), "triangles")
