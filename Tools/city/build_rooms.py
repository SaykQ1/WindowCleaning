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


def new(wall, floor, ceil=(0.97, 0.97, 0.95), **kw):
    m = mk.Mesh(); m.use_color = True
    shell(m, wall, floor, ceil, **kw)
    return m


def shelf_with_items(m, x0, x1, y_back, depth, z, colors):
    bx(m, (0.45, 0.30, 0.20), x0, y_back - depth, fl(z), x1, y_back, fl(z + 3))
    x = x0 + 3
    while x < x1 - 8:
        w = rng.uniform(5, 14)
        bx(m, rng.choice(colors), x, y_back - depth + 3, fl(z + 3), x + w, y_back - 3, fl(z + 3 + rng.uniform(12, 30)))
        x += w + rng.uniform(1, 6)


def exec_office():
    m = new((0.86, 0.80, 0.70), (0.45, 0.30, 0.22), back=(0.35, 0.28, 0.24))
    ceiling_light(m, 0, 20, 120, 40)
    bx(m, (0.32, 0.20, 0.14), -110, 30, fl(72), 110, 100, fl(78))               # big desk
    bx(m, (0.28, 0.18, 0.12), -110, 90, F, 110, 100, fl(72))
    bx(m, (0.08, 0.08, 0.09), -30, 75, fl(78), 30, 80, fl(115)); bx(m, (0.3, 0.6, 0.9), -27, 74, fl(81), 27, 75, fl(112), "Glow")
    bx(m, (0.10, 0.10, 0.12), -35, 115, fl(45), 35, 150, fl(52)); bx(m, (0.10, 0.10, 0.12), -35, 145, fl(52), 35, 152, fl(130))   # leather chair
    for cx in (-60, 60):
        chair(m, cx, -20, (0.55, 0.20, 0.18), -1)
    for z in (40, 90, 140):
        shelf_with_items(m, -150, -60, Y, 30, z, [(0.8, 0.7, 0.4), (0.3, 0.2, 0.15), (0.7, 0.1, 0.1), (0.9, 0.9, 0.85)])
    bx(m, (0.85, 0.70, 0.20), 70, Y - 3, fl(150), 120, Y - 2, fl(190))           # framed diploma
    bx(m, (0.20, 0.45, 0.30), X - 2, -100, fl(120), X - 1, 20, fl(180))          # world map on the side
    plant(m, 135, -120, 1.3)
    return m


def reception():
    m = new((0.92, 0.90, 0.86), (0.80, 0.78, 0.74), back=(0.20, 0.45, 0.60))
    for x in (-80, 0, 80):
        ceiling_light(m, x, 40, 30, 30)
    bx(m, (0.95, 0.95, 0.95), -100, 40, F, 100, 90, fl(105))                    # reception counter
    bx(m, (0.20, 0.45, 0.60), -100, 38, fl(20), 100, 40, fl(95))
    bx(m, (0.98, 0.85, 0.30), -60, Y - 2, fl(160), 60, Y - 1, fl(200), "Glow")   # company logo
    bx(m, (0.98, 0.85, 0.30), -20, Y - 3, fl(140), 20, Y - 2, fl(215), "Glow")
    for sx in (-140, 90):                                                        # waiting sofas
        bx(m, (0.85, 0.35, 0.25), sx, -120, fl(10), sx + 50, -20, fl(45))
        bx(m, (0.85, 0.35, 0.25), sx + (0 if sx < 0 else 40), -120, fl(45), sx + (10 if sx < 0 else 50), -20, fl(85))
    bx(m, (0.25, 0.25, 0.28), -20, -100, fl(35), 20, -40, fl(40))                # magazine table
    bx(m, (0.9, 0.3, 0.3), -15, -90, fl(40), 5, -70, fl(41)); bx(m, (0.3, 0.5, 0.9), -5, -65, fl(40), 15, -50, fl(41))
    plant(m, -135, 130, 1.4); plant(m, 135, 130, 1.4)
    return m


def cafeteria():
    m = new((0.98, 0.92, 0.78), (0.55, 0.58, 0.60), back=(0.90, 0.55, 0.35))
    for x in (-80, 0, 80):
        col(m, (1.0, 0.9, 0.6)); m.prism(x, 0, fl(220), C, 1, 6, "Room"); m.prism(x, 0, fl(205), fl(220), 22, 12, "Glow", "Glow", r_top=5)
    bx(m, (0.85, 0.85, 0.88), -150, Y - 50, F, 150, Y, fl(100))                 # serving counter
    for x in range(-140, 150, 40):
        bx(m, rng.choice([(0.9, 0.5, 0.2), (0.3, 0.7, 0.3), (0.9, 0.8, 0.3), (0.7, 0.2, 0.2)]), x, Y - 45, fl(100), x + 30, Y - 15, fl(110))
    bx(m, (0.2, 0.2, 0.22), -140, Y - 3, fl(150), 140, Y - 2, fl(210)); bx(m, (0.95, 0.9, 0.7), -130, Y - 4, fl(155), 130, Y - 3, fl(205), "Glow")   # menu board
    for tx in (-90, 60):
        for ty in (-90, 10):
            bx(m, (0.95, 0.95, 0.95), tx - 30, ty - 25, fl(72), tx + 30, ty + 25, fl(75)); bx(m, (0.6, 0.6, 0.6), tx - 3, ty - 3, F, tx + 3, ty + 3, fl(72))
            for dx in (-40, 40):
                bx(m, (0.20, 0.55, 0.75), tx + dx - 12, ty - 12, fl(42), tx + dx + 12, ty + 12, fl(46))
    return m


def server_room():
    m = new((0.30, 0.32, 0.36), (0.40, 0.42, 0.45), (0.25, 0.26, 0.30))
    for x in (-60, 60):
        bx(m, (0.6, 0.85, 1.0), x - 10, -150, C - 3, x + 10, 150, C, "Glow")
    for rx in (-130, -40, 50):                                                   # rack rows
        bx(m, (0.08, 0.08, 0.10), rx, -60, F, rx + 70, 140, fl(210))
        for k in range(14):
            for j in range(5):
                c = rng.choice([(0.1, 1.0, 0.3), (0.2, 0.5, 1.0), (1.0, 0.6, 0.1), (0.05, 0.05, 0.06)])
                bx(m, c, rx + 5 + j * 12, -61, fl(15 + k * 14), rx + 9 + j * 12, -60.5, fl(18 + k * 14), "Glow")
    bx(m, (0.9, 0.85, 0.2), -150, -100, F, 150, -95, F + 0.5)                     # yellow floor line
    return m


def kids_room():
    m = new((0.70, 0.88, 0.75), (0.85, 0.75, 0.55), back=(0.98, 0.80, 0.55))
    bx(m, (0.95, 0.40, 0.40), -150, 40, F, -40, Y - 5, fl(40)); bx(m, (0.98, 0.98, 0.98), -145, 45, fl(40), -45, Y - 10, fl(52))
    bx(m, (0.40, 0.60, 0.95), -145, 45, fl(52), -45, 100, fl(57)); bx(m, (0.95, 0.40, 0.40), -150, Y - 8, F, -40, Y - 2, fl(95))
    for i, c in enumerate([(0.9, 0.2, 0.2), (0.2, 0.5, 0.9), (0.95, 0.8, 0.1), (0.2, 0.7, 0.3)]):   # toy blocks
        bx(m, c, 20 + i * 22, -60 + (i % 2) * 15, F, 38 + i * 22, -42 + (i % 2) * 15, fl(18))
    bx(m, (0.95, 0.8, 0.1), 50, -15, fl(18), 68, 3, fl(36))
    col(m, (0.9, 0.3, 0.2)); m.sphere(-20, -110, fl(15), 15, 15, "Room")           # ball
    bx(m, (0.98, 0.98, 0.95), 60, Y - 40, F, 150, Y - 2, fl(70))                   # toy chest
    col(m, (0.65, 0.45, 0.30)); m.sphere(100, Y - 25, fl(85), 16, 15, "Room"); m.sphere(100, Y - 25, fl(105), 11, 10, "Room")   # teddy bear
    for i in range(7):                                                            # stars on the wall
        bx(m, (1.0, 0.9, 0.3), -120 + i * 38, Y - 1.5, fl(170 + (i % 3) * 18), -110 + i * 38, Y - 1, fl(180 + (i % 3) * 18), "Glow")
    bx(m, (0.3, 0.75, 0.95), 50, -150, F, 150, 0, F + 1)                          # play mat
    return m


def dining():
    m = new((0.82, 0.70, 0.62), (0.55, 0.38, 0.25), back=(0.45, 0.25, 0.25))
    bx(m, (0.40, 0.25, 0.16), -110, -50, fl(74), 110, 60, fl(80))
    for lx in (-100, 100):
        for ly in (-40, 50):
            bx(m, (0.35, 0.22, 0.14), lx - 4, ly - 4, F, lx + 4, ly + 4, fl(74))
    for cx in (-70, 0, 70):
        chair(m, cx, -85, (0.35, 0.22, 0.14), -1); chair(m, cx, 95, (0.35, 0.22, 0.14), 1)
    for px_ in (-60, 0, 60):
        col(m, (0.98, 0.98, 0.98)); m.prism(px_, 0, fl(80), fl(81), 12, 12, "Room", "Room")   # plates
    col(m, (1.0, 0.9, 0.6)); m.sphere(0, 5, fl(150), 30, 12, "Glow")                       # chandelier
    bx(m, (0.85, 0.72, 0.40), -X + 1, -60, fl(120), -X + 2, 60, fl(190))                     # mirror/painting
    bx(m, (0.30, 0.18, 0.12), X - 45, -100, F, X - 2, 100, fl(90))                           # sideboard
    col(m, (0.3, 0.6, 0.3)); m.sphere(X - 25, 0, fl(110), 18, 20, "Room")
    return m


def gym():
    m = new((0.85, 0.85, 0.88), (0.18, 0.18, 0.20), back=(0.95, 0.40, 0.25))
    for x in (-80, 80):
        ceiling_light(m, x, 0, 50, 200)
    bx(m, (0.80, 0.92, 0.98), -150, Y - 2, fl(30), 150, Y - 1, fl(200), "Glow")   # mirror wall
    for tx in (-110, 10):                                                         # treadmills
        bx(m, (0.15, 0.15, 0.17), tx, -40, F, tx + 60, 90, fl(20)); bx(m, (0.25, 0.25, 0.28), tx + 5, 85, fl(20), tx + 55, 95, fl(130))
        bx(m, (0.3, 0.8, 0.4), tx + 15, 84, fl(110), tx + 45, 85, fl(125), "Glow")
    bx(m, (0.10, 0.10, 0.12), 100, -100, fl(40), 150, 60, fl(48))                 # bench
    for z in (60, 100):                                                           # dumbbell rack
        bx(m, (0.3, 0.3, 0.32), -150, -150, fl(z), -60, -120, fl(z + 3))
        for i in range(5):
            col(m, (0.1, 0.1, 0.1)); m.sphere(-140 + i * 18, -135, fl(z + 10), 6, 6, "Room")
    bx(m, (0.25, 0.45, 0.80), -40, -140, F, 60, -60, F + 1.5)                      # yoga mat
    col(m, (0.9, 0.3, 0.6)); m.sphere(110, -130, fl(30), 30, 30, "Room")            # gym ball
    return m


def library():
    m = new((0.55, 0.40, 0.30), (0.40, 0.25, 0.18), back=(0.40, 0.28, 0.20))
    books = [(0.7, 0.15, 0.12), (0.15, 0.3, 0.55), (0.2, 0.45, 0.25), (0.85, 0.75, 0.45), (0.45, 0.25, 0.4), (0.9, 0.88, 0.8)]
    for z in (10, 55, 100, 145, 190):
        shelf_with_items(m, -150, 150, Y, 35, z, books)
    for y0 in (-150, -50):
        for z in (10, 60, 110, 160):
            bx(m, (0.40, 0.28, 0.20), -X, y0, fl(z), -X + 30, y0 + 90, fl(z + 3))
            yy = y0 + 2
            while yy < y0 + 85:
                w = rng.uniform(4, 8)
                bx(m, rng.choice(books), -X + 2, yy, fl(z + 3), -X + 27, yy + w, fl(z + 3 + rng.uniform(25, 38)))
                yy += w + 0.5
    bx(m, (0.55, 0.15, 0.12), 40, -60, fl(15), 110, 10, fl(45)); bx(m, (0.55, 0.15, 0.12), 40, 5, fl(45), 110, 15, fl(100))   # armchair
    col(m, (0.2, 0.2, 0.2)); m.prism(130, -100, F, fl(140), 2.5, 6, "Room", "Room")
    col(m, (1.0, 0.85, 0.5)); m.prism(130, -100, fl(140), fl(165), 18, 10, "Glow", "Glow", r_top=10)
    bx(m, (0.6, 0.2, 0.15), -60, -130, F, 60, -20, F + 1.5)
    return m


def laundry():
    m = new((0.85, 0.92, 0.95), (0.75, 0.78, 0.80))
    ceiling_light(m, 0, 0, 120, 30)
    for i, x in enumerate((-140, -70, 0, 70)):                                    # washing machines
        bx(m, (0.96, 0.96, 0.97), x, Y - 65, F, x + 62, Y - 2, fl(90))
        col(m, (0.15, 0.25, 0.35)); m.prism(x + 31, Y - 66, fl(45), fl(46), 20, 16, "Room")
        bx(m, (0.40, 0.65, 0.85), x + 15, Y - 66.5, fl(30), x + 47, Y - 66, fl(60), "Glow")
    bx(m, (0.85, 0.85, 0.88), -150, -40, fl(185), 150, -38, fl(187))              # drying line
    for i in range(7):
        bx(m, rng.choice([(0.9, 0.3, 0.3), (0.3, 0.6, 0.9), (0.95, 0.9, 0.3), (0.95, 0.95, 0.95)]), -130 + i * 38, -41, fl(130), -105 + i * 38, -39, fl(185))
    bx(m, (0.70, 0.55, 0.35), 90, -150, F, 150, -90, fl(50))                      # basket
    return m


def music_room():
    m = new((0.30, 0.25, 0.35), (0.50, 0.32, 0.22), back=(0.55, 0.20, 0.25))
    bx(m, (0.05, 0.05, 0.06), -120, 30, fl(70), 40, 150, fl(100))                  # grand piano body
    bx(m, (0.05, 0.05, 0.06), -110, 40, fl(100), 30, 145, fl(102))
    bx(m, (0.98, 0.98, 0.98), -110, 25, fl(72), 30, 35, fl(76))                    # keys
    for k in range(20):
        bx(m, (0.05, 0.05, 0.05), -108 + k * 7, 26, fl(76), -105 + k * 7, 32, fl(78))
    for lx, ly in ((-110, 40), (30, 40), (-40, 140)):
        bx(m, (0.05, 0.05, 0.06), lx - 4, ly - 4, F, lx + 4, ly + 4, fl(70))
    bx(m, (0.05, 0.05, 0.06), -60, -10, fl(45), -10, 15, fl(52))                    # stool
    col(m, (0.75, 0.45, 0.2)); m.sphere(110, Y - 30, fl(60), 22, 30, "Room")        # guitar body
    bx(m, (0.45, 0.25, 0.12), 105, Y - 33, fl(85), 115, Y - 27, fl(160))
    for i in range(5):                                                              # acoustic panels / posters
        bx(m, rng.choice([(0.9, 0.7, 0.2), (0.2, 0.6, 0.8), (0.8, 0.3, 0.5)]), -150 + i * 62, Y - 2, fl(150), -105 + i * 62, Y - 1, fl(210))
    col(m, (1.0, 0.85, 0.6)); m.sphere(-40, 80, C - 25, 25, 10, "Glow")
    return m


def game_room():
    m = new((0.25, 0.22, 0.35), (0.30, 0.20, 0.30), back=(0.15, 0.15, 0.25))
    bx(m, (0.35, 0.22, 0.14), -90, -60, fl(60), 90, 60, fl(78))                     # pool table
    bx(m, (0.10, 0.50, 0.25), -80, -50, fl(78), 80, 50, fl(80))
    for i, c in enumerate([(0.9, 0.9, 0.9), (0.9, 0.2, 0.1), (0.95, 0.8, 0.1), (0.1, 0.3, 0.8), (0.1, 0.1, 0.1)]):
        col(m, c); m.sphere(-30 + i * 14, (i % 2) * 10, fl(83), 3, 3, "Room")
    for lx, ly in ((-85, -55), (85, -55), (-85, 55), (85, 55)):
        bx(m, (0.3, 0.2, 0.12), lx - 5, ly - 5, F, lx + 5, ly + 5, fl(60))
    col(m, (0.2, 0.9, 0.4)); m.prism(0, 0, fl(185), fl(195), 70, 4, "Glow", "Glow", r_top=60)   # table lamp
    for ax_ in (-140, -80):                                                         # arcade cabinets
        bx(m, (0.85, 0.15, 0.20), ax_, Y - 60, F, ax_ + 50, Y - 2, fl(180))
        bx(m, (0.3, 0.9, 1.0), ax_ + 5, Y - 61, fl(120), ax_ + 45, Y - 60, fl(165), "Glow")
        bx(m, (0.95, 0.85, 0.1), ax_ + 5, Y - 61, fl(168), ax_ + 45, Y - 60, fl(178), "Glow")
    bx(m, (1.0, 0.2, 0.6), 40, Y - 2, fl(170), 140, Y - 1, fl(200), "Glow")         # neon sign
    bx(m, (0.20, 0.45, 0.80), X - 50, -120, fl(15), X - 2, 80, fl(50))             # couch
    return m


def renovation():
    m = new((0.90, 0.88, 0.84), (0.60, 0.58, 0.55), back=(0.80, 0.72, 0.60))
    bx(m, (0.95, 0.95, 0.95), -150, -150, F, 150, 150, F + 0.5)                     # dust sheet
    bx(m, (0.70, 0.85, 0.95), -120, Y - 20, F, 120, Y - 18, fl(240))                # plastic sheet
    for lx in (-30, 30):                                                            # ladder
        bx(m, (0.75, 0.75, 0.78), lx - 3, -20, F, lx + 3, -14, fl(200))
    for z in range(30, 200, 35):
        bx(m, (0.75, 0.75, 0.78), -30, -20, fl(z), 30, -14, fl(z + 3))
    for i, c in enumerate([(0.9, 0.3, 0.3), (0.3, 0.6, 0.9), (0.95, 0.95, 0.95)]):   # paint buckets
        col(m, c); m.prism(80 + i * 25, -100, F, fl(30), 11, 10, "Room", "Room")
    bx(m, (0.55, 0.40, 0.25), -140, -140, F, -40, -90, fl(40))                      # boxes
    bx(m, (0.60, 0.45, 0.30), -130, -135, fl(40), -60, -95, fl(70))
    col(m, (1.0, 0.95, 0.8)); m.prism(0, 40, fl(230), C, 1, 6, "Room"); m.sphere(0, 40, fl(225), 8, 8, "Glow")   # bare bulb
    return m


ROOMS = {"Office": office, "Meeting": meeting, "Living": living, "Bedroom": bedroom, "Bathroom": bathroom, "Kitchen": kitchen,
         "ExecOffice": exec_office, "Reception": reception, "Cafeteria": cafeteria, "ServerRoom": server_room,
         "KidsRoom": kids_room, "Dining": dining, "Gym": gym, "Library": library, "Laundry": laundry,
         "MusicRoom": music_room, "GameRoom": game_room, "Renovation": renovation}
for name, fn in ROOMS.items():
    mesh = fn()
    mesh.write_glb(os.path.join(OUT, f"SM_Room_{name}.glb"))
    print(name, mesh.tri_count(), "triangles")
