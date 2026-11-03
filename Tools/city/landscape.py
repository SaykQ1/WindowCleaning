"""Streetscape / landscaping around the tower, written into the build_city tiles (standard library only).

Called by build_city.py after the parks: `landscape.build(sys.modules[__name__])`. Everything here is in METRES (world
X = east, Y = north) and converted to meshkit cm in the few geometry helpers at the top. Own rng (SEED) so the building
layout of build_city stays untouched.

Within R_FULL (500 m) of the tower: curbs with corner ramps, paving bands, tree pits + guards for the existing street
trees, avenue trees, planters with flowers, benches, bus shelters, newsstands, hot-dog carts, bike racks + bikes, info
kiosks, mailboxes, fire standpipes on the real building walls, cafe terraces, subway grates, manholes, steam stacks,
scaffolding sheds, one construction site with a tower crane. Out to R_LIGHT (1 km): curbs + ramps, trees, benches.
Hand-built: the tower plaza, Bryant Park (promenades, lawn, fountain, hedges, kiosks, carousel, library steps, gates),
the Broadway pedestrian plazas with the TKTS steps, planted Park Ave medians (MEDIANS switch).

Buildings are read back from the tiles (buildings.py / build_city draw them before we run): horizontal "Roof*" caps give
building footprints, ground-floor vertical faces give wall lines. verify() asserts that nothing sits on roadways / lanes /
crosswalks, in the keep-clear zones (tower footprint, gondola strip, grand entrance, player spawns) or inside a building,
that trees stay >= 0.8 m from hedges / kiosks / fences and that every standpipe stands on a real wall.
"""
import json
import math
import os
import random

SEED = 2026
R_FULL, R_LIGHT = 500.0, 1000.0
MEDIANS = True                             # planted medians on Park Ave (only legal while the avenue has no traffic lanes)
SW = 4.5                                   # sidewalk width of the grid blocks (build_block default)
TREE_CLEAR = 0.8                           # m between a trunk and a hedge / kiosk / fence / shed
NO_BAND = [(-10.4, -17.6, 6.0, 3.0), (-17.5, -15.3, -4.0, 1.4)]   # entrance steps + spawns, each + 6 m: no paving bands
FLOWERS = ["FlowerRed", "FlowerYellow", "FlowerPink", "FlowerPurple", "FlowerWhite", "FlowerOrange"]
UMBRELLAS = ["UmbrellaRed", "UmbrellaYellow", "UmbrellaBlue", "UmbrellaGreen"]
CHAIRS = ["ChairYellow", "ChairRed", "ParkChair"]
BIKES = ["BikeRed", "BikeBlue", "BikeTeal"]
# strip frames: (ax, ay, nx, ny) = along the curb, inward (away from the roadway)
F_PX = (1, 0, 0, 1)      # along +x, inward +y
F_MX = (1, 0, 0, -1)     # along +x, inward -y
F_PY = (0, 1, 1, 0)      # along +y, inward +x
F_MY = (0, 1, -1, 0)     # along +y, inward -x
_HERE = os.path.dirname(os.path.abspath(__file__))
# materials that are NOT building walls (ours, street furniture, trees, ground); everything else standing on the ground is a wall
NOT_WALL = set(json.load(open(os.path.join(_HERE, "palette_landscape.json")))) | {
    "Metal", "Bark", "SignalBody", "Hydrant", "BinGreen", "SubwayGreen", "SubwayStairs", "LampHead", "GlobeLight", "Sign",
    "Awning1", "Awning2", "Awning3", "Awning4", "Paint", "Water", "Trees", "TreesLight", "Grass", "Sidewalk", "Street",
    "CarGlass", "WoodTank", "Land", "Parasol1", "Parasol2", "Parasol3", "Parasol4"}
ROAD_OK = ("median", "manhole", "stack", "ramp")        # tags allowed on the roadway (checked against lanes + crosswalks)


def _isect(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def _rect_dist(r):
    x0, y0, x1, y1 = r
    return math.hypot(max(x0, 0.0, -x1), max(y0, 0.0, -y1))


def _pt_rect_dist(px, py, r):
    return math.hypot(max(r[0] - px, 0.0, px - r[2]), max(r[1] - py, 0.0, py - r[3]))


def _runs(a0, a1, gaps):
    """[a0, a1] minus the (sorted) gap intervals -> list of (s0, s1)."""
    segs, a = [], a0
    for g0, g1 in sorted(gaps):
        if g0 > a:
            segs.append((a, min(g0, a1)))
        a = max(a, g1)
    if a < a1:
        segs.append((a, a1))
    return [(s0, s1) for s0, s1 in segs if s1 - s0 > 0.3]


class Strip:
    """one sidewalk edge of a block: s runs along the curb from the start corner, t goes inward from the curb."""
    def __init__(self, sx, sy, F, L, d):
        self.sx, self.sy, self.F, self.L, self.d = sx, sy, F, L, d
        self.occ = []              # (s, half) along the strip
        self.smin, self.smax = 6.0, L - 6.0      # corners: signals, hydrants, bins, ramps live there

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
        self.TOWER = (0.0, -11.6, 23.2, 11.6)
        # keep clear (m): tower footprint (+ frame piers), gondola strip, grand entrance + steps, player spawns (+2 m)
        self.KEEP = [(-0.6, -12.2, 23.8, 12.2), (-6.0, -5.0, 0.5, 5.0), (-9.0, -12.6, 0.5, -2.0), (-13.6, -11.4, -7.9, -2.5)]
        self.trees = [(x, y, r) for x, y, r in city.TREE_LOG if math.hypot(x, y) < R_LIGHT + 150]
        self.my_trees = []              # (x, y) of trees we plant
        self.solids = []                # rects trees must keep TREE_CLEAR from: hedges, kiosks, fences, sheds, shelters
        self.standpipes = []            # (x, y, F) for the "attached to a wall" check
        self.site = None                # construction site rect
        self.crane_jib = []             # sample points (x, y) under the jib for the clearance check
        self.lanes = []                 # traffic lane rects (m)
        for l in city.traffic["lanes"]:
            sx, sy = l["start"]
            ex, ey = sx + l["dir"][0] * l["len"], sy + l["dir"][1] * l["len"]
            self.lanes.append((min(sx, ex) - 2.0, min(sy, ey) - 2.0, max(sx, ex) + 2.0, max(sy, ey) + 2.0))
        self.index_buildings()

    # ------------------------------------------------------------------ buildings read back from the tiles
    def index_buildings(self):
        """caps: horizontal Roof* faces >= 2.5 m (building footprints); walls: ground-floor vertical faces (wall lines)."""
        CM, cs = self.CM, 20.0
        self.caps, self.walls = {}, {}
        lim = R_LIGHT + 150
        for (ti, tj), m in self.c.tiles.items():
            if ti * 1500 > lim or (ti + 1) * 1500 < -lim or tj * 1500 > lim or (tj + 1) * 1500 < -lim:
                continue
            for mat, (P, N, _U, I) in m.groups.items():
                is_cap, is_wall = mat.startswith("Roof"), mat not in NOT_WALL and not mat.startswith("Roof")
                if not (is_cap or is_wall):
                    continue
                for t in range(0, len(I), 3):
                    i0, i1, i2 = I[t], I[t + 1], I[t + 2]
                    nz = N[i0 * 3 + 2]
                    z0, z1, z2 = P[i0 * 3 + 2] / CM, P[i1 * 3 + 2] / CM, P[i2 * 3 + 2] / CM
                    if is_cap and nz > 0.99:
                        zmin = min(z0, z1, z2)
                        if zmin < 2.5:
                            continue
                        v = [(P[i * 3] / CM, P[i * 3 + 1] / CM) for i in (i0, i1, i2)]
                        if max(abs(q[0]) for q in v) > lim or max(abs(q[1]) for q in v) > lim:
                            continue
                        xs, ys = [q[0] for q in v], [q[1] for q in v]
                        for i in range(math.floor(min(xs) / cs), math.floor(max(xs) / cs) + 1):
                            for j in range(math.floor(min(ys) / cs), math.floor(max(ys) / cs) + 1):
                                self.caps.setdefault((i, j), []).append((v, zmin))
                    elif is_wall and abs(nz) < 0.01:
                        if min(z0, z1, z2) > 0.5 or max(z0, z1, z2) < 2.6:
                            continue
                        pts = sorted({(round(P[i * 3] / CM, 3), round(P[i * 3 + 1] / CM, 3)) for i in (i0, i1, i2)})
                        if len(pts) < 2 or max(abs(q[0]) for q in pts) > lim or max(abs(q[1]) for q in pts) > lim:
                            continue
                        a, b = pts[0], pts[-1]
                        seg = (a[0], a[1], b[0], b[1], mat)
                        for i in range(math.floor(min(a[0], b[0]) / cs), math.floor(max(a[0], b[0]) / cs) + 1):
                            for j in range(math.floor(min(a[1], b[1]) / cs), math.floor(max(a[1], b[1]) / cs) + 1):
                                self.walls.setdefault((i, j), []).append(seg)
        self.cs = cs

    @staticmethod
    def _in_tri(px, py, v):
        s = 0
        for k in range(3):
            (ax, ay), (bx, by) = v[k], v[(k + 1) % 3]
            d = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
            if abs(d) < 1e-9:
                continue
            if s == 0:
                s = 1 if d > 0 else -1
            elif (d > 0) != (s > 0):
                return False
        return True

    def under_cap(self, px, py, zmin=2.5):
        """True when a building cap at or above zmin covers the point (= inside a building footprint)."""
        for v, z in self.caps.get((math.floor(px / self.cs), math.floor(py / self.cs)), []):
            if z >= zmin and self._in_tri(px, py, v):
                return True
        return False

    def wall_hit(self, x, y, nx, ny, tmin, tmax):
        """first ground-floor wall along the ray (x, y) + t (nx, ny), tmin <= t <= tmax -> (t, material) or None."""
        cells = {(math.floor((x + nx * t) / self.cs), math.floor((y + ny * t) / self.cs)) for t in (tmin, (tmin + tmax) / 2, tmax)}
        best = None
        for c in cells:
            for ax, ay, bx, by, mat in self.walls.get(c, []):
                dx, dy = bx - ax, by - ay
                den = nx * dy - ny * dx
                if abs(den) < 1e-9:
                    continue
                t = ((ax - x) * dy - (ay - y) * dx) / den
                u = ((ax - x) * ny - (ay - y) * nx) / den
                if 0.0 <= u <= 1.0 and tmin <= t <= tmax and (best is None or t < best[0]):
                    best = (t, mat)
        return best

    def rect_has_wall(self, r):
        x0, y0, x1, y1 = r
        for i in range(math.floor(x0 / self.cs), math.floor(x1 / self.cs) + 1):
            for j in range(math.floor(y0 / self.cs), math.floor(y1 / self.cs) + 1):
                for ax, ay, bx, by, _m in self.walls.get((i, j), []):
                    if _isect((min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)), r):
                        return True
        return False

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
        self._rec((min(xs), min(ys), max(xs), max(ys)), z0)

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

    def ring(self, x, y, z0, z1, ro, ri, n, mat, bottom=False):
        """annular wall (outer + inner faces + top), e.g. a fountain basin rim or a paving ring."""
        m = self.M(x, y)
        pts = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            (ca, sa), (cb, sb) = pts[k], pts[(k + 1) % n]
            rad = (ca + cb, sa + sb, 0.0)
            self._quad_dir(m, mat, [(x + ro * ca, y + ro * sa, z0), (x + ro * cb, y + ro * sb, z0), (x + ro * cb, y + ro * sb, z1), (x + ro * ca, y + ro * sa, z1)], rad)
            self._quad_dir(m, mat, [(x + ri * ca, y + ri * sa, z0), (x + ri * cb, y + ri * sb, z0), (x + ri * cb, y + ri * sb, z1), (x + ri * ca, y + ri * sa, z1)], (-rad[0], -rad[1], 0.0))
            self._quad_dir(m, mat, [(x + ri * ca, y + ri * sa, z1), (x + ri * cb, y + ri * sb, z1), (x + ro * cb, y + ro * sb, z1), (x + ro * ca, y + ro * sa, z1)], (0, 0, 1))
            if bottom:
                self._quad_dir(m, mat, [(x + ri * ca, y + ri * sa, z0), (x + ri * cb, y + ri * sb, z0), (x + ro * cb, y + ro * sb, z0), (x + ro * ca, y + ro * sa, z0)], (0, 0, -1))
        self._rec((x - ro, y - ro, x + ro, y + ro), z0)

    def hcyl(self, x, y, z, r, half, n, mat, axis):
        """cylinder with a horizontal axis ('x' or 'y'): wheels, pipes."""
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
        self._rec((x - max(r, half), y - max(r, half), x + max(r, half), y + max(r, half)), z - r)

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

    def wedge(self, F, x, y, s0, s1, t0, t1, z_near, z_far, mat):
        """sloped slab in frame F: z_near at t0, z_far at t1 (curb ramp)."""
        ax, ay, nx, ny = F
        p = lambda s, t, z: (x + ax * s + nx * t, y + ay * s + ny * t, z)
        m = self.M(x, y)
        self._quad_dir(m, mat, [p(s0, t0, z_near), p(s1, t0, z_near), p(s1, t1, z_far), p(s0, t1, z_far)], (0, 0, 1))
        zb = min(z_near, z_far)
        for s, want in ((s0, (-ax, -ay, 0)), (s1, (ax, ay, 0))):
            self._tri_dir(m, mat, [p(s, t0, zb), p(s, t0, z_near), p(s, t1, z_far)], want)
        if z_near > zb + 0.001:
            self._quad_dir(m, mat, [p(s0, t0, zb), p(s1, t0, zb), p(s1, t0, z_near), p(s0, t0, z_near)], (-nx, -ny, 0))
        xs, ys = zip(*((x + ax * s + nx * t, y + ay * s + ny * t) for s in (s0, s1) for t in (t0, t1)))
        self._rec((min(xs), min(ys), max(xs), max(ys)), zb)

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

    def crosswalks_near(self, r):
        """painted crosswalk bars + stop lines of the intersections around rect r (exact paint extents of build_city)."""
        c = self.c
        out = []
        k0, k1 = math.floor((r[1] - 60) / c.STREET_P), math.floor((r[3] + 60) / c.STREET_P) + 1
        for ax in self.ave_x:
            if r[2] < ax - 25 or r[0] > ax + 25:
                continue
            for k in range(k0, k1 + 1):
                ys = c.street_y(k)
                out += [(ax - 14.4, ys + 10.1, ax + 13.8, ys + 13.5), (ax - 14.4, ys - 13.5, ax + 13.8, ys - 10.1),
                        (ax + 15.6, ys - 8.9, ax + 19.0, ys + 8.5), (ax - 19.0, ys - 8.9, ax - 15.6, ys + 8.5),
                        (ax - 12, ys - 14.6, ax + 12, ys + 14.6), (ax - 19.6, ys - 7, ax + 19.6, ys + 7)]
        return out

    def road_item_ok(self, r):
        """for things deliberately on the roadway: off every traffic lane and every painted crosswalk / stop line."""
        return not any(_isect(r, l) for l in self.lanes) and not any(_isect(r, w) for w in self.crosswalks_near(r))

    def ok(self, r, road=True):
        if road and self.in_road(r):
            return False
        return not any(_isect(r, k) for k in self.KEEP)

    def tree_near(self, x, y, d):
        return any(math.hypot(x - tx, y - ty) < d for tx, ty, _r in self.trees)

    def solid(self, rect):
        self.solids.append(rect)

    def solid_near(self, x, y, d=TREE_CLEAR):
        return any(_pt_rect_dist(x, y, r) < d for r in self.solids)

    def n(self, what, k=1):
        self.count[what] = self.count.get(what, 0) + k

    # ------------------------------------------------------------------ props (centre x, y in m; F = frame where needed)
    def tree(self, x, y, r, h, kind=None, leaf=None):
        """a tree, unless its trunk would stand within TREE_CLEAR of a hedge / kiosk / fence; returns True when planted."""
        if self.solid_near(x, y):
            self.n("tree_rejected")
            return False
        rng = self.rng
        kind = kind or rng.choice(["round", "round", "double", "tall", "blossom", "pine"])
        trunk_r = 0.09 + r * 0.03
        self.my_trees.append((x, y))
        if kind == "pine":
            self.prism(x, y, 0, h, trunk_r, 6, "Bark", "Bark")
            self.prism(x, y, h - 0.3, h + r * 2.4, r * 0.85, 7, "Trees", r_top=0.0)
            self.n("tree")
            return True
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
        return True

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
        self.solid(self.foot[-1][0] if False else self._frect(x, y, F, -2.2, 2.2, -0.9, 0.9))
        self.n("shelter")

    def _frect(self, x, y, F, s0, s1, t0, t1):
        ax, ay, nx, ny = F
        xs, ys = zip(*((x + ax * s + nx * t, y + ay * s + ny * t) for s in (s0, s1) for t in (t0, t1)))
        return (min(xs), min(ys), max(xs), max(ys))

    def newsstand(self, x, y, F):
        """a along the curb, n inward; magazines face the roadway (-n)."""
        self.fb(x, y, F, -1.3, 1.3, -0.9, 0.9, 0, 2.4, "NewsstandGreen")
        self.fb(x, y, F, -1.5, 1.5, -1.1, 1.1, 2.4, 2.6, "NewsstandRed")
        self.fb(x, y, F, -1.1, 1.1, -0.98, -0.9, 0.8, 1.9, "Magazines")
        self.fb(x, y, F, 1.3, 1.38, -0.7, 0.7, 0.8, 1.9, "Magazines")
        self.fb(x, y, F, -1.0, 1.0, -0.2, 0.2, 2.6, 3.1, "Sign")
        self.solid(self._frect(x, y, F, -1.3, 1.3, -0.9, 0.9))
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
        self.standpipes.append((x, y, F))
        self.n("standpipe")

    def info_kiosk(self, x, y, F):
        self.fb(x, y, F, -0.5, 0.5, -0.15, 0.15, 0, 2.9, "InfoKiosk")
        self.fb(x, y, F, -0.3, 0.3, -0.17, -0.15, 0.9, 2.4, "Screen")
        self.fb(x, y, F, -0.3, 0.3, 0.15, 0.17, 0.9, 2.4, "Screen")
        self.fb(x, y, F, -0.5, 0.5, -0.15, 0.15, 2.9, 2.96, "GlobeLight")
        self.solid(self._frect(x, y, F, -0.5, 0.5, -0.15, 0.15))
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
        self.solid(self._frect(x, y, F, -1.5, 1.5, -1.2, 1.2))
        self.n("parkkiosk")

    def park_lamp(self, x, y):
        self.prism(x, y, 0, 3.6, 0.06, 8, "InfoKiosk", "InfoKiosk")
        self.sphere(x, y, 3.85, 0.3, 0.3, "GlobeLight")
        self.n("lamp")

    def hedge(self, x0, y0, x1, y1, h=1.0):
        self.box(x0, y0, 0, x1, y1, h, "Hedge")
        self.solid((x0, y0, x1, y1))
        self.n("hedge")

    def hedge_line(self, a0, a1, fixed, axis, gaps=(), h=1.0, w=0.8):
        """hedge along x (axis 'x', at y = fixed) or y, minus the openings and minus TREE_CLEAR around every tree."""
        gaps = list(gaps)
        for tx, ty, _r in self.trees + [(x, y, 0) for x, y in self.my_trees]:
            along, across = (tx, ty) if axis == "x" else (ty, tx)
            if a0 - 2 <= along <= a1 + 2 and abs(across - (fixed + w / 2)) < w / 2 + TREE_CLEAR + 0.2:
                gaps.append((along - TREE_CLEAR - 0.25, along + TREE_CLEAR + 0.25))
        for s0, s1 in _runs(a0, a1, gaps):
            if axis == "x":
                self.hedge(s0, fixed, s1, fixed + w, h)
            else:
                self.hedge(fixed, s0, fixed + w, s1, h)

    def lawn(self, x0, y0, x1, y1, h=0.12):
        k = 0.25
        for a, b, c, d in ((x0, y0, x1, y0 + k), (x0, y1 - k, x1, y1), (x0, y0, x0 + k, y1), (x1 - k, y0, x1, y1)):
            self.box(a, b, 0, c, d, h + 0.06, "Curb")
        self.box(x0 + k, y0 + k, 0, x1 - k, y1 - k, h, "Lawn")
        self.n("lawn")

    def bollard(self, x, y):
        self.prism(x, y, 0, 0.9, 0.12, 8, "Metal", "Metal")
        self.sphere(x, y, 0.9, 0.12, 0.12, "Metal")

    def gate_posts(self, x, y, axis, half):
        """two stone posts with globe lamps flanking an opening centred on (x, y), `half` apart along `axis`."""
        for sgn in (-1, 1):
            px, py = (x + sgn * half, y) if axis == "x" else (x, y + sgn * half)
            self.box(px - 0.22, py - 0.22, 0, px + 0.22, py + 0.22, 1.7, "Stone")
            self.sphere(px, py, 1.95, 0.24, 0.24, "GlobeLight")
        self.n("gate")

    def scaffold_shed(self, st, s0, s1, tw):
        """NYC sidewalk shed from the curb lane to the wall at t = tw: post rows at t 1.0 and tw - 0.35, deck at 2.5 m
        (2.4 m clear), green plywood parapet on the curb side, bulbs under the deck."""
        F = st.F
        x, y = st.pt((s0 + s1) / 2, 0)
        L = s1 - s0
        ti, to = 1.0, tw - 0.35
        s = -L / 2
        while s <= L / 2 + 0.01:
            for t in (ti, to):
                self.fb(x, y, F, s - 0.05, s + 0.05, t - 0.05, t + 0.05, 0, 2.5, "ScaffoldPipe")
            self.fb(x, y, F, s - 0.05, s + 0.05, ti, to, 2.4, 2.5, "ScaffoldPipe")
            s += 2.0
        for t in (ti, to):
            self.fb(x, y, F, -L / 2, L / 2, t - 0.05, t + 0.05, 2.4, 2.5, "ScaffoldPipe")
        self.fb(x, y, F, -L / 2 - 0.1, L / 2 + 0.1, ti - 0.1, to + 0.1, 2.5, 2.62, "Plywood")
        self.fb(x, y, F, -L / 2 - 0.1, L / 2 + 0.1, ti - 0.1, ti, 2.62, 3.5, "Plywood")
        for s in (-L / 2 - 0.1, L / 2):
            self.fb(x, y, F, s, s + 0.1, ti - 0.1, to + 0.1, 2.62, 3.5, "Plywood")
        s = -L / 2 + 2.0
        while s < L / 2 - 1.0:
            px, py = st.pt((s0 + s1) / 2 + s, (ti + to) / 2)
            self.prism(px, py, 2.25, 2.4, 0.1, 6, "GlobeLight", "GlobeLight")
            s += 4.0
        self.solid(self._frect(x, y, F, -L / 2, L / 2, ti - 0.1, to + 0.1))
        self.n("shed")

    def steam_stack(self, x, y, F):
        """orange-white striped steam chimney on a 1 m curb island (deliberately on the roadway edge)."""
        self.fb(x, y, F, -0.75, 0.75, -0.5, 0.5, -0.15, 0.0, "Curb")
        z = 0.0
        for i in range(7):
            self.prism(x, y, z, z + 0.5, 0.3, 8, "StackOrange" if i % 2 == 0 else "FlowerWhite", "StackOrange")
            z += 0.5
        self.prism(x, y, z, z + 0.2, 0.36, 8, "Metal", "Metal")
        self.sphere(x, y, z + 0.6, 0.45, 0.4, "FlowerWhite")                  # puff of steam
        self.n("stack")

    def manhole(self, x, y, z0):
        self.prism(x, y, z0, z0 + 0.02, 0.6, 10, "Manhole", "Manhole")
        self.n("manhole")

    def curb_ramp(self, F, x, y):
        """wheelchair ramp in the paint-free pocket at a corner: 1.2 m wide, 15 cm drop over 0.6 m into the roadway, with a
        yellow tactile pad on the sidewalk. (x, y) = the curb corner point, F.a along this curb away from the corner, F.n inward."""
        self.tag = "ramp"
        self.wedge(F, x, y, 0.0, 1.2, 0.0, -0.6, 0.0, -0.15, "Curb")
        self.tag = "curb"
        self.fb(x, y, F, 0.0, 0.9, 0.05, 1.0, 0, 0.015, "Tactile")
        self.n("ramp")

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
        c = self.c
        self.tag = "curb"
        w, g = 0.3, 1.2                                              # curb strip, gap for the corner ramps
        is_tower_block = _isect((x0, y0, x1, y1), c.TOWER_RECT)
        zone = c.zone((x0 + x1) / 2, (y0 + y1) / 2)
        W, D = x1 - x0, y1 - y0
        strips = [("S", Strip(x0, y0, F_PX, W, d), c.street_y(k), None), ("N", Strip(x0, y1, F_MX, W, d), c.street_y(k + 1), None),
                  ("W", Strip(x0, y0, F_PY, D, d), None, x0 - c.AVE_W / 2), ("E", Strip(x1, y0, F_MY, D, d), None, x1 + c.AVE_W / 2)]
        has_ave = {"W": (x0 - c.AVE_W / 2) in self.ave_x, "E": (x1 + c.AVE_W / 2) in self.ave_x}
        for a, b, cc, dd in ((x0 + g, y0, x1 - g, y0 + w), (x0 + g, y1 - w, x1 - g, y1), (x0, y0 + g, x0 + w, y1 - g), (x1 - w, y0 + g, x1, y1 - g)):
            self.box(a, b, 0, cc, dd, 0.03, "Curb")
        self.n("curb")
        # curb ramps: two per corner, one onto each crossing, only at real intersections (avenue on that side)
        for cx_, cy_, fx, fy, ave_side in ((x0, y0, 1, 1, "W"), (x1, y0, -1, 1, "E"), (x0, y1, 1, -1, "W"), (x1, y1, -1, -1, "E")):
            if not has_ave[ave_side]:
                continue
            self.curb_ramp((fx, 0, 0, fy), cx_, cy_)            # along the street curb, dropping onto the avenue crossing... (see below)
            self.curb_ramp((0, fy, fx, 0), cx_, cy_)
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

    def fronts(self, st):
        """building fronts along the strip: runs of (s0, s1, wall t, material) with a constant wall line."""
        out, run = [], None
        s = st.smin
        while s <= st.smax:
            x, y = st.pt(s, 0)
            hit = self.wall_hit(x, y, st.F[2], st.F[3], 2.5, 7.5)
            if hit and run and abs(hit[0] - run[2]) < 0.2 and hit[1] == run[3]:
                run[1] = s
            else:
                if run:
                    out.append(tuple(run))
                run = [s, s, hit[0], hit[1]] if hit else None
            s += 1.0
        if run:
            out.append(tuple(run))
        return out

    def strip(self, side, st, d, zone, ave_x):
        c, rng = self.c, self.rng
        L, F = st.L, st.F
        near_bway = c.near_broadway(*st.pt(L / 2, 2.0), 40)
        if d < 450 and not near_bway:                          # scaffolding sheds on ~8 % of the lot fronts (first: they need a clear run)
            for s0, s1, tw, _mat in self.fronts(st):
                if s1 - s0 >= 10 and tw >= 3.8 and rng.random() < 0.08:
                    ln = min(24.0, s1 - s0 - 2.0)
                    mid = (s0 + s1) / 2
                    p = self.item(st, mid, ln / 2 + 0.3, 0.9, tw - 0.25, "shed")
                    if p:
                        self.scaffold_shed(st, mid - ln / 2, mid + ln / 2, tw)
        # trees: avenues get new ones (none in build_city); cross streets beyond STREET_R too
        if side in "WE" or d > c.STREET_R:
            s = st.smin + rng.uniform(1.5, 6)
            step = 13.0 if side in "WE" else 19.0
            while s < st.smax:
                if (side in "WE" or rng.random() < 0.65) and not c.near_broadway(*st.pt(s, 1.6), 24):
                    p = self.item(st, s, 1.3, 0.7, 2.5, "tree")
                    if p:
                        if self.tree(p[0], p[1], rng.uniform(1.5, 2.3), rng.uniform(2.6, 3.2)):
                            self.tree_pit(*p, guard=d < 250)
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
            for _ in range(rng.randint(1, 2)):                  # subway ventilation grates in the curb lane
                p = self.item(st, rng.uniform(st.smin, st.smax), 2.0, 0.5, 2.0, "grate")
                if p:
                    self.fb(p[0], p[1], F, -2.0, 2.0, -0.75, 0.75, 0, 0.02, "Grate")
                    self.n("grate")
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
            if zone in ("midtown", "chelsea") and d < 400:    # standpipes 0.3 m off the real ground-floor wall
                s = st.smin + rng.uniform(4, 20)
                while s < st.smax:
                    x, y = st.pt(s, 0)
                    hit = self.wall_hit(x, y, F[2], F[3], 2.5, 7.5)
                    if hit:
                        p = self.item(st, s, 0.35, hit[0] - 0.45, hit[0] - 0.15, "standpipe")
                        if p:
                            self.standpipe(p[0], p[1], F)
                    s += rng.uniform(26, 44)
        if d < 400:                                          # paving bands across the sidewalk (not near the spawn / entrance)
            self.tag = "paving"
            s = st.smin - 4.0 if not st.smin > 6.5 else st.smin
            s = max(s, 1.0)
            while s < L - 1:
                r = st.rect(s - 0.15, s + 0.15, 0.4, SW - 0.05)
                if self.ok(r) and not any(_isect(r, nb) for nb in NO_BAND):
                    self.box(r[0], r[1], 0, r[2], r[3], 0.012, "PavingDark")
                s += 4.5
            self.n("paving")

    # ------------------------------------------------------------------ roadway: manholes, steam stacks
    def roadway(self):
        c, rng = self.c, self.rng
        self.tag = "manhole"
        for ax in self.ave_x:
            for k in range(-8, 8):
                ya, yb = c.street_y(k) + 17, c.street_y(k + 1) - 17
                if math.hypot(ax, (ya + yb) / 2) > R_FULL:
                    continue
                for _ in range(rng.randint(1, 2)):
                    x, y = ax + rng.choice([6.0, 10.0]), rng.uniform(ya, yb)
                    r = (x - 0.6, y - 0.6, x + 0.6, y + 0.6)
                    if self.road_item_ok(r):
                        self.manhole(x, y, -0.13)
        for k in range(-7, 8):
            ys = c.street_y(k)
            for i in range(len(self.ave_x) - 1):
                xa, xb = self.ave_x[i] + 22, self.ave_x[i + 1] - 22
                if xb - xa < 10 or math.hypot((xa + xb) / 2, ys) > R_FULL:
                    continue
                x, y = rng.uniform(xa, xb), ys + rng.choice([-6.5, 6.5])
                r = (x - 0.6, y - 0.6, x + 0.6, y + 0.6)
                if self.road_item_ok(r):
                    self.manhole(x, y, -0.13)
        self.tag = "stack"
        placed = 0
        for ax, k in ((-35, -2), (245, 0), (-315, 1), (373, -1), (-35, 2), (245, -3)):
            if placed >= 4:
                break
            ya, yb = c.street_y(k) + 24, c.street_y(k + 1) - 24
            x, y = ax + 14.0, rng.uniform(ya, yb)
            if math.hypot(x, y) > 320:
                continue
            r = (x - 0.75, y - 0.75, x + 0.75, y + 0.75)
            if self.road_item_ok(r):
                self.steam_stack(x, y, F_MY)
                placed += 1

    # ------------------------------------------------------------------ construction site with a tower crane (on Broadway's bare band)
    def construction_site(self):
        c, rng = self.c, self.rng
        self.tag = "site"
        (bx0, by0), (bx1, by1) = c.BROADWAY[0], c.BROADWAY[1]
        bway_x = lambda y: bx0 + (y - by0) * (bx1 - bx0) / (by1 - by0)
        yaw = math.atan2(by1 - by0, bx1 - bx0)
        ux, uy = math.cos(yaw), math.sin(yaw)
        best = None
        for k in range(-6, 7):
            if k in (-1, 0):
                continue                                            # blocks fronting 42nd St
            yb0, yb1 = c.street_y(k) + c.STREET_W / 2 + SW, c.street_y(k + 1) - c.STREET_W / 2 - SW
            for y in (yb0, yb1 - 18):
                xc = bway_x(y + 9)
                if not 250 <= math.hypot(xc, y + 9) <= 450 or abs(xc + 35) < 40:
                    continue
                for hw in (11.0, 9.0, 7.0):
                    r = (xc - hw, y, xc + hw, y + 18)
                    if not self.ok(r) or self.rect_has_wall((r[0] - 1, r[1] - 1, r[2] + 1, r[3] + 1)):
                        continue
                    if any(self.under_cap(px, py, 2.5) for px in self._range(r[0], r[2], 1.5) for py in self._range(r[1], r[3], 1.5)):
                        continue
                    if best is None or hw > best[1]:
                        best = (r, hw)
                if best and best[1] >= 11:
                    break
        if not best:
            self.n("site_skipped")
            return
        r, hw = best
        x0, y0, x1, y1 = r
        self.site = (x0 - 1, y0 - 1, x1 + 1, y1 + 1)
        self.solid(r)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        # plywood fence with posts, a gate on the south side
        gate = (cx - 2.2, cx + 2.2)
        for sx0, sx1 in _runs(x0, x1, [gate]):
            self.box(sx0, y0, 0, sx1, y0 + 0.1, 2.4, "FenceBlue")
        self.box(x0, y1 - 0.1, 0, x1, y1, 2.4, "FenceBlue")
        self.box(x0, y0, 0, x0 + 0.1, y1, 2.4, "FenceBlue")
        self.box(x1 - 0.1, y0, 0, x1, y1, 2.4, "FenceBlue")
        for gx in (gate[0] - 0.2, gate[1] + 0.2):
            self.box(gx - 0.15, y0 - 0.1, 0, gx + 0.15, y0 + 0.2, 2.6, "ScaffoldPipe")
        px = x0
        while px <= x1:
            for py in (y0, y1):
                self.box(px - 0.08, py - 0.08, 0, px + 0.08, py + 0.12, 2.5, "ScaffoldPipe")
            px += 2.4
        self.box(x0 + 0.1, y0 + 0.1, 0, x1 - 0.1, y1 - 0.1, 0.05, "Soil")                      # dirt
        for i in range(5):                                                                      # safety cones at the gate
            self.prism(gate[0] + 0.5 + i * 0.85, y0 - 0.6, -0.0, 0.7, 0.2, 6, "FlowerOrange", r_top=0.03)
        # crane: concrete pad, blue / orange banded mast, slewing unit + cab, jib along Broadway's bare band, hook + load
        mx, my = cx, y0 + 5.0
        self.box(mx - 2.2, my - 2.2, 0, mx + 2.2, my + 2.2, 0.5, "Concrete")
        z = 0.5
        for i in range(21):
            self.box(mx - 0.9, my - 0.9, z, mx + 0.9, my + 0.9, z + 2.0, "CraneBlue" if i % 2 == 0 else "CraneOrange")
            z += 2.0
        self.box(mx - 1.3, my - 1.3, z, mx + 1.3, my + 1.3, z + 1.6, "CraneBlue")
        zj = z + 1.6
        self.box(mx + 1.3, my - 0.8, z + 0.2, mx + 2.9, my + 0.8, z + 1.8, "CraneOrange")                  # cab
        self.box(mx + 2.9, my - 0.6, z + 0.6, mx + 3.0, my + 0.6, z + 1.6, "ShelterGlass")
        for sgn in (1, -1):                                                                                 # jib direction clear of tall buildings?
            samples = [(mx + ux * sgn * t, my + uy * sgn * t) for t in self._range(2, 28, 2.0)]
            samples += [(mx - ux * sgn * t, my - uy * sgn * t) for t in self._range(2, 9, 2.0)]
            if not any(self.under_cap(px, py, zj - 1.0) for px, py in samples):
                break
        else:
            self.n("crane_skipped")
            return
        self.crane_jib = samples
        self.crane_z = zj - 1.0
        jaw = yaw if sgn == 1 else yaw + math.pi
        self.slab(self.rot_rect(mx, my, 28.0, 1.0, jaw, offs=14.0), zj, zj + 1.2, "CraneOrange")
        self.slab(self.rot_rect(mx, my, 9.0, 1.0, jaw, offs=-4.5), zj, zj + 1.2, "CraneBlue")
        self.slab(self.rot_rect(mx, my, 2.2, 2.4, jaw, offs=-7.8), zj + 1.2, zj + 2.6, "Concrete")       # ballast
        self.slab(self.rot_rect(mx, my, 1.4, 1.4, jaw), zj + 1.2, zj + 5.0, "CraneBlue")                  # tower top
        tx, ty = mx + math.cos(jaw) * 19.0, my + math.sin(jaw) * 19.0
        self.slab(self.rot_rect(tx, ty, 1.4, 1.4, jaw), zj - 0.6, zj, "CraneBlue")                        # trolley
        self.prism(tx, ty, 19.0, zj - 0.6, 0.03, 6, "Metal", "Metal")                                      # cable
        self.box(tx - 0.3, ty - 0.3, 18.2, tx + 0.3, ty + 0.3, 19.0, "CraneOrange")                        # hook block
        self.slab(self.rot_rect(tx, ty, 4.0, 0.6, jaw), 17.4, 18.2, "CraneBlue")                           # steel beam bundle
        # site clutter: excavator, containers, dumpster, portable toilet, concrete pipes, rebar
        ex, ey = x0 + 4.5, y1 - 5.0
        for sy in (-0.9, 0.9):
            self.box(ex - 1.6, ey + sy - 0.4, 0, ex + 1.6, ey + sy + 0.4, 0.7, "Tire")
        self.box(ex - 1.2, ey - 1.1, 0.7, ex + 1.2, ey + 1.1, 1.9, "MachineYellow")
        self.box(ex - 1.1, ey - 0.3, 1.9, ex + 0.1, ey + 0.9, 2.8, "MachineYellow")
        self.box(ex - 0.9, ey - 0.2, 1.95, ex, ey + 0.8, 2.7, "ShelterGlass")
        self.box(ex + 1.2, ey - 0.25, 2.0, ex + 4.8, ey + 0.25, 2.5, "MachineYellow")                     # boom
        self.box(ex + 4.3, ey - 0.25, 0.3, ex + 4.8, ey + 0.25, 2.5, "MachineYellow")                     # stick
        self.box(ex + 4.0, ey - 0.5, 0.0, ex + 5.2, ey + 0.5, 0.5, "Metal")                                # bucket
        self.box(x1 - 7.0, y1 - 3.4, 0, x1 - 1.0, y1 - 1.0, 2.6, "FenceBlue")                             # site office container
        self.box(x1 - 7.0, y1 - 6.2, 0, x1 - 1.0, y1 - 3.8, 2.6, "CraneOrange")
        self.box(x0 + 1.0, y0 + 1.0, 0, x0 + 4.0, y0 + 2.6, 1.3, "Dumpster")
        self.box(x0 + 1.2, y0 + 3.2, 0, x0 + 2.3, y0 + 4.3, 2.3, "UmbrellaBlue")                           # portable toilet
        for i in range(2):
            self.hcyl(cx + 3.0, y0 + 2.0 + i * 1.5, 0.6, 0.6, 1.8, 8, "Concrete", "x")
        for i in range(3):
            self.box(x1 - 6.0, y0 + 1.0 + i * 0.3, 0.15 * i, x1 - 1.5, y0 + 1.2 + i * 0.3, 0.15 * i + 0.1, "Standpipe")
        self.n("site")

    @staticmethod
    def _range(a, b, step):
        out, v = [], a
        while v <= b + 1e-9:
            out.append(v)
            v += step
        return out

    # ------------------------------------------------------------------ the tower plaza (TOWER_RECT, around our tower)
    def plaza(self):
        c, rng = self.c, self.rng
        self.tag = "plaza"
        x0, y0, x1, y1 = c.TOWER_RECT
        # paving joints: 5 m grid, clipped around the tower, the keep-clear zones and the spawn / entrance area (2.5 m pieces)
        for i in range(1, 15):
            x = x0 + 5 * i
            y = y0 + 0.5
            while y < y1 - 0.5:
                r = (x - 0.2, y, x + 0.2, min(y + 2.5, y1 - 0.5))
                if self.ok(r) and not any(_isect(r, nb) for nb in NO_BAND):
                    self.box(*r[:2], 0, *r[2:], 0.012, "PavingDark")
                y += 2.5
        for j in range(1, 12):
            y = y0 + 0.5 + 5 * j
            x = x0 + 0.3
            while x < x1 - 0.3:
                r = (x, y - 0.2, min(x + 2.5, x1 - 0.3), y + 0.2)
                if self.ok(r) and not any(_isect(r, nb) for nb in NO_BAND):
                    self.box(*r[:2], 0, *r[2:], 0.012, "PavingDark")
                x += 2.5
        # hedges first (trees keep clear of them)
        self.hedge(26, -27.5, 50, -27.0, 0.6)
        self.hedge(25.5, -27.5, 26, -16, 0.6)
        self.hedge(50, -27.5, 50.5, -16, 0.6)
        self.hedge(53.6, -27, 54.4, 27, 1.0)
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
        self.bus_shelter(-18.45, 19, F_PY)
        self.info_kiosk(-18.6, -8, F_PY)
        self.mailbox(-18.6, 2, F_PY)
        self.newsstand(-15, -22, F_PY)
        for ty in (13.0, 25.0, -14.0, -25.5):
            if self.tree(-18.3, ty, 2.2, 3.0, "round"):
                self.tree_pit(-18.3, ty, guard=True)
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
            if self.tree(tx, 28.8, 2.1, 2.9, rng.choice(["round", "blossom", "tall"])):
                self.tree_pit(tx, 28.8, guard=True)
        for px in (8, 20, 32, 44):
            self.planter(px, 28.8, F_PX, 1.6, 0.9, "PlanterRed")
        self.hotdog_cart(47, 26.3, F_PX, "UmbrellaRed")
        for lx in (24.5, 41):
            self.park_lamp(lx, 27.5)
        # ---- south strip (41st St side, y -30.5..-12): cafe terrace, bike racks, flowers along the facade
        for i, (tx, ty) in enumerate(((29, -19), (29, -25), (35, -22), (41, -19), (41, -25), (47, -22))):
            self.cafe_set(tx, ty, UMBRELLAS[i % 4], 3, CHAIRS[i % 3], yaw0=0.5 * i)
        for tx in (2.5, 14.5, 26.5, 38.5, 50.5):
            if self.tree(tx, -28.8, 2.1, 2.9, rng.choice(["round", "double", "blossom"])):
                self.tree_pit(tx, -28.8, guard=True)
        self.bike_rack_row(9, -28.2, F_PX, 7)
        self.flower_bed(2, -15.2, 21.5, -14.0, ["FlowerRed", "FlowerOrange", "FlowerYellow"], h=0.35)
        self.mailbox(18.5, -28.5, F_PX)
        self.bench(8, -17, F_MX)
        self.bench(20, -17, F_MX)
        for lx in (3, 22):
            self.park_lamp(lx, -22)
        # ---- east strip (behind the tower, x 24..55): pocket park with a lawn, a round flower bed and a hedge wall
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
        gravel = [(-14, -104, 20, -56), (108, -104, 124, -56), (20, -66, 108, -56), (20, -104, 108, -94)]
        for r in gravel:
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
        # library terrace: three stone steps along the library's west front (x 125..131), split around trees
        lib_y0, lib_y1 = py0 + 4, py1 - 4
        step_gaps = [(ty - 1.3, ty + 1.3) for tx, ty, _r in trees if 123.5 <= tx <= 132.5]
        for i, (sx0, h) in enumerate(((125.0, 0.17), (127.0, 0.34), (129.0, 0.5))):
            for s0, s1 in _runs(lib_y0, lib_y1, step_gaps):
                self.box(sx0, s0, 0, 131.0, s1, h, "Stone")
        self.n("steps")
        occ.append((124, lib_y0, 131, lib_y1))
        # hedges on the north, south and west edges with openings on the axes (and gaps around trees)
        openings_x = [(fx - 4, fx + 4), (60, 68)]
        self.hedge_line(-17, 124, -53.0, "x", openings_x)
        self.hedge_line(-17, 124, -108.0, "x", openings_x)
        self.hedge_line(-107, -53, -17.8, "y", [(fy - 4, fy + 4)])
        for gx, gy in ((fx, -52.6), (64, -52.6), (fx, -107.6), (64, -107.6)):
            self.gate_posts(gx, gy, "x", 4.3)
        self.gate_posts(-17.4, fy, "y", 4.3)
        # kiosks (coffee, ice cream, reading room) on the promenades
        for kx, ky, F, body, roof, aw in ((30, -60.5, F_MX, "KioskTeal", "KioskCream", "Awning1"), (98, -99.5, F_PX, "NewsstandRed", "KioskCream", "Awning3"),
                                          (-8, -98, F_PY, "KioskCream", "KioskTeal", "Awning2")):
            if not near(kx, ky, 2.8):
                self.park_kiosk(kx, ky, F, body, roof, aw)
                occ.append((kx - 2.6, ky - 2.6, kx + 2.6, ky + 2.6))
        # carousel on the south promenade (first spot clear of trees and kiosks)
        for kx in (40, 52, 70, 86, 30):
            r = (kx - 4.8, -103.8, kx + 4.8, -94.2)
            if not near(kx, -99, 5.6) and not any(_isect(r, o) for o in occ):
                self.carousel(kx, -99.0)
                occ.append(r)
                break
        # flower beds flanking the fountain approach
        self.flower_bed(6, -72, 16, -70, ["FlowerRed", "FlowerYellow", "FlowerWhite"])
        self.flower_bed(6, -90, 16, -88, ["FlowerPurple", "FlowerPink", "FlowerWhite"])
        occ += [(6, -72, 16, -70), (6, -90, 16, -88)]
        for lx, ly in ((18.5, -64.5), (64, -64.5), (109.5, -64.5), (18.5, -95.5), (64, -95.5), (109.5, -95.5), (fx + 7, fy + 7), (fx - 7, fy - 7)):
            if not near(lx, ly, 0.8) and not any(_isect((lx - .3, ly - .3, lx + .3, ly + .3), o) for o in occ):
                self.park_lamp(lx, ly)
        # the famous movable chairs and small tables, scattered on the gravel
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

    def carousel(self, x, y):
        """chunky carousel: stone platform, red centre column, striped conical roof with a fascia ring, six horses on poles."""
        m = self.M(x, y)
        self.prism(x, y, 0, 0.35, 4.0, 12, "Stone", "Stone")
        self.prism(x, y, 0.35, 3.6, 0.5, 8, "CarouselRed", "CarouselRed")
        self.ring(x, y, 3.35, 3.7, 4.6, 4.3, 12, "CarouselRed", bottom=True)
        n = 12
        pts = [(x + 4.5 * math.cos(2 * math.pi * k / n), y + 4.5 * math.sin(2 * math.pi * k / n)) for k in range(n)]
        apex = (x, y, 5.6)
        for k in range(n):
            a, b = pts[k], pts[(k + 1) % n]
            mat = "CarouselRed" if k % 2 == 0 else "FlowerWhite"
            self._tri_dir(m, mat, [(a[0], a[1], 3.6), (b[0], b[1], 3.6), apex], (0, 0, 1))
            self._tri_dir(m, "FlowerWhite", [(a[0], a[1], 3.58), (b[0], b[1], 3.58), (x, y, 5.58)], (0, 0, -1))
        self.sphere(x, y, 5.8, 0.35, 0.35, "Gold")
        cols = ["FlowerWhite", "FlowerPink", "UmbrellaBlue", "FlowerYellow", "FlowerWhite", "UmbrellaGreen"]
        for i in range(6):
            a = 2 * math.pi * i / 6
            hx, hy = x + 2.9 * math.cos(a), y + 2.9 * math.sin(a)
            yaw = a + math.pi / 2                                   # horses run counter-clockwise
            z = 1.05 + 0.25 * (i % 2)
            self.prism(hx, hy, 0.35, 3.6, 0.04, 6, "Gold", "Gold")
            self.slab(self.rot_rect(hx, hy, 1.1, 0.4, yaw), z, z + 0.5, cols[i])
            self.slab(self.rot_rect(hx, hy, 0.25, 0.14, yaw, offs=0.1), z + 0.5, z + 0.6, "Gold")      # saddle
            self.slab(self.rot_rect(hx, hy, 0.3, 0.2, yaw, offs=0.6), z + 0.3, z + 0.75, cols[i])       # neck
            self.sphere(hx + math.cos(yaw) * 0.72, hy + math.sin(yaw) * 0.72, z + 0.85, 0.22, 0.18, cols[i])
            for offs in (-0.38, 0.38):
                self.slab(self.rot_rect(hx, hy, 0.12, 0.12, yaw, offs=offs), z - 0.45, z, cols[i])
        self.solid((x - 4.6, y - 4.6, x + 4.6, y + 4.6))
        self.n("carousel")

    # ------------------------------------------------------------------ Broadway: pedestrian plazas along the diagonal
    def broadway(self):
        c, rng = self.c, self.rng
        self.tag = "broadway"
        (bx0, by0), (bx1, by1) = c.BROADWAY[0], c.BROADWAY[1]
        bway_x = lambda y: bx0 + (y - by0) * (bx1 - bx0) / (by1 - by0)
        site_ok = lambda r: self.site is None or not _isect(r, self.site)
        y = -700.0
        while y < 700.0:                                   # paving ribbon, 10 m pieces, skipped on roadways
            poly = [(bway_x(y) - 6, y), (bway_x(y) + 6, y), (bway_x(y + 10) + 6, y + 10), (bway_x(y + 10) - 6, y + 10)]
            r = (min(p[0] for p in poly), y, max(p[0] for p in poly), y + 10)
            if self.ok(r) and site_ok(r) and math.hypot(bway_x(y + 5), y + 5) < R_LIGHT:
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
                        if self.ok(r) and site_ok(r):
                            self.planter(xc + dx, y, F_PY, 1.6, 1.0)
                elif mode in (1, 4):
                    dx = -2.3 if mode == 1 else 2.3
                    r = (xc + dx - 1.3, y - 1.3, xc + dx + 1.3, y + 1.3)
                    if self.ok(r) and site_ok(r):
                        self.cafe_set(xc + dx, y, chairs=rng.randint(2, 3))
                elif mode == 2:
                    for dx, F in ((-3.6, F_PY), (3.6, F_MY)):
                        r = (xc + dx - 0.4, y - 1, xc + dx + 0.4, y + 1)
                        if self.ok(r) and site_ok(r):
                            self.bench(xc + dx, y, F)
                else:
                    for dx in (-5.2, 5.2):
                        r = (xc + dx - 0.4, y - 0.4, xc + dx + 0.4, y + 0.4)
                        if self.ok(r) and site_ok(r):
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
        if not MEDIANS:
            return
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
        summary = {}
        bad_road = [(r, t) for r, t in self.foot if t not in ROAD_OK and t != "over" and self.in_road(r)]
        bad_keep = [(r, t) for r, t in self.foot if any(_isect(r, k) for k in self.KEEP)]
        bad_lane = [(r, t) for r, t in self.foot if t in ROAD_OK and not self.road_item_ok(r)]
        summary.update(footprints=len(self.foot), on_roadway=len(bad_road), in_keep_clear=len(bad_keep), road_items_on_lanes_or_crosswalks=len(bad_lane))
        assert not bad_road, f"landscape: {len(bad_road)} footprints on roadways, e.g. {bad_road[:5]}"
        assert not bad_keep, f"landscape: {len(bad_keep)} footprints in keep-clear zones, e.g. {bad_keep[:5]}"
        assert not bad_lane, f"landscape: {len(bad_lane)} roadway items on lanes / crosswalks, e.g. {bad_lane[:5]}"
        tx0, ty0, tx1, ty1 = self.c.TOWER_RECT
        assert all(tx0 <= k[0] and k[2] <= tx1 and ty0 <= k[1] and k[3] <= ty1 for k in self.KEEP)
        # nothing at ground level inside a building footprint (Roof* caps above 2.5 m)
        hits = [(r, t) for r, t in self.foot if t != "over" and self.under_cap((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)]
        summary["in_buildings"] = len(hits)
        assert not hits, f"landscape: {len(hits)} footprints inside buildings, e.g. {hits[:5]}"
        # trees (build_city's and ours) keep TREE_CLEAR from hedges / kiosks / fences / sheds
        pts = [(x, y) for x, y, _r in self.trees] + self.my_trees
        dmin = min((_pt_rect_dist(x, y, s) for x, y in pts for s in self.solids if _pt_rect_dist(x, y, s) < 5), default=99.0)
        summary["min_tree_to_solid_m"] = round(dmin, 2)
        assert dmin >= TREE_CLEAR - 1e-6, f"landscape: a tree stands {dmin:.2f} m from a hedge / kiosk / fence"
        # every standpipe stands on a real ground-floor wall (0.15..0.45 m in front of it)
        loose = [(x, y) for x, y, F in self.standpipes if not self.wall_hit(x, y, F[2], F[3], 0.1, 0.5)]
        summary["standpipes"] = f"{len(self.standpipes) - len(loose)}/{len(self.standpipes)} on a wall"
        assert not loose, f"landscape: {len(loose)} standpipes off the wall, e.g. {loose[:5]}"
        # crane jib clear of every building taller than the jib; site free of buildings
        if self.crane_jib:
            tall = [p for p in self.crane_jib if self.under_cap(p[0], p[1], self.crane_z)]
            summary["crane_jib_blocked"] = len(tall)
            assert not tall, f"landscape: crane jib hits a building at {tall[:3]}"
        if self.site:
            assert not self.rect_has_wall(self.site), "landscape: construction site overlaps a building wall"
        self.summary = summary

    def total(self):
        return sum(m.tri_count() for m in self.c.tiles.values())


def build(city):
    L = Landscape(city)
    before = L.total()
    stages = [("blocks", L.blocks), ("roadway", L.roadway), ("site", L.construction_site), ("plaza", L.plaza), ("bryant", L.bryant),
              ("broadway", L.broadway), ("medians", L.medians)]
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
    print("landscape verify", L.summary)
    return L
