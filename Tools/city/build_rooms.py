"""Rooms for the tower's window interiors (Spider-Man style "pre-rendered room behind a flat window").
python Tools/city/build_rooms.py -> out/rooms/SM_Room_*.glb (vertex-coloured, toon palette).

Room space (cm): rx = right across the window (-160..160), ry = depth (window plane at -160, back wall at +160),
rz = up (floor -135, ceiling +135); one pane bay is 320 wide, a floor is 270 high. 02e_rooms.py places each room
with actor scale (-1, 1, 160/135) (Unreal's right-hand side when looking along +Y is -X; z stretched to a cube) and
bakes a cubemap from its centre; the glass shader traces the view ray through the same unit cube.
Materials: "Room" (vertex colour, unlit toon shading) and "Glow" (lamps, screens; brighter).
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meshkit as mk  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "rooms")
os.makedirs(OUT, exist_ok=True)
F, C, X, Y = -135.0, 135.0, 160.0, 160.0      # floor, ceiling, half width, half depth
rng = random.Random(3)


def col(m, c):
    m.color = tuple(c)


def bx(m, c, x0, y0, z0, x1, y1, z1, mat="Room"):
    col(m, c)
    m.box(min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1), mat, bottom=True)


def fl(h):
    return F + h


def shell(m, wall, floor, ceil, back=None, left=None, right=None):
    col(m, floor)
    m.quad("Room", (-X, -Y, F), (X, -Y, F), (X, Y, F), (-X, Y, F))
    col(m, ceil)
    m.quad("Room", (-X, Y, C), (X, Y, C), (X, -Y, C), (-X, -Y, C))
    col(m, back or wall)
    m.quad("Room", (-X, Y, F), (X, Y, F), (X, Y, C), (-X, Y, C))
    col(m, wall)
    m.quad("Room", (X, -Y, F), (-X, -Y, F), (-X, -Y, C), (X, -Y, C))
    col(m, left or wall)
    m.quad("Room", (-X, -Y, F), (-X, Y, F), (-X, Y, C), (-X, -Y, C))
    col(m, right or wall)
    m.quad("Room", (X, Y, F), (X, -Y, F), (X, -Y, C), (X, Y, C))
    bx(m, [c * 0.8 for c in wall], -X, Y - 2, F, X, Y, fl(10))          # skirting boards
    bx(m, [c * 0.8 for c in wall], -X, -Y, F, -X + 2, Y, fl(10))
    bx(m, [c * 0.8 for c in wall], X - 2, -Y, F, X, Y, fl(10))


def plant(m, x, y, s=1.0):
    bx(m, (0.62, 0.36, 0.22), x - 14 * s, y - 14 * s, F, x + 14 * s, y + 14 * s, fl(30 * s))
    col(m, (0.22, 0.55, 0.20))
    m.sphere(x, y, fl(62 * s), 30 * s, 36 * s, "Room")
    col(m, (0.30, 0.65, 0.25))
    m.sphere(x + 10 * s, y - 8 * s, fl(88 * s), 18 * s, 20 * s, "Room")


def picture(m, x0, x1, z0, z1, c, y=Y - 1):
    bx(m, (0.20, 0.16, 0.12), x0 - 3, y - 2, z0 - 3, x1 + 3, y, z1 + 3)
    bx(m, c, x0, y - 3, z0, x1, y - 2, z1)
    bx(m, [min(1, k * 1.3) for k in c], x0 + (x1 - x0) * 0.2, y - 3.5, z0 + (z1 - z0) * 0.3, x0 + (x1 - x0) * 0.55, y - 3, z1 - (z1 - z0) * 0.25)


def ceiling_light(m, x, y, w=60, d=60):
    bx(m, (1.0, 0.98, 0.88), x - w / 2, y - d / 2, C - 4, x + w / 2, y + d / 2, C, "Glow")


def chair(m, x, y, c, face=1):
    bx(m, c, x - 22, y - 22, fl(42), x + 22, y + 22, fl(48))
    bx(m, c, x - 22, y + face * 18, fl(48), x + 22, y + face * 22, fl(95))
    for dx in (-18, 18):
        for dy in (-18, 18):
            bx(m, (0.15, 0.15, 0.16), x + dx - 2, y + dy - 2, F, x + dx + 2, y + dy + 2, fl(42))


def office():
    m = mk.Mesh(); m.use_color = True
    shell(m, (0.93, 0.93, 0.90), (0.42, 0.48, 0.56), (0.95, 0.95, 0.93), back=(0.86, 0.89, 0.92))
    for gx in (-80, 80):                                        # ceiling grid lights
        for gy in (-60, 80):
            ceiling_light(m, gx, gy, 70, 40)
    for row_y in (-30, 90):                                     # two rows of desks with monitors + chairs
        bx(m, (0.85, 0.80, 0.70), -150, row_y - 35, fl(72), 150, row_y + 35, fl(76))
        for lx in (-145, 145):
            bx(m, (0.35, 0.36, 0.40), lx - 3, row_y - 33, F, lx + 3, row_y + 33, fl(72))
        bx(m, (0.62, 0.70, 0.78), -150, row_y + 33, fl(76), 150, row_y + 36, fl(118))   # partition
        for mx in (-90, 0, 90):
            bx(m, (0.10, 0.10, 0.12), mx - 26, row_y + 18, fl(88), mx + 26, row_y + 22, fl(122))
            bx(m, (0.35, 0.65, 0.90), mx - 23, row_y + 17, fl(91), mx + 23, row_y + 18, fl(119), "Glow")
            bx(m, (0.10, 0.10, 0.12), mx - 4, row_y + 20, fl(76), mx + 4, row_y + 24, fl(88))
            bx(m, (0.88, 0.88, 0.86), mx - 18, row_y - 5, fl(76), mx + 18, row_y + 5, fl(78))       # keyboard
            chair(m, mx, row_y - 55, (0.18, 0.20, 0.26), -1)
    bx(m, (0.98, 0.98, 0.98), -110, Y - 3, fl(110), 40, Y - 1, fl(200))           # whiteboard
    bx(m, (0.2, 0.4, 0.8), -90, Y - 4, fl(150), -40, Y - 3, fl(153))
    bx(m, (0.8, 0.2, 0.2), -80, Y - 4, fl(135), 10, Y - 3, fl(138))
    bx(m, (0.60, 0.62, 0.66), 95, Y - 50, F, 150, Y, fl(130))                     # filing cabinet
    for z in (30, 70, 110):
        bx(m, (0.45, 0.47, 0.5), 100, Y - 51, fl(z), 145, Y - 50, fl(z + 3))
    plant(m, -135, Y - 30, 1.2)
    col(m, (0.95, 0.95, 0.95)); m.prism(60, Y - 2, fl(205), fl(207), 14, 16, "Room", "Room")   # clock
    return m


def meeting():
    m = mk.Mesh(); m.use_color = True
    shell(m, (0.82, 0.86, 0.90), (0.35, 0.33, 0.38), (0.95, 0.95, 0.93), back=(0.30, 0.42, 0.55))
    ceiling_light(m, 0, 0, 180, 50)
    bx(m, (0.48, 0.32, 0.22), -100, -40, fl(72), 100, 80, fl(77))                 # table
    bx(m, (0.20, 0.20, 0.22), -10, 0, F, 10, 40, fl(72))
    for cx in (-70, 0, 70):
        chair(m, cx, -70, (0.12, 0.12, 0.14), -1)
        chair(m, cx, 110, (0.12, 0.12, 0.14), 1)
    bx(m, (0.08, 0.08, 0.09), -85, Y - 6, fl(105), 85, Y - 2, fl(200))           # big screen
    bx(m, (0.25, 0.55, 0.85), -80, Y - 7, fl(110), 80, Y - 6, fl(195), "Glow")
    bx(m, (0.95, 0.75, 0.25), -60, Y - 8, fl(130), -10, Y - 7, fl(175), "Glow")   # chart on the screen
    plant(m, 135, Y - 30, 1.1)
    plant(m, -135, Y - 30, 0.9)
    return m


def living():
    m = mk.Mesh(); m.use_color = True
    shell(m, (0.95, 0.86, 0.70), (0.62, 0.42, 0.26), (0.97, 0.95, 0.90), left=(0.78, 0.55, 0.45))
    bx(m, (0.70, 0.30, 0.25), -90, -20, F, 90, 90, fl(1.5))                        # rug
    bx(m, (0.25, 0.45, 0.65), -130, 100, fl(15), 110, Y - 5, fl(55))              # sofa seat
    bx(m, (0.22, 0.40, 0.60), -130, Y - 25, fl(55), 110, Y - 5, fl(100))           # back
    for ax_ in (-140, 110):
        bx(m, (0.22, 0.40, 0.60), ax_, 95, fl(15), ax_ + 30, Y - 5, fl(75))       # arms
    for px_ in (-80, -10, 50):
        bx(m, (0.95, 0.80, 0.40), px_, Y - 30, fl(55), px_ + 40, Y - 20, fl(90))  # cushions
    bx(m, (0.45, 0.30, 0.20), -60, 10, fl(40), 60, 60, fl(45))                     # coffee table
    for lx, ly in ((-55, 15), (55, 15), (-55, 55), (55, 55)):
        bx(m, (0.40, 0.26, 0.18), lx - 3, ly - 3, F, lx + 3, ly + 3, fl(40))
    bx(m, (0.95, 0.95, 0.95), -15, 25, fl(45), 15, 45, fl(60))                     # mug/vase
    bx(m, (0.50, 0.34, 0.22), -X, -80, F, -X + 40, 60, fl(190))                   # bookshelf on the left wall
    for shelf, z in enumerate((40, 85, 130, 175)):
        bx(m, (0.42, 0.28, 0.18), -X + 2, -78, fl(z), -X + 40, 58, fl(z + 3))
        yy = -75
        while yy < 50:
            w = rng.uniform(4, 9)
            bx(m, rng.choice([(0.8, 0.2, 0.2), (0.2, 0.4, 0.8), (0.9, 0.7, 0.2), (0.2, 0.6, 0.35), (0.9, 0.9, 0.85)]),
               -X + 6, yy, fl(z + 3), -X + 34, yy + w, fl(z + 3 + rng.uniform(25, 38)))
            yy += w + 0.5
    bx(m, (0.30, 0.22, 0.16), X - 45, -60, F, X - 2, 60, fl(50))                  # TV stand on the right wall
    bx(m, (0.06, 0.06, 0.07), X - 12, -70, fl(75), X - 6, 70, fl(155))
    bx(m, (0.30, 0.55, 0.85), X - 13, -65, fl(80), X - 12, 65, fl(150), "Glow")
    col(m, (0.2, 0.2, 0.2)); m.prism(-120, 60, F, fl(150), 3, 8, "Room", "Room")   # floor lamp
    col(m, (1.0, 0.92, 0.70)); m.prism(-120, 60, fl(150), fl(180), 20, 12, "Glow", "Glow", r_top=12)
    picture(m, -60, 40, fl(130), fl(190), (0.35, 0.6, 0.8))
    plant(m, 135, Y - 30)
    col(m, (1.0, 0.95, 0.80)); m.sphere(0, 20, C - 20, 22, 14, "Glow")              # ceiling lamp
    return m


def bedroom():
    m = mk.Mesh(); m.use_color = True
    shell(m, (0.78, 0.84, 0.95), (0.70, 0.55, 0.40), (0.97, 0.97, 0.97), back=(0.55, 0.62, 0.85))
    bx(m, (0.45, 0.32, 0.25), -100, -10, F, 100, Y - 5, fl(35))                    # bed frame
    bx(m, (0.96, 0.96, 0.94), -95, -5, fl(35), 95, Y - 8, fl(55))                  # mattress
    bx(m, (0.85, 0.40, 0.45), -97, -8, fl(55), 97, 95, fl(62))                     # blanket
    for px_ in (-80, 10):
        bx(m, (0.98, 0.98, 0.98), px_, Y - 50, fl(55), px_ + 70, Y - 15, fl(72))    # pillows
    bx(m, (0.45, 0.32, 0.25), -105, Y - 8, F, 105, Y - 1, fl(120))                 # headboard
    for nx_ in (-150, 110):
        bx(m, (0.55, 0.40, 0.30), nx_, Y - 45, F, nx_ + 40, Y - 5, fl(55))          # nightstands
        col(m, (1.0, 0.9, 0.7)); m.prism(nx_ + 20, Y - 25, fl(55), fl(90), 12, 10, "Glow", "Glow", r_top=7)
    bx(m, (0.92, 0.88, 0.80), -X, -150, F, -X + 60, -20, fl(210))                 # wardrobe on the left wall
    bx(m, (0.70, 0.62, 0.50), -X + 59, -86, fl(90), -X + 61, -84, fl(120))
    bx(m, (0.40, 0.55, 0.45), 20, -120, F, 140, -40, fl(1.5))                      # rug
    picture(m, -50, 50, fl(150), fl(200), (0.95, 0.75, 0.40))
    col(m, (1.0, 0.95, 0.85)); m.sphere(0, 30, C - 15, 25, 10, "Glow")
    return m


def bathroom():
    m = mk.Mesh(); m.use_color = True
    shell(m, (0.90, 0.95, 0.97), (0.85, 0.85, 0.88), (0.98, 0.98, 0.98))
    tile = (0.55, 0.78, 0.85)
    for wall in ("back", "left", "right"):                                         # tiled lower walls with grout lines
        for i in range(0, 13):
            for j in range(0, 6):
                a0 = -160 + i * 25
                z0 = F + j * 22
                c = tile if (i + j) % 2 else (0.62, 0.84, 0.90)
                if wall == "back":
                    bx(m, c, a0 + 1, Y - 1.5, z0 + 1, a0 + 24, Y - 0.5, z0 + 21)
                elif wall == "left":
                    bx(m, c, -X + 0.5, a0 + 1, z0 + 1, -X + 1.5, a0 + 24, z0 + 21)
                else:
                    bx(m, c, X - 1.5, a0 + 1, z0 + 1, X - 0.5, a0 + 24, z0 + 21)
    for i in range(-6, 7):                                                          # floor checker
        for j in range(-6, 7):
            if (i + j) % 2:
                bx(m, (0.30, 0.32, 0.38), i * 25 - 12, j * 25 - 12, F, i * 25 + 12, j * 25 + 12, F + 0.5)
    bx(m, (0.97, 0.97, 0.97), -150, Y - 80, F, 60, Y - 2, fl(55))                 # bathtub
    bx(m, (0.70, 0.88, 0.95), -140, Y - 72, fl(40), 50, Y - 10, fl(56))           # water
    bx(m, (0.85, 0.85, 0.88), -150, Y - 85, fl(195), 60, Y - 83, fl(198))         # curtain rail
    bx(m, (0.95, 0.55, 0.60), -150, Y - 86, fl(100), -100, Y - 82, fl(195))       # shower curtain
    bx(m, (0.98, 0.98, 0.98), X - 60, -40, F, X - 15, 10, fl(40))                 # toilet bowl
    bx(m, (0.98, 0.98, 0.98), X - 25, -45, fl(40), X - 2, 15, fl(80))             # tank
    bx(m, (0.92, 0.92, 0.94), X - 62, -42, fl(40), X - 15, 12, fl(43))            # seat
    bx(m, (0.95, 0.93, 0.88), -X, -110, F, -X + 50, -30, fl(85))                  # vanity
    bx(m, (0.98, 0.98, 0.98), -X + 5, -100, fl(85), -X + 45, -40, fl(92))         # sink
    bx(m, (0.75, 0.90, 0.98), -X + 0.5, -105, fl(110), -X + 2, -35, fl(190), "Glow")   # mirror
    bx(m, (0.85, 0.85, 0.88), -X + 2, -72, fl(92), -X + 25, -68, fl(110))         # tap
    bx(m, (0.30, 0.65, 0.85), X - 3, 50, fl(100), X - 1, 110, fl(160))            # towel
    bx(m, (0.85, 0.85, 0.88), X - 5, 45, fl(160), X - 1, 115, fl(163))
    col(m, (1.0, 1.0, 0.95)); m.sphere(0, 0, C - 10, 20, 8, "Glow")
    return m


def kitchen():
    m = mk.Mesh(); m.use_color = True
    shell(m, (0.97, 0.93, 0.82), (0.60, 0.62, 0.66), (0.98, 0.98, 0.97), back=(0.95, 0.90, 0.75))
    cab, top = (0.35, 0.60, 0.55), (0.92, 0.90, 0.86)
    bx(m, cab, -150, Y - 60, F, 90, Y, fl(88))                                     # base cabinets along the back
    bx(m, top, -152, Y - 62, fl(88), 92, Y, fl(92))
    bx(m, cab, -X, -60, F, -X + 60, Y - 60, fl(88))                               # L along the left wall
    bx(m, top, -X, -62, fl(88), -X + 62, Y - 60, fl(92))
    for i in range(6):
        bx(m, (0.28, 0.50, 0.46), -150 + i * 40, Y - 61, fl(10), -150 + i * 40 + 38, Y - 60, fl(80))   # doors
    bx(m, cab, -150, Y - 35, fl(150), 90, Y, fl(220))                             # wall cabinets
    bx(m, (0.08, 0.08, 0.09), -40, Y - 55, fl(92), 20, Y - 5, fl(93))             # hob
    for hx, hy in ((-25, Y - 40), (5, Y - 40), (-25, Y - 18), (5, Y - 18)):
        bx(m, (0.6, 0.15, 0.1), hx - 6, hy - 6, fl(93), hx + 6, hy + 6, fl(93.5), "Glow")
    bx(m, (0.85, 0.87, 0.9), -X + 10, 0, fl(88), -X + 50, 60, fl(93))             # sink
    bx(m, (0.92, 0.94, 0.96), 100, Y - 70, F, 155, Y - 2, fl(200))                # fridge
    bx(m, (0.7, 0.72, 0.75), 102, Y - 71, fl(110), 104, Y - 70, fl(170))
    bx(m, (0.62, 0.42, 0.28), 0, -100, fl(72), 110, -20, fl(76))                  # table
    for lx, ly in ((5, -95), (105, -95), (5, -25), (105, -25)):
        bx(m, (0.5, 0.33, 0.22), lx - 3, ly - 3, F, lx + 3, ly + 3, fl(72))
    chair(m, 55, -130, (0.85, 0.45, 0.25), -1)
    col(m, (0.9, 0.2, 0.2)); m.sphere(40, -60, fl(82), 7, 6, "Room")              # apples on the table
    col(m, (0.95, 0.75, 0.1)); m.sphere(55, -55, fl(81), 6, 5, "Room")
    col(m, (0.2, 0.2, 0.2)); m.prism(55, -60, fl(170), C, 1.5, 6, "Room", "Room")  # pendant lamp
    col(m, (1.0, 0.9, 0.7)); m.prism(55, -60, fl(150), fl(170), 25, 12, "Glow", "Glow", r_top=6)
    return m


ROOMS = {"Office": office, "Meeting": meeting, "Living": living, "Bedroom": bedroom, "Bathroom": bathroom, "Kitchen": kitchen}
for name, fn in ROOMS.items():
    mesh = fn()
    mesh.write_glb(os.path.join(OUT, f"SM_Room_{name}.glb"))
    print(name, mesh.tri_count(), "triangles")
