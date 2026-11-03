"""Streetscape / landscaping around the tower, written into the build_city tiles (standard library only).

Called by build_city.py after the parks: `landscape.build(sys.modules[__name__])`. Everything here is in METRES (world
X = east, Y = north) and converted to meshkit cm in the few geometry helpers at the top. Own rng (SEED) so the building
layout of build_city stays untouched.

Within R_FULL (500 m) of the tower: curbs, paving bands, tree pits + guards for the existing street trees, avenue trees,
planters with flowers, benches, bus shelters, newsstands, hot-dog carts with umbrellas, bike racks + bikes, info kiosks,
mailboxes, fire standpipes, cafe terraces with parasols. Out to R_LIGHT (1 km): curbs, trees, benches. Hand-built:
the tower plaza (fountain, lawn, seating steps, sculpture, cafe terrace, pocket park), Bryant Park (gravel paths, lawn
kerb, fountain, hedges, kiosks, movable chairs + tables, lamps), the Broadway pedestrian plazas with the TKTS red steps,
planted Park Ave medians. Nothing is placed on roadways or in the keep-clear zones (tower footprint, gondola strip, grand
entrance, player spawns); verify() asserts this over every footprint at the end.
"""
import math
import random

SEED = 2026
R_FULL, R_LIGHT = 500.0, 1000.0
SW = 4.5                                   # sidewalk width of the grid blocks (build_block default)
FLOWERS = ["FlowerRed", "FlowerYellow", "FlowerPink", "FlowerPurple", "FlowerWhite", "FlowerOrange"]
UMBRELLAS = ["UmbrellaRed", "UmbrellaYellow", "UmbrellaBlue", "UmbrellaGreen"]
CHAIRS = ["ChairYellow", "ChairRed", "ParkChair"]
BIKES = ["BikeRed", "BikeBlue", "BikeTeal"]
# strip frames: (ax, ay, nx, ny) = along the curb, inward (away from the roadway)
F_PX = (1, 0, 0, 1)      # along +x, inward +y
F_MX = (1, 0, 0, -1)     # along +x, inward -y
F_PY = (0, 1, 1, 0)      # along +y, inward +x
F_MY = (0, 1, -1, 0)     # along +y, inward -x


def _isect(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def _rect_dist(r):
    x0, y0, x1, y1 = r
    dx = max(x0, 0.0, -x1)
    dy = max(y0, 0.0, -y1)
    return math.hypot(dx, dy)


class Strip:
    """one sidewalk edge of a block: s runs along the curb from the start corner, t goes inward from the curb."""
    def __init__(self, sx, sy, F, L, d):
        self.sx, self.sy, self.F, self.L, self.d = sx, sy, F, L, d
        self.occ = []              # (s, half) along the strip
        self.smin, self.smax = 6.0, L - 6.0      # corners: signals, hydrants, bins live there

    def pt(self, s, t):
        ax, ay, nx, ny = self.F
        return self.sx + ax * s + nx * t, self.sy + ay * s + ny * t

    def rect(self, s0, s1, t0, t1):
        xs, ys = zip(*(self.pt(s, t) for s in (s0, s1) for t in (t0, t1)))
        return (min(xs), min(ys), max(xs), max(ys))

    def free(self, s, half):
        return self.smin <= s - half and s + half <= self.smax and all(abs(s - o) > half + oh for o, oh in self.occ)


class Landscape:
    def __init__(self, city):
        self.c = city
        self.CM = city.CM
        self.rng = random.Random(SEED)
        self.foot = []                  # (rect, tag) of every placed thing, for verify()
        self.tag = "misc"
        self.count = {}
        self.ave_x = [x for x, _n in city.AVES]
        tx0, ty0, tx1, ty1 = city.TOWER_RECT
        self.TOWER = (0.0, -11.6, 23.2, 11.6)
        # keep clear (m): tower footprint (+ frame piers), gondola strip, grand entrance + steps, player spawns (+2 m)
        self.KEEP = [(-0.6, -12.2, 23.8, 12.2), (-6.0, -5.0, 0.5, 5.0), (-9.0, -12.6, 0.5, -2.0), (-13.6, -11.4, -7.9, -2.5)]
        self.trees = [(x, y, r) for x, y, r in city.TREE_LOG if math.hypot(x, y) < R_LIGHT + 150]

    # ------------------------------------------------------------------ geometry (m -> cm), every call records a footprint
    def M(self, x, y):
        return self.c.tile_of(x, y)

    def _rec(self, rect, z0=0.0):
        """z0 >= 1 m = overhead (canopy, umbrella, roof): may hang over the curb, but never into a keep-clear zone."""
        self.foot.append((rect, self.tag if z0 < 1.0 else "over"))

    def box(self, x0, y0, z0, x1, y1, z1, mat, top=None):
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        CM = self.CM
        self.M((x0 + x1) / 2, (y0 + y1) / 2).box(x0 * CM, y0 * CM, z0 * CM, x1 * CM, y1 * CM, z1 * CM, mat, top)
        self._rec((x0, y0, x1, y1), z0)

    def fb(self, x, y, F, s0, s1, t0, t1, z0, z1, mat, top=None):
        """box in a local frame around (x, y): s along F.a, t along F.n."""
        ax, ay, nx, ny = F
        xs, ys = zip(*((x + ax * s + nx * t, y + ay * s + ny * t) for s in (s0, s1) for t in (t0, t1)))
        self.box(min(xs), min(ys), z0, max(xs), max(ys), z1, mat, top)

    def prism(self, x, y, z0, z1, r, n, mat, top=None, r_top=None):
        CM = self.CM
        self.M(x, y).prism(x * CM, y * CM, z0 * CM, z1 * CM, r * CM, n, mat, top, None if r_top is None else r_top * CM)
        self._rec((x - r, y - r, x + r, y + r), z0)

    def sphere(self, x, y, z, r, rz, mat):
        CM = self.CM
        self.M(x, y).sphere(x * CM, y * CM, z * CM, r * CM, rz * CM, mat)
        self._rec((x - r, y - r, x + r, y + r), z - rz)

    def slab(self, poly, z0, z1, mat, top=None):
        CM = self.CM
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        self.M(sum(xs) / len(xs), sum(ys) / len(ys)).polygon_slab([(x * CM, y * CM) for x, y in poly], z0 * CM, z1 * CM, top or mat, mat)
        self._rec((min(xs), min(ys), max(xs), max(ys)))

    def _quad_dir(self, m, mat, pts, want):
        """quad with its normal pointing along `want` (pts in m)."""
        a, b, c, d = pts
        u = [b[i] - a[i] for i in range(3)]
        v = [d[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(n[i] * want[i] for i in range(3)) < 0:
            a, b, c, d = a, d, c, b
        CM = self.CM
        m.quad(mat, *[(p[0] * CM, p[1] * CM, p[2] * CM) for p in (a, b, c, d)])

    def _tri_dir(self, m, mat, pts, want):
        a, b, c = pts
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(n[i] * want[i] for i in range(3)) < 0:
            b, c = c, b
        CM = self.CM
        m.tri(mat, *[(p[0] * CM, p[1] * CM, p[2] * CM) for p in (a, b, c)])

    def ring(self, x, y, z0, z1, ro, ri, n, mat):
        """annular wall (outer + inner faces + top), e.g. a fountain basin rim or a paving ring."""
        m = self.M(x, y)
        pts = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            (ca, sa), (cb, sb) = pts[k], pts[(k + 1) % n]
            rad = (ca + cb, sa + sb, 0.0)
            self._quad_dir(m, mat, [(x + ro * ca, y + ro * sa, z0), (x + ro * cb, y + ro * sb, z0), (x + ro * cb, y + ro * sb, z1), (x + ro * ca, y + ro * sa, z1)], rad)
            self._quad_dir(m, mat, [(x + ri * ca, y + ri * sa, z0), (x + ri * cb, y + ri * sb, z0), (x + ri * cb, y + ri * sb, z1), (x + ri * ca, y + ri * sa, z1)], (-rad[0], -rad[1], 0.0))
            self._quad_dir(m, mat, [(x + ri * ca, y + ri * sa, z1), (x + ri * cb, y + ri * sb, z1), (x + ro * cb, y + ro * sb, z1), (x + ro * ca, y + ro * sa, z1)], (0, 0, 1))
        self._rec((x - ro, y - ro, x + ro, y + ro), z0)

    def hcyl(self, x, y, z, r, half, n, mat, axis):
        """cylinder with a horizontal axis ('x' or 'y'): wheels."""
        m = self.M(x, y)
        ring0, ring1 = [], []
        for k in range(n):
            th = 2 * math.pi * k / n
            if axis == "x":
                ring0.append((x - half, y + r * math.cos(th), z + r * math.sin(th)))
                ring1.append((x + half, y + r * math.cos(th), z + r * math.sin(th)))
            else:
                ring0.append((x + r * math.cos(th), y - half, z + r * math.sin(th)))
                ring1.append((x + r * math.cos(th), y + half, z + r * math.sin(th)))
        for k in range(n):
            a, b, c, d = ring0[k], ring0[(k + 1) % n], ring1[(k + 1) % n], ring1[k]
            mid = [(a[i] + b[i] + c[i] + d[i]) / 4 for i in range(3)]
            self._quad_dir(m, mat, [a, b, c, d], (mid[0] - x, mid[1] - y, mid[2] - z))
        cap = (-1, 0, 0) if axis == "x" else (0, -1, 0)
        for k in range(1, n - 1):
            self._tri_dir(m, mat, [ring0[0], ring0[k], ring0[k + 1]], cap)
            self._tri_dir(m, mat, [ring1[0], ring1[k], ring1[k + 1]], (-cap[0], -cap[1], 0))
        self._rec((x - max(r, half), y - max(r, half), x + max(r, half), y + max(r, half)))

    def pyramid(self, x0, y0, x1, y1, z0, z1, mat):
        m = self.M((x0 + x1) / 2, (y0 + y1) / 2)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        apex = (cx, cy, z1)
        base = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        for k in range(4):
            a, b = base[k], base[(k + 1) % 4]
            mid = ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0.3)
            self._tri_dir(m, mat, [a, b, apex], mid)
        self._rec((x0, y0, x1, y1), z0)

    @staticmethod
    def rot_rect(cx, cy, w, d, yaw, offs=0.0, offt=0.0):
        """rectangle w (along the facing direction `yaw`) x d, offset by (offs, offt) in that frame."""
        c, s = math.cos(yaw), math.sin(yaw)
        out = []
        for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)):
            u, v = u + offs, v + offt
            out.append((cx + u * c - v * s, cy + u * s + v * c))
        return out

    # ------------------------------------------------------------------ placement rules
    def in_road(self, r):
        x0, y0, x1, y1 = r
        if any(x0 < ax + self.c.AVE_W / 2 and x1 > ax - self.c.AVE_W / 2 for ax in self.ave_x):
            return True
        k0 = math.floor((y0 - 40 - 10) / self.c.STREET_P)
        k1 = math.floor((y1 - 40 + 10) / self.c.STREET_P) + 1
        for k in range(k0, k1 + 1):
            sy = self.c.street_y(k)
            if y0 < sy + self.c.STREET_W / 2 and y1 > sy - self.c.STREET_W / 2:
                return True
        return False

    def ok(self, r, road=True):
        if road and self.in_road(r):
            return False
        return not any(_isect(r, k) for k in self.KEEP)

    def tree_near(self, x, y, d):
        return any(math.hypot(x - tx, y - ty) < d for tx, ty, _r in self.trees)

    def n(self, what, k=1):
        self.count[what] = self.count.get(what, 0) + k

    # ------------------------------------------------------------------ props (centre x, y in m; F = frame where needed)
    def tree(self, x, y, r, h, kind=None, leaf=None):
        rng = self.rng
        kind = kind or rng.choice(["round", "round", "double", "tall", "blossom", "pine"])
        trunk_r = 0.09 + r * 0.03
        if kind == "pine":
            self.prism(x, y, 0, h, trunk_r, 6, "Bark", "Bark")
            self.prism(x, y, h - 0.3, h + r * 2.4, r * 0.85, 7, "Trees", r_top=0.0)
            self.n("tree")
            return
        self.prism(x, y, 0, h + r * 0.4, trunk_r, 6, "Bark", "Bark", r_top=trunk_r * 0.75)
        if kind == "blossom":
            leaf = rng.choice(["FlowerPink", "FlowerPink", "FlowerWhite"])
        elif leaf is None:
            leaf = "TreesLight" if rng.random() < 0.45 else "Trees"
        if kind == "tall":
            self.sphere(x, y, h + r * 1.1, r * 0.78, r * 1.25, leaf)
        else:
            self.sphere(x, y, h + r * 0.85, r, r * 0.85, leaf)
            if kind == "double":
                a = rng.random() * 6.283
                self.sphere(x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, h + r * 1.3, r * 0.6, r * 0.52, leaf)
        self.n("tree")

    def tree_pit(self, x, y, guard=False, size=1.8):
        h = size / 2
        self.box(x - h, y - h, 0, x + h, y + h, 0.03, "Grate")
        self.box(x - h * 0.6, y - h * 0.6, 0, x + h * 0.6, y + h * 0.6, 0.05, "Soil")
        if guard:
            g = h - 0.1
            for px, py in ((-g, -g), (g, -g), (g, g), (-g, g)):
                self.box(x + px - 0.03, y + py - 0.03, 0, x + px + 0.03, y + py + 0.03, 0.65, "Metal")
            for a, b, c, d in ((-g, -g, g, -g), (-g, g, g, g), (-g, -g, -g, g), (g, -g, g, g)):
                self.box(x + a - 0.02, y + b - 0.02, 0.55, x + c + 0.02, y + d + 0.02, 0.6, "Metal")
        self.n("pit")

    def bench(self, x, y, F):
        """a along the bench, n = facing direction."""
        self.fb(x, y, F, -0.9, 0.9, -0.25, 0.25, 0.42, 0.50, "BenchWood")
        self.fb(x, y, F, -0.9, 0.9, -0.31, -0.23, 0.50, 0.95, "BenchWood")
        for s in (-0.75, 0.75):
            self.fb(x, y, F, s - 0.04, s + 0.04, -0.25, 0.25, 0, 0.42, "Metal")
        self.n("bench")

    def bus_shelter(self, x, y, F):
        """a along the curb, n inward (glass back wall on the building side)."""
        self.fb(x, y, F, -2.2, 2.2, -0.9, 0.9, 2.55, 2.70, "Metal")
        self.fb(x, y, F, -2.1, 2.1, 0.78, 0.84, 0.25, 2.55, "ShelterGlass")
        self.fb(x, y, F, -2.16, -2.10, -0.8, 0.8, 0.25, 2.55, "ShelterGlass")
        self.fb(x, y, F, 2.10, 2.16, -0.8, 0.8, 0.25, 2.55, "AdPanel")
        for s in (-2.15, 2.15):
            for t in (-0.8, 0.8):
                self.fb(x, y, F, s - 0.04, s + 0.04, t - 0.04, t + 0.04, 0, 2.55, "Metal")
        self.fb(x, y, F, -1.5, 1.5, 0.25, 0.65, 0.45, 0.52, "BenchWood")
        for s in (-1.3, 1.3):
            self.fb(x, y, F, s - 0.04, s + 0.04, 0.3, 0.6, 0, 0.45, "Metal")
        self.n("shelter")

    def newsstand(self, x, y, F):
        """a along the curb, n inward; magazines face the roadway (-n)."""
        self.fb(x, y, F, -1.3, 1.3, -0.9, 0.9, 0, 2.4, "NewsstandGreen")
        self.fb(x, y, F, -1.5, 1.5, -1.1, 1.1, 2.4, 2.6, "NewsstandRed")
        self.fb(x, y, F, -1.1, 1.1, -0.98, -0.9, 0.8, 1.9, "Magazines")
        self.fb(x, y, F, 1.3, 1.38, -0.7, 0.7, 0.8, 1.9, "Magazines")
        self.fb(x, y, F, -1.0, 1.0, -0.2, 0.2, 2.6, 3.1, "Sign")
        self.n("newsstand")

    def hotdog_cart(self, x, y, F, col=None):
        col = col or self.rng.choice(UMBRELLAS)
        ax, ay, nx, ny = F
        self.fb(x, y, F, -0.9, 0.9, -0.45, 0.45, 0.5, 1.05, "CartSteel")
        self.fb(x, y, F, -0.7, 0.7, -0.35, 0.35, 0.25, 0.5, "CartSteel")
        for t in (-0.5, 0.5):
            self.hcyl(x + ax * 0.45 + nx * t, y + ay * 0.45 + ny * t, 0.3, 0.3, 0.04, 10, "Tire", "x" if nx else "y")
        self.fb(x, y, F, -0.9, -0.55, -0.45, -0.1, 1.05, 1.4, "FlowerRed")        # soda cooler
        self.fb(x, y, F, 0.3, 0.85, 0.05, 0.45, 1.05, 1.35, "Sign")               # bun box
        px, py = x - ax * 0.3, y - ay * 0.3
        self.prism(px, py, 1.05, 2.7, 0.03, 6, "Metal", "Metal")
        self.prism(px, py, 2.3, 2.75, 1.15, 8, col, col, r_top=0.08)
        self.n("cart")

    def bike_rack_row(self, x, y, F, n):
        """n inverted-U racks along a, each spanning t -0.45..0.45, with random bikes."""
        ax, ay, nx, ny = F
        for i in range(n):
            s = (i - (n - 1) / 2) * 1.0
            for t in (-0.45, 0.45):
                self.fb(x, y, F, s - 0.025, s + 0.025, t - 0.025, t + 0.025, 0, 0.85, "Metal")
            self.fb(x, y, F, s - 0.025, s + 0.025, -0.45, 0.45, 0.8, 0.85, "Metal")
            if self.rng.random() < 0.6:
                col = self.rng.choice(BIKES)
                bs = s + 0.35
                for t in (-0.5, 0.55):
                    self.hcyl(x + ax * bs + nx * t, y + ay * bs + ny * t, 0.33, 0.33, 0.03, 10, "Tire", "x" if nx else "y")
                self.fb(x, y, F, bs - 0.02, bs + 0.02, -0.3, 0.35, 0.35, 0.8, col)
                self.fb(x, y, F, bs - 0.06, bs + 0.06, -0.25, -0.05, 0.85, 0.92, "Tire")
                self.fb(x, y, F, bs - 0.25, bs + 0.25, 0.28, 0.32, 0.95, 0.99, "Metal")
                self.n("bike")
        self.n("rack", n)

    def mailbox(self, x, y, F):
        self.fb(x, y, F, -0.3, 0.3, -0.37, 0.37, 0.35, 1.0, "Mailbox")
        self.fb(x, y, F, -0.3, 0.3, -0.34, 0.34, 1.0, 1.18, "Mailbox")
        self.fb(x, y, F, -0.22, 0.22, -0.28, 0.28, 0, 0.35, "Mailbox")
        self.fb(x, y, F, -0.2, 0.2, -0.4, -0.37, 0.85, 0.95, "InfoKiosk")
        self.n("mailbox")

    def standpipe(self, x, y, F):
        ax, ay, nx, ny = F
        self.prism(x, y, 0, 0.75, 0.07, 6, "Standpipe", "Standpipe")
        self.fb(x, y, F, -0.2, 0.2, -0.06, 0.06, 0.72, 0.8, "Standpipe")
        for s in (-0.14, 0.14):
            self.prism(x + ax * s, y + ay * s, 0.75, 0.92, 0.09, 6, "Standpipe", "Standpipe")
        self.n("standpipe")

    def info_kiosk(self, x, y, F):
        self.fb(x, y, F, -0.5, 0.5, -0.15, 0.15, 0, 2.9, "InfoKiosk")
        self.fb(x, y, F, -0.3, 0.3, -0.17, -0.15, 0.9, 2.4, "Screen")
        self.fb(x, y, F, -0.3, 0.3, 0.15, 0.17, 0.9, 2.4, "Screen")
        self.fb(x, y, F, -0.5, 0.5, -0.15, 0.15, 2.9, 2.96, "GlobeLight")
        self.n("kiosk")

    def planter(self, x, y, F, w=1.6, d=0.9, mat=None, cols=None):
        mat = mat or self.rng.choice(["PlanterRed", "PlanterBlue", "Concrete"])
        cols = cols or self.rng.sample(FLOWERS, 2)
        self.fb(x, y, F, -w / 2, w / 2, -d / 2, d / 2, 0, 0.55, mat)
        self.fb(x, y, F, -w / 2 + 0.08, w / 2 - 0.08, -d / 2 + 0.08, d / 2 - 0.08, 0.55, 0.6, "Soil")
        ax, ay, nx, ny = F
        self.sphere(x, y, 0.6 + d * 0.3, min(w, d) * 0.42, d * 0.3, "Shrub")
        for i in range(4 + (w > 1.4)):
            s = self.rng.uniform(-w / 2 + 0.25, w / 2 - 0.25)
            t = self.rng.uniform(-d / 2 + 0.2, d / 2 - 0.2)
            r = self.rng.uniform(0.15, 0.22)
            self.sphere(x + ax * s + nx * t, y + ay * s + ny * t, 0.62 + d * 0.3 + r * 0.6, r, r * 0.8, cols[i % 2])
        self.n("planter")

    def flower_bed(self, x0, y0, x1, y1, cols=None, kerb="Curb", h=0.4):
        cols = cols or self.rng.sample(FLOWERS, 3)
        k = 0.25
        for a, b, c, d in ((x0, y0, x1, y0 + k), (x0, y1 - k, x1, y1), (x0, y0, x0 + k, y1), (x1 - k, y0, x1, y1)):
            self.box(a, b, 0, c, d, h, kerb)
        self.box(x0 + k, y0 + k, 0, x1 - k, y1 - k, h + 0.03, "Soil")
        w, d = x1 - x0 - 2 * k, y1 - y0 - 2 * k
        for i in range(max(1, int(w * d / 1.5))):
            px, py = self.rng.uniform(x0 + k + 0.3, x1 - k - 0.3), self.rng.uniform(y0 + k + 0.3, y1 - k - 0.3)
            if self.rng.random() < 0.3:
                self.sphere(px, py, h + 0.3, 0.42, 0.34, "Shrub")
            else:
                r = self.rng.uniform(0.17, 0.25)
                self.sphere(px, py, h + 0.2 + r * 0.5, r, r * 0.8, cols[i % 3])
        self.n("bed")

    def round_bed(self, x, y, r, cols=None, h=0.4):
        cols = cols or self.rng.sample(FLOWERS, 2)
        self.ring(x, y, 0, h, r, r - 0.3, 16, "Curb")
        self.prism(x, y, 0, h + 0.02, r - 0.31, 16, "Soil", "Soil")
        self.sphere(x, y, h + 0.6, r * 0.38, r * 0.4, "Shrub")
        n = max(6, int(r * 7))
        for i in range(n):
            a = 2 * math.pi * i / n
            rr = r - 0.75
            self.sphere(x + rr * math.cos(a), y + rr * math.sin(a), h + 0.28, 0.25, 0.2, cols[i % 2])
        self.n("bed")

    def chair(self, x, y, yaw, mat):
        """small movable chair facing `yaw` (rotated slabs)."""
        self.slab(self.rot_rect(x, y, 0.42, 0.42, yaw), 0.42, 0.47, mat)
        self.slab(self.rot_rect(x, y, 0.05, 0.42, yaw, offs=-0.19), 0.47, 0.9, mat)
        self.slab(self.rot_rect(x, y, 0.3, 0.3, yaw), 0, 0.42, "Metal")
        self.n("chair")

    def table(self, x, y, r=0.38, mat="TableTop"):
        self.prism(x, y, 0.72, 0.76, r, 8, mat, mat)
        self.prism(x, y, 0.03, 0.72, 0.04, 6, "Metal", "Metal")
        self.prism(x, y, 0, 0.03, 0.25, 8, "Metal", "Metal")
        self.n("table")

    def parasol(self, x, y, col, z0=0.76, r=1.05):
        self.prism(x, y, z0, 2.3, 0.025, 6, "Metal", "Metal")
        self.prism(x, y, 1.95, 2.38, r, 8, col, col, r_top=0.08)

    def cafe_set(self, x, y, col=None, chairs=3, chair_mat=None, yaw0=None):
        col = col or self.rng.choice(UMBRELLAS)
        chair_mat = chair_mat or self.rng.choice(CHAIRS)
        self.table(x, y)
        self.parasol(x, y, col)
        yaw0 = self.rng.random() * 6.283 if yaw0 is None else yaw0
        for i in range(chairs):
            a = yaw0 + 2 * math.pi * i / chairs
            self.chair(x + 0.65 * math.cos(a), y + 0.65 * math.sin(a), a + math.pi, chair_mat)
        self.n("cafe")

    def fountain(self, x, y, R):
        self.ring(x, y, 0, 0.75, R, R - 0.4, 16, "Stone")
        self.prism(x, y, 0, 0.55, R - 0.41, 16, "Water", "Water")
        self.prism(x, y, 0.5, 1.7, R * 0.2, 8, "Stone", "Stone")
        self.ring(x, y, 1.7, 2.0, R * 0.45, R * 0.45 - 0.25, 12, "Stone")
        self.prism(x, y, 1.7, 1.9, R * 0.45 - 0.26, 12, "Water", "Water")
        self.prism(x, y, 1.9, 2.3 + R * 0.3, R * 0.05, 8, "Water", "Water")
        self.sphere(x, y, 2.3 + R * 0.3, R * 0.11, R * 0.09, "Water")
        self.n("fountain")

    def sculpture(self, x, y):
        self.box(x - 1.5, y - 1.5, 0, x + 1.5, y + 1.5, 0.6, "Stone")
        self.box(x - 1.0, y - 1.0, 0.6, x + 1.0, y + 1.0, 2.4, "Sculpture")
        self.prism(x, y, 2.4, 3.9, 1.45, 4, "Sculpture", "Sculpture")
        self.box(x - 0.8, y - 0.8, 3.9, x + 0.8, y + 0.8, 5.2, "Sculpture")
        self.prism(x, y, 5.2, 6.4, 1.15, 4, "Sculpture", "Sculpture")
        self.sphere(x, y, 7.3, 1.1, 1.0, "Sculpture")
        self.n("sculpture")

    def park_kiosk(self, x, y, F, body="KioskTeal", roof="KioskCream", awning="Awning4"):
        """a along the counter, n = front (customers' side)."""
        self.fb(x, y, F, -1.5, 1.5, -1.2, 1.2, 0, 2.5, body)
        self.fb(x, y, F, -1.9, 1.9, -1.6, 1.6, 2.5, 2.65, roof)
        ax, ay, nx, ny = F
        xs, ys = zip(*((x + ax * s + nx * t, y + ay * s + ny * t) for s in (-1.6, 1.6) for t in (-1.3, 1.3)))
        self.pyramid(min(xs), min(ys), max(xs), max(ys), 2.65, 3.5, roof)
        self.fb(x, y, F, -1.3, 1.3, 1.2, 1.55, 0.95, 1.03, "TableTop")
        self.fb(x, y, F, -1.6, 1.6, 1.2, 2.1, 2.1, 2.2, awning)
        self.fb(x, y, F, -0.6, 0.6, 1.2, 1.22, 1.3, 1.9, "Sign")
        self.n("parkkiosk")

    def park_lamp(self, x, y):
        self.prism(x, y, 0, 3.6, 0.06, 8, "InfoKiosk", "InfoKiosk")
        self.sphere(x, y, 3.85, 0.3, 0.3, "GlobeLight")
        self.n("lamp")

    def hedge(self, x0, y0, x1, y1, h=1.0):
        self.box(x0, y0, 0, x1, y1, h, "Hedge")
        self.n("hedge")

    def lawn(self, x0, y0, x1, y1, h=0.12):
        k = 0.25
        for a, b, c, d in ((x0, y0, x1, y0 + k), (x0, y1 - k, x1, y1), (x0, y0, x0 + k, y1), (x1 - k, y0, x1, y1)):
            self.box(a, b, 0, c, d, h + 0.06, "Curb")
        self.box(x0 + k, y0 + k, 0, x1 - k, y1 - k, h, "Lawn")
        self.n("lawn")

    def bollard(self, x, y):
        self.prism(x, y, 0, 0.9, 0.12, 8, "Metal", "Metal")
        self.sphere(x, y, 0.9, 0.12, 0.12, "Metal")

    # ------------------------------------------------------------------ the grid blocks: curbs, strips of furniture
    def blocks(self):
        c = self.c
        for k in range(-14, 14):
            y0, y1 = c.street_y(k) + c.STREET_W / 2, c.street_y(k + 1) - c.STREET_W / 2
            yc = (y0 + y1) / 2
            if abs(yc) > R_LIGHT + 50:
                continue
            span = c.shore_span(c.MANHATTAN, yc)
            if not span:
                continue
            xw, xe = span[0] + 45, span[1] - 45
            edges = [xw]
            for ax in self.ave_x:
                edges += [ax - c.AVE_W / 2, ax + c.AVE_W / 2]
            edges.append(xe)
            for i in range(0, len(edges), 2):
                a, b = max(edges[i], xw), min(edges[i + 1], xe)
                if b - a < 25:
                    continue
                rect = (a, y0, b, y1)
                d = _rect_dist(rect)
                if d > R_LIGHT:
                    continue
                xc = (a + b) / 2
                if yc < c.GRID_WEST_Y or (c.CENTRAL_PARK[0] - 5 < xc < c.CENTRAL_PARK[2] + 5 and yc > c.CENTRAL_PARK[1] - 30):
                    continue
                if any(px0 <= xc <= px1 and py0 <= yc <= py1 for px0, py0, px1, py1, _n in c.SMALL_PARKS):
                    continue
                self.block(a, y0, b, y1, d, k)

    def block(self, x0, y0, x1, y1, d, k):
        c, rng = self.c, self.rng
        self.tag = "curb"
        w = 0.3
        for a, b, cc, dd in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0, x0 + w, y1), (x1 - w, y0, x1, y1)):
            self.box(a, b, 0, cc, dd, 0.03, "Curb")
        self.n("curb")
        is_tower_block = _isect((x0, y0, x1, y1), c.TOWER_RECT)
        zone = c.zone((x0 + x1) / 2, (y0 + y1) / 2)
        W, D = x1 - x0, y1 - y0
        strips = [("S", Strip(x0, y0, F_PX, W, d), c.street_y(k), None), ("N", Strip(x0, y1, F_MX, W, d), c.street_y(k + 1), None),
                  ("W", Strip(x0, y0, F_PY, D, d), None, x0 - c.AVE_W / 2), ("E", Strip(x1, y0, F_MY, D, d), None, x1 + c.AVE_W / 2)]
        for side, st, street_cy, ave_x in strips:
            if is_tower_block:
                if side == "W":
                    continue                                   # the plaza handles the 6th Ave side
                if side in "NS":
                    st.smin = c.TOWER_RECT[2] + 7 - x0         # plaza handles x < 62
            if side in "WE" and ave_x not in self.ave_x:
                continue                                       # shoreline edge, not an avenue
            # pre-occupy: existing lamps + street trees of build_city
            if side in "WE" and math.hypot(ave_x, (y0 + y1) / 2) <= c.STREET_R:
                s = 10.5
                while s < D - 8.5:
                    st.occ.append((s, 1.0))
                    s += 28
            if side in "NS" and math.hypot((x0 + x1) / 2, street_cy) <= c.STREET_R:
                st.occ.append((W / 2, 1.0))
            srect = st.rect(0, st.L, 0, SW)
            self.tag = "pit"
            for tx, ty, tr in self.trees:
                if srect[0] <= tx <= srect[2] and srect[1] <= ty <= srect[3]:
                    s = (tx - x0) if side in "NS" else (ty - y0)
                    st.occ.append((s, 1.4))
                    self.tree_pit(tx, ty, guard=d < 250)
            self.strip(side, st, d, zone, ave_x)

    def item(self, st, s, half, t0, t1, tag):
        """reserve s +- half on the strip if free and legal; returns the centre or None."""
        if not st.free(s, half):
            return None
        r = st.rect(s - half, s + half, t0, t1)
        if not self.ok(r):
            return None
        st.occ.append((s, half))
        self.tag = tag
        return st.pt(s, (t0 + t1) / 2)

    def strip(self, side, st, d, zone, ave_x):
        c, rng = self.c, self.rng
        L, F = st.L, st.F
        near_bway = c.near_broadway(*st.pt(L / 2, 2.0), 40)
        # trees: avenues get new ones (none in build_city); cross streets beyond STREET_R too
        if side in "WE" or d > c.STREET_R:
            s = st.smin + rng.uniform(1.5, 6)
            step = 13.0 if side in "WE" else 19.0
            while s < st.smax:
                if (side in "WE" or rng.random() < 0.65) and not c.near_broadway(*st.pt(s, 1.6), 24):
                    p = self.item(st, s, 1.3, 0.7, 2.5, "tree")
                    if p:
                        self.tree_pit(*p, guard=d < 250)
                        self.tree(p[0], p[1], rng.uniform(1.5, 2.3), rng.uniform(2.6, 3.2))
                s += step + rng.uniform(-2, 3)
        if d >= R_FULL:
            if rng.random() < 0.5:
                p = self.item(st, rng.uniform(st.smin + 3, st.smax - 3), 1.0, 3.5, 4.1, "bench")
                if p:
                    self.bench(p[0], p[1], (F[0], F[1], -F[2], -F[3]))
            return
        if near_bway:
            return                                         # Broadway plazas are built separately
        if side in "WE":
            right = (c.AVE_DIR[ave_x] == 1) == (side == "W")  # bus stops on the right-hand curb of the one-way avenue
            if right and rng.random() < 0.55:
                p = self.item(st, rng.uniform(L * 0.3, L * 0.7), 2.5, 0.6, 2.4, "shelter")
                if p:
                    self.bus_shelter(p[0], p[1], F)
            if rng.random() < 0.3:
                p = self.item(st, rng.choice([st.smin + 2.0, st.smax - 2.0]), 1.6, 0.7, 2.5, "newsstand")
                if p:
                    self.newsstand(p[0], p[1], F)
            if d < 450 and rng.random() < 0.3:
                p = self.item(st, rng.choice([st.smin + 1.5, st.smax - 1.5]), 1.3, 0.6, 1.6, "cart")
                if p:
                    self.hotdog_cart(p[0], p[1], F)
            if rng.random() < 0.4:
                p = self.item(st, rng.uniform(st.smin, st.smax), 0.5, 0.7, 1.5, "mailbox")
                if p:
                    self.mailbox(p[0], p[1], F)
            if rng.random() < 0.35:
                p = self.item(st, rng.uniform(st.smin, st.smax), 0.7, 0.9, 1.2, "kiosk")
                if p:
                    self.info_kiosk(p[0], p[1], F)
            for _ in range(rng.randint(1, 3)):
                p = self.item(st, rng.uniform(st.smin, st.smax), 1.0, 0.7, 1.6, "planter")
                if p:
                    self.planter(p[0], p[1], F)
            for _ in range(rng.randint(1, 2)):
                p = self.item(st, rng.uniform(st.smin, st.smax), 1.0, 3.5, 4.1, "bench")
                if p:
                    self.bench(p[0], p[1], (F[0], F[1], -F[2], -F[3]))
            if rng.random() < 0.3:
                n = rng.randint(3, 5)
                p = self.item(st, rng.uniform(st.smin, st.smax), n / 2 + 0.3, 0.8, 1.7, "rack")
                if p:
                    self.bike_rack_row(p[0], p[1], F, n)
        else:
            if rng.random() < 0.25 and d < 350:
                col, cm = rng.choice(UMBRELLAS), rng.choice(CHAIRS)
                s0 = rng.uniform(st.smin + 2, st.smax - 8)
                for i in range(rng.randint(2, 3)):
                    p = self.item(st, s0 + i * 2.4, 1.15, 2.1, 4.0, "cafe")
                    if p:
                        self.cafe_set(p[0], p[1], col, 3, cm)
            if rng.random() < 0.35:
                n = rng.randint(3, 6)
                p = self.item(st, rng.uniform(st.smin, st.smax), n / 2 + 0.3, 0.8, 1.7, "rack")
                if p:
                    self.bike_rack_row(p[0], p[1], F, n)
            for _ in range(rng.randint(0, 2)):
                p = self.item(st, rng.uniform(st.smin, st.smax), 1.0, 3.5, 4.1, "bench")
                if p:
                    self.bench(p[0], p[1], (F[0], F[1], -F[2], -F[3]))
            for _ in range(rng.randint(0, 2)):
                p = self.item(st, rng.uniform(st.smin, st.smax), 1.0, 0.7, 1.6, "planter")
                if p:
                    self.planter(p[0], p[1], F)
            if zone in ("midtown", "chelsea") and d < 400:
                s = st.smin + rng.uniform(4, 20)
                while s < st.smax:
                    p = self.item(st, s, 0.35, 4.0, 4.3, "standpipe")
                    if p and not c.near_broadway(p[0], p[1], 45) and not _isect(st.rect(s - 1, s + 1, 3, 4.5), (c.TOWER_RECT[0] - 2, c.TOWER_RECT[1] - 2, c.TOWER_RECT[2] + 2, c.TOWER_RECT[3] + 2)):
                        self.standpipe(p[0], p[1], F)
                    s += rng.uniform(26, 44)
        if d < 400:                                          # paving bands across the sidewalk
            self.tag = "paving"
            s = st.smin - 4.0 if not st.smin > 6.5 else st.smin
            s = max(s, 1.0)
            while s < L - 1:
                r = st.rect(s - 0.15, s + 0.15, 0.4, SW - 0.05)
                if self.ok(r):
                    self.box(r[0], r[1], 0, r[2], r[3], 0.012, "PavingDark")
                s += 4.5
            self.n("paving")

    # ------------------------------------------------------------------ the tower plaza (TOWER_RECT, around our tower)
    def plaza(self):
        c, rng = self.c, self.rng
        self.tag = "plaza"
        x0, y0, x1, y1 = c.TOWER_RECT
        # paving joints: 5 m grid, clipped around the tower and the keep-clear zones (2.5 m pieces)
        for i in range(1, 15):
            x = x0 + 5 * i
            y = y0 + 0.5
            while y < y1 - 0.5:
                r = (x - 0.2, y, x + 0.2, min(y + 2.5, y1 - 0.5))
                if self.ok(r):
                    self.box(*r[:2], 0, *r[2:], 0.012, "PavingDark")
                y += 2.5
        for j in range(1, 12):
            y = y0 + 0.5 + 5 * j
            x = x0 + 0.3
            while x < x1 - 0.3:
                r = (x, y - 0.2, min(x + 2.5, x1 - 0.3), y + 0.2)
                if self.ok(r):
                    self.box(*r[:2], 0, *r[2:], 0.012, "PavingDark")
                x += 2.5
        # ---- west strip (6th Ave side, x -20..0): fountain square north of the entrance, kiosks south of it
        self.ring(-11, 19, 0, 0.025, 6.3, 5.6, 16, "PavingAccent")
        self.fountain(-11, 19, 4.2)
        self.bench(-11, 13.4, F_PX)
        self.bench(-11, 24.6, F_MX)
        self.bench(-16.6, 19, F_PY)
        self.bench(-5.2, 19, F_MY)
        for lx, ly in ((-16, 14), (-6.2, 14), (-16, 24), (-6.2, 24), (-7, -21), (-16.5, -19.5)):
            self.park_lamp(lx, ly)
        for px, py in ((-15.5, 10.8), (-6.5, 10.8), (-15.5, 27.2), (-6.5, 27.2)):
            self.planter(px, py, F_PX, 1.6, 1.0, "PlanterBlue", ["FlowerYellow", "FlowerRed"])
        for ty in (13.0, 25.0, -14.0, -25.5):
            self.tree_pit(-18.3, ty, guard=True)
            self.tree(-18.3, ty, 2.2, 3.0, "round")
        self.bus_shelter(-18.45, 19, F_PY)
        self.info_kiosk(-18.6, -8, F_PY)
        self.mailbox(-18.6, 2, F_PY)
        self.newsstand(-15, -22, F_PY)
        self.hotdog_cart(-10, -27, F_PX, "UmbrellaYellow")
        self.flower_bed(-8, -29.5, -2, -27.5, ["FlowerRed", "FlowerYellow", "FlowerWhite"])
        self.bench(-15.5, -15.5, F_PY)
        self.bench(-5, -16, F_MY)
        self.bike_rack_row(-14, -28, F_PX, 4)
        # ---- north strip (42nd St side, y 12..30.5): lawn with big trees, seating steps, red sculpture, coffee kiosk
        self.lawn(3, 15, 22, 26)
        for tx in (7, 12.5, 18):
            self.tree(tx, 20.5, 2.7, 3.2, "double")
        self.flower_bed(3, 13.3, 22, 14.5, ["FlowerPurple", "FlowerYellow", "FlowerPink"], h=0.35)
        for i, (ya, yb) in enumerate(((19, 21), (17, 19), (15, 17))):
            self.box(26, ya, 0, 33, yb, 0.45 * (i + 1), "Stone")
        self.sculpture(37, 21)
        self.bench(37, 16.5, F_PX)
        self.bench(37, 25.5, F_MX)
        self.bench(42, 21, F_MY)
        self.park_kiosk(48, 20, F_MY, "KioskTeal", "KioskCream", "Awning4")
        for tx in (2, 14, 26, 38, 50):
            self.tree_pit(tx, 28.8, guard=True)
            self.tree(tx, 28.8, 2.1, 2.9, rng.choice(["round", "blossom", "tall"]))
        for px in (8, 20, 32, 44):
            self.planter(px, 28.8, F_PX, 1.6, 0.9, "PlanterRed")
        self.hotdog_cart(47, 26.3, F_PX, "UmbrellaRed")
        for lx in (24.5, 41):
            self.park_lamp(lx, 27.5)
        # ---- south strip (41st St side, y -30.5..-12): cafe terrace, bike racks, flowers along the facade
        for i, (tx, ty) in enumerate(((29, -19), (29, -25), (35, -22), (41, -19), (41, -25), (47, -22))):
            self.cafe_set(tx, ty, UMBRELLAS[i % 4], 3, CHAIRS[i % 3], yaw0=0.5 * i)
        self.hedge(26, -27.5, 50, -27.0, 0.6)
        self.hedge(25.5, -27.5, 26, -16, 0.6)
        self.hedge(50, -27.5, 50.5, -16, 0.6)
        for tx in (2.5, 14.5, 26.5, 38.5, 50.5):
            self.tree_pit(tx, -28.8, guard=True)
            self.tree(tx, -28.8, 2.1, 2.9, rng.choice(["round", "double", "blossom"]))
        self.bike_rack_row(9, -28.2, F_PX, 7)
        self.flower_bed(2, -15.2, 21.5, -14.0, ["FlowerRed", "FlowerOrange", "FlowerYellow"], h=0.35)
        self.mailbox(18.5, -28.5, F_PX)
        self.bench(8, -17, F_MX)
        self.bench(20, -17, F_MX)
        for lx in (3, 22):
            self.park_lamp(lx, -22)
        # ---- east strip (behind the tower, x 24..55): pocket park with a lawn, a round flower bed and a hedge wall
        self.hedge(53.6, -27, 54.4, 27, 1.0)
        self.lawn(30, -9.5, 52, 9.5)
        self.round_bed(41, 0, 2.8, ["FlowerPink", "FlowerWhite"])
        for tx, ty in ((33.5, -5.5), (33.5, 5.5), (48.5, -5.5), (48.5, 5.5)):
            self.tree(tx, ty, 2.6, 3.2, "round")
        self.bench(41, -11.3, F_PX)
        self.bench(41, 11.3, F_MX)
        for by in (-5, 5):
            self.bench(27, by, F_PY)
        self.box(24.5, -1.2, 0, 30, 1.2, 0.025, "PavingAccent")
        for lx, ly in ((27, -12), (27, 12), (52, -12), (52, 12)):
            self.park_lamp(lx, ly)
        for bx_ in (30, 34, 42, 46):
            self.bollard(bx_, 29.9)
            self.bollard(bx_, -29.9)

    # ------------------------------------------------------------------ Bryant Park (the block south of the tower)
    def bryant(self):
        c, rng = self.c, self.rng
        self.tag = "bryant"
        px0, py0, px1, py1 = next((p[0], p[1], p[2], p[3]) for p in c.SMALL_PARKS if p[4] == "Bryant")
        trees = [(x, y, r) for x, y, r in self.trees if px0 <= x <= px1 and py0 <= y <= py1]
        near = lambda x, y, d: any(math.hypot(x - tx, y - ty) < d for tx, ty, _r in trees)
        # gravel promenades around a kerbed lawn (real layout: plane trees stand in the gravel)
        for r in ((-14, -104, 20, -56), (108, -104, 124, -56), (20, -66, 108, -56), (20, -104, 108, -94)):
            self.box(r[0], r[1], 0, r[2], r[3], 0.02, "Gravel")
        self.lawn(20, -94, 108, -66, 0.1)
        # fountain on the 6th Ave axis, on the first candidate spot free of trees
        fx, fy, R = -3, -80, 5.5
        for cx_, cy_ in ((-3, -80), (1, -80), (-7, -80), (-3, -75), (-3, -85), (5, -80), (-3, -70), (-3, -90)):
            if not near(cx_, cy_, R + 1.8):
                fx, fy = cx_, cy_
                break
        self.ring(fx, fy, 0, 0.035, 8.0, 7.3, 16, "PavingAccent")
        self.fountain(fx, fy, R)
        occ = [(fx - R - 1.5, fy - R - 1.5, fx + R + 1.5, fy + R + 1.5)]
        # hedges on the north, south and west edges with openings on the axes
        def hedge_run(a0, a1, fixed, axis, gaps, h=1.0):
            segs, a = [], a0
            for g0, g1 in sorted(gaps):
                if g0 > a:
                    segs.append((a, g0))
                a = max(a, g1)
            if a < a1:
                segs.append((a, a1))
            for s0, s1 in segs:
                if axis == "x":
                    self.hedge(s0, fixed, s1, fixed + 0.8, h)
                else:
                    self.hedge(fixed, s0, fixed + 0.8, s1, h)
        hedge_run(-17, 128, -53.0, "x", [(fx - 4, fx + 4), (60, 68), (118, 126)])
        hedge_run(-17, 128, -108.0, "x", [(fx - 4, fx + 4), (60, 68), (118, 126)])
        hedge_run(-107, -53, -17.8, "y", [(fy - 4, fy + 4)])
        # kiosks (coffee, ice cream, reading room) on the promenades
        for kx, ky, F, body, roof, aw in ((30, -60.5, F_MX, "KioskTeal", "KioskCream", "Awning1"), (98, -99.5, F_PX, "NewsstandRed", "KioskCream", "Awning3"),
                                          (-8, -98, F_PY, "KioskCream", "KioskTeal", "Awning2")):
            if not near(kx, ky, 2.8):
                self.park_kiosk(kx, ky, F, body, roof, aw)
                occ.append((kx - 2.6, ky - 2.6, kx + 2.6, ky + 2.6))
        # flower beds flanking the fountain approach
        self.flower_bed(6, -72, 16, -70, ["FlowerRed", "FlowerYellow", "FlowerWhite"])
        self.flower_bed(6, -90, 16, -88, ["FlowerPurple", "FlowerPink", "FlowerWhite"])
        occ += [(6, -72, 16, -70), (6, -90, 16, -88)]
        for lx, ly in ((18.5, -64.5), (64, -64.5), (109.5, -64.5), (18.5, -95.5), (64, -95.5), (109.5, -95.5), (fx + 7, fy + 7), (fx - 7, fy - 7)):
            if not near(lx, ly, 0.8):
                self.park_lamp(lx, ly)
        # the famous movable chairs and small tables, scattered on the gravel
        gravel = [(-14, -104, 20, -56), (108, -104, 124, -56), (20, -66, 108, -56), (20, -104, 108, -94)]
        def spot(margin):
            for _ in range(40):
                g = rng.choice(gravel)
                x, y = rng.uniform(g[0] + margin, g[2] - margin), rng.uniform(g[1] + margin, g[3] - margin)
                r = (x - margin, y - margin, x + margin, y + margin)
                if not near(x, y, margin + 0.5) and not any(_isect(r, o) for o in occ):
                    return x, y
            return None
        for _ in range(24):
            p = spot(1.1)
            if p:
                self.table(p[0], p[1], 0.35, "ParkChair")
                a = rng.random() * 6.283
                for i in range(rng.randint(1, 3)):
                    aa = a + i * 2.2
                    self.chair(p[0] + 0.6 * math.cos(aa), p[1] + 0.6 * math.sin(aa), aa + math.pi, "ParkChair")
                occ.append((p[0] - 1.1, p[1] - 1.1, p[0] + 1.1, p[1] + 1.1))
        for _ in range(40):
            p = spot(0.5)
            if p:
                self.chair(p[0], p[1], rng.random() * 6.283, "ParkChair")
                occ.append((p[0] - 0.4, p[1] - 0.4, p[0] + 0.4, p[1] + 0.4))

    # ------------------------------------------------------------------ Broadway: pedestrian plazas along the diagonal
    def broadway(self):
        c, rng = self.c, self.rng
        self.tag = "broadway"
        (bx0, by0), (bx1, by1) = c.BROADWAY[0], c.BROADWAY[1]
        bway_x = lambda y: bx0 + (y - by0) * (bx1 - bx0) / (by1 - by0)
        y = -700.0
        while y < 700.0:                                   # paving ribbon, 10 m pieces, skipped on roadways
            poly = [(bway_x(y) - 6, y), (bway_x(y) + 6, y), (bway_x(y + 10) + 6, y + 10), (bway_x(y + 10) - 6, y + 10)]
            r = (min(p[0] for p in poly), y, max(p[0] for p in poly), y + 10)
            if self.ok(r) and math.hypot(bway_x(y + 5), y + 5) < R_LIGHT:
                self.slab(poly, 0, 0.012, "PavingAccent")
            y += 10.0
        i = 0
        y = -500.0
        while y < 500.0:
            xc = bway_x(y)
            k = round((y - 40) / c.STREET_P)
            if abs(y - c.street_y(k)) > c.STREET_W / 2 + 7 and math.hypot(xc, y) < R_FULL:
                mode = i % 6
                if mode in (0, 3):
                    for dx in (-4.6, 4.6):
                        r = (xc + dx - 0.5, y - 0.8, xc + dx + 0.5, y + 0.8)
                        if self.ok(r):
                            self.planter(xc + dx, y, F_PY, 1.6, 1.0)
                elif mode in (1, 4):
                    dx = -2.3 if mode == 1 else 2.3
                    r = (xc + dx - 1.3, y - 1.3, xc + dx + 1.3, y + 1.3)
                    if self.ok(r):
                        self.cafe_set(xc + dx, y, chairs=rng.randint(2, 3))
                elif mode == 2:
                    for dx, F in ((-3.6, F_PY), (3.6, F_MY)):
                        r = (xc + dx - 0.4, y - 1, xc + dx + 0.4, y + 1)
                        if self.ok(r):
                            self.bench(xc + dx, y, F)
                else:
                    for dx in (-5.2, 5.2):
                        r = (xc + dx - 0.4, y - 0.4, xc + dx + 0.4, y + 0.4)
                        if self.ok(r):
                            self.park_lamp(xc + dx, y)
                i += 1
            y += 9.0
        # TKTS red steps at Duffy Square (Broadway / 7th Ave, 46th-47th St), rising to the north
        sx, sy0 = bway_x(418.0), 414.0
        for i in range(10):
            ya = sy0 + i * 0.8
            r = (sx - 5.5, ya, sx + 5.5, sy0 + 8.0)
            if self.ok(r):
                self.box(r[0], r[1], 0, r[2], r[3], 0.4 * (i + 1), "TKTSRed")
        self.n("tkts")

    # ------------------------------------------------------------------ Park Ave planted medians (no traffic lanes there)
    def medians(self):
        c, rng = self.c, self.rng
        self.tag = "median"
        ax = next(x for x, n in c.AVES if n == "Park")
        assert not any(abs(l["start"][0] - ax) < 12 and l["dir"][1] for l in c.traffic["lanes"]), "Park Ave has traffic lanes: no median"
        for k in range(-12, 12):
            ya, yb = c.street_y(k) + c.STREET_W / 2 + 5.5, c.street_y(k + 1) - c.STREET_W / 2 - 5.5
            if math.hypot(ax, (ya + yb) / 2) > R_LIGHT:
                continue
            x0, x1 = ax - 3, ax + 3
            self.box(x0, ya, -0.15, x1, yb, 0.3, "Curb")
            self.box(x0 + 0.3, ya + 0.3, 0.3, x1 - 0.3, yb - 0.3, 0.42, "Lawn")
            cols = rng.sample(FLOWERS, 2)
            y = ya + 2.0
            j = 0
            while y < yb - 2.0:
                for fx, ci in ((ax - 1.6, 0), (ax + 1.6, 1)):
                    self.sphere(fx, y, 0.68, 0.32, 0.26, cols[(ci + j) % 2])
                y += 2.4
                j += 1
            for ty in ((ya + yb) / 2 - 14, (ya + yb) / 2, (ya + yb) / 2 + 14):
                self.prism(ax, ty, 0.42, 3.2, 0.14, 6, "Bark", "Bark", r_top=0.1)
                self.sphere(ax, ty, 3.2 + 1.5, 1.7, 1.45, "TreesLight" if (k + int(ty)) % 2 else "Trees")
            for ty in (ya + 1.0, yb - 1.0):
                self.sphere(ax, ty, 0.42 + 0.6, 0.8, 0.65, "Shrub")
            self.n("median")

    # ------------------------------------------------------------------
    def verify(self):
        bad = [(r, t) for r, t in self.foot if not self.ok(r, road=t not in ("median", "over"))]
        assert not bad, f"landscape: {len(bad)} footprints on roadways / keep-clear zones, e.g. {bad[:5]}"
        # the plaza keep-clear zones themselves must be inside TOWER_RECT (sanity of the constants)
        tx0, ty0, tx1, ty1 = self.c.TOWER_RECT
        assert all(tx0 <= k[0] and k[2] <= tx1 and ty0 <= k[1] and k[3] <= ty1 for k in self.KEEP)
        # nothing at ground level inside a building: building roofs are the "Roof" top material above 2.5 m
        CM, cells, cs = self.CM, {}, 20.0
        for m in self.c.tiles.values():
            if "Roof" not in m.groups:
                continue
            P, _N, _U, I = m.groups["Roof"]
            for t in range(0, len(I), 3):
                v = [(P[I[t + k] * 3] / CM, P[I[t + k] * 3 + 1] / CM, P[I[t + k] * 3 + 2] / CM) for k in range(3)]
                if min(q[2] for q in v) < 2.5 or min(abs(q[0]) for q in v) > R_LIGHT + 100 or min(abs(q[1]) for q in v) > R_LIGHT + 100:
                    continue
                xs, ys = [q[0] for q in v], [q[1] for q in v]
                for i in range(math.floor(min(xs) / cs), math.floor(max(xs) / cs) + 1):
                    for j in range(math.floor(min(ys) / cs), math.floor(max(ys) / cs) + 1):
                        cells.setdefault((i, j), []).append(v)

        def inside(px, py, v):
            s = 0
            for k in range(3):
                (ax, ay, _), (bx, by, _) = v[k], v[(k + 1) % 3]
                d = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
                if abs(d) < 1e-9:
                    continue
                if s == 0:
                    s = 1 if d > 0 else -1
                elif (d > 0) != (s > 0):
                    return False
            return True
        hits = []
        for r, t in self.foot:
            if t == "over":
                continue
            px, py = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            if any(inside(px, py, v) for v in cells.get((math.floor(px / cs), math.floor(py / cs)), [])):
                hits.append((r, t))
        assert not hits, f"landscape: {len(hits)} footprints inside buildings, e.g. {hits[:5]}"

    def total(self):
        return sum(m.tri_count() for m in self.c.tiles.values())


def build(city):
    L = Landscape(city)
    before = L.total()
    stages = [("blocks", L.blocks), ("plaza", L.plaza), ("bryant", L.bryant), ("broadway", L.broadway), ("medians", L.medians)]
    t = before
    parts = {}
    for name, fn in stages:
        fn()
        now = L.total()
        parts[name] = now - t
        t = now
    L.verify()
    print("landscape triangles", t - before, parts)
    print("landscape objects", dict(sorted(L.count.items())))
    return L
