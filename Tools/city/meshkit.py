"""Tiny mesh builder + binary glTF (.glb) writer, standard library only.

Geometry is built in Unreal world units/axes (cm, Z up, X forward, Y right) with triangles wound so that
cross(b - a, c - a) points outward (same convention the OpenSCAD OBJ path produces). One primitive per material
name -> one material slot per name after import. The glTF axis conversion (glTF is Y-up, metres) is done here;
`Tools/city/README` notes how Unreal's Interchange maps it back.
"""
import json
import math
import struct


class Mesh:
    def __init__(self):
        self.groups = {}   # material -> [positions(list of floats), normals, uvs, indices]
        self.cols = {}     # material -> vertex colours (r, g, b per vertex), written as COLOR_0 when use_color
        self.color = (1.0, 1.0, 1.0)   # colour for the next primitives
        self.use_color = False

    def _g(self, mat):
        if mat not in self.groups:
            self.groups[mat] = ([], [], [], [])
            self.cols[mat] = []
        return self.groups[mat]

    def _sync(self, mat):
        C, n = self.cols[mat], len(self.groups[mat][0]) // 3
        while len(C) // 3 < n:
            C.extend(self.color)

    def quad(self, mat, a, b, c, d, uv_scale=100.0):
        """planar quad a-b-c-d (outward CCW), flat normal, box-projected UVs (1 unit = uv_scale cm)."""
        P, N, U, I = self._g(mat)
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = d[0] - a[0], d[1] - a[1], d[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        ax = max(range(3), key=lambda i: abs((nx, ny, nz)[i]))
        base = len(P) // 3
        for p in (a, b, c, d):
            P.extend(p)
            N.extend((nx, ny, nz))
            q = [p[i] for i in range(3) if i != ax]
            U.extend((q[0] / uv_scale, -q[1] / uv_scale))
        I.extend((base, base + 1, base + 2, base, base + 2, base + 3))
        self._sync(mat)

    def tri(self, mat, a, b, c):
        P, N, U, I = self._g(mat)
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        base = len(P) // 3
        for p in (a, b, c):
            P.extend(p)
            N.extend((nx / ln, ny / ln, nz / ln))
            U.extend((p[0] / 100.0, p[1] / 100.0))
        I.extend((base, base + 1, base + 2))
        self._sync(mat)

    def box(self, x0, y0, z0, x1, y1, z1, side, top=None, bottom=False):
        """axis-aligned box; `side` material on the walls, `top` on the roof (default side), no bottom unless asked."""
        top = top or side
        self.quad(top, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        if bottom:
            self.quad(side, (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))
        self.quad(side, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))   # -Y
        self.quad(side, (x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))   # +Y
        self.quad(side, (x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))   # -X
        self.quad(side, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))   # +X

    def prism(self, cx, cy, z0, z1, r, n, side, top=None, r_top=None):
        """n-sided prism / frustum around (cx, cy); r_top = 0 gives a cone."""
        top = top or side
        rt = r if r_top is None else r_top
        pts = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            (ca, sa), (cb, sb) = pts[k], pts[(k + 1) % n]
            a, b = (cx + r * ca, cy + r * sa, z0), (cx + r * cb, cy + r * sb, z0)
            c, d = (cx + rt * cb, cy + rt * sb, z1), (cx + rt * ca, cy + rt * sa, z1)
            if rt > 0.01:
                self.quad(side, a, b, c, d)
            else:
                self.tri(side, a, b, (cx, cy, z1))
        if rt > 0.01:
            for k in range(1, n - 1):
                self.tri(top, (cx + rt * pts[0][0], cy + rt * pts[0][1], z1), (cx + rt * pts[k][0], cy + rt * pts[k][1], z1),
                         (cx + rt * pts[k + 1][0], cy + rt * pts[k + 1][1], z1))

    def sphere(self, cx, cy, cz, r, rz, mat, fine=False, flat_below=None):
        """smooth-shaded ellipsoid (icosphere, 1 subdivision - 2 with fine - shared vertices, per-vertex normals).
        flat_below: z (world) under which the shape is squashed to a flat-ish base (cartoon cloud bottoms)."""
        P, N, U, I = self._g(mat)
        base = len(P) // 3
        verts, faces = (ICO2_V, ICO2_F) if fine else (ICO_V, ICO_F)
        for vx, vy, vz in verts:
            if flat_below is not None and cz + vz * rz < flat_below:
                pz = flat_below - (flat_below - (cz + vz * rz)) * 0.15
                P.extend((cx + vx * r, cy + vy * r, pz))
                nx, ny, nz = vx / r * 0.4, vy / r * 0.4, -1.0 / rz
                ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                N.extend((nx / ln, ny / ln, nz / ln))
                U.extend((vx * 0.5 + 0.5, vz * 0.5 + 0.5))
                continue
            P.extend((cx + vx * r, cy + vy * r, cz + vz * rz))
            nx, ny, nz = vx / r, vy / r, vz / rz
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            N.extend((nx / ln, ny / ln, nz / ln))
            U.extend((vx * 0.5 + 0.5, vz * 0.5 + 0.5))
        for a, b, c in faces:
            I.extend((base + a, base + b, base + c))
        self._sync(mat)

    def polygon_slab(self, poly, z0, z1, top, side):
        """extruded simple polygon (list of (x, y), any winding); top triangulated by ear clipping."""
        if signed_area(poly) < 0:
            poly = poly[::-1]                       # CCW seen from above (+Z)
        for a, b, c in ear_clip(poly):
            self.tri(top, (a[0], a[1], z1), (b[0], b[1], z1), (c[0], c[1], z1))
        n = len(poly)
        for k in range(n):
            (ax_, ay), (bx, by) = poly[k], poly[(k + 1) % n]
            self.quad(side, (ax_, ay, z0), (bx, by, z0), (bx, by, z1), (ax_, ay, z1))

    def tri_count(self):
        return sum(len(g[3]) // 3 for g in self.groups.values())

    def write_glb(self, path):
        """glTF: Y up, metres, right-handed. UE (x, y, z) cm -> glTF (y?..): we export (x, z, -y) / 100 ... see AXIS below."""
        bin_ = bytearray()
        views, accessors, prims = [], [], []
        mats = sorted(self.groups)

        def add_view(data, target):
            while len(bin_) % 4:
                bin_.append(0)
            views.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": len(data), "target": target})
            bin_.extend(data)
            return len(views) - 1

        for mi, m in enumerate(mats):
            P, N, U, I = self.groups[m]
            if not I:
                continue
            pos = [AXIS(P[i], P[i + 1], P[i + 2]) for i in range(0, len(P), 3)]
            nrm = [AXIS(N[i], N[i + 1], N[i + 2], 1.0) for i in range(0, len(N), 3)]
            flat_p = [c for p in pos for c in p]
            flat_n = [c for p in nrm for c in p]
            idx = list(I)
            if FLIP_WINDING:
                for t in range(0, len(idx), 3):
                    idx[t + 1], idx[t + 2] = idx[t + 2], idx[t + 1]
            vp = add_view(struct.pack(f"<{len(flat_p)}f", *flat_p), 34962)
            vn = add_view(struct.pack(f"<{len(flat_n)}f", *flat_n), 34962)
            vu = add_view(struct.pack(f"<{len(U)}f", *U), 34962)
            vi = add_view(struct.pack(f"<{len(idx)}I", *idx), 34963)
            vc = add_view(struct.pack(f"<{len(self.cols[m])}f", *self.cols[m]), 34962) if self.use_color else None
            mins = [min(p[k] for p in pos) for k in range(3)]
            maxs = [max(p[k] for p in pos) for k in range(3)]
            nv = len(pos)
            accessors += [{"bufferView": vp, "componentType": 5126, "count": nv, "type": "VEC3", "min": mins, "max": maxs},
                          {"bufferView": vn, "componentType": 5126, "count": nv, "type": "VEC3"},
                          {"bufferView": vu, "componentType": 5126, "count": nv, "type": "VEC2"},
                          {"bufferView": vi, "componentType": 5125, "count": len(idx), "type": "SCALAR"}]
            a0 = len(accessors) - 4
            attrs = {"POSITION": a0, "NORMAL": a0 + 1, "TEXCOORD_0": a0 + 2}
            if vc is not None:
                accessors.append({"bufferView": vc, "componentType": 5126, "count": nv, "type": "VEC3"})
                attrs["COLOR_0"] = len(accessors) - 1
            prims.append({"attributes": attrs, "indices": a0 + 3, "material": mi})
        doc = {"asset": {"version": "2.0", "generator": "WindowCleaning meshkit"},
               "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "city"}],
               "meshes": [{"name": "city", "primitives": prims}],
               "materials": [{"name": m} for m in mats],
               "buffers": [{"byteLength": len(bin_)}], "bufferViews": views, "accessors": accessors}
        js = json.dumps(doc, separators=(",", ":")).encode()
        while len(js) % 4:
            js += b" "
        while len(bin_) % 4:
            bin_.append(0)
        out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_))
        out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(bin_), 0x004E4942) + bytes(bin_)
        open(path, "wb").write(out)


# Unreal (cm, Z up, left-handed) -> glTF (m, Y up, right-handed). Verified by importing a probe (see test in build_city).
def AXIS(x, y, z, scale=0.01):
    return (x * scale, z * scale, y * scale)   # mirror; Interchange mirrors back -> same UE coords


def _icosphere(levels=1):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    v = [tuple(c / math.sqrt(sum(k * k for k in p)) for c in p) for p in v]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    cache = {}

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            p = [(v[a][i] + v[b][i]) / 2 for i in range(3)]
            ln = math.sqrt(sum(c * c for c in p))
            v.append(tuple(c / ln for c in p))
            cache[k] = len(v) - 1
        return cache[k]
    f2 = f
    for _ in range(levels):
        f, f2 = f2, []
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            f2 += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    out = []
    for a, b, c in f2:                      # orient every face outward: cross(b - a, c - a) . centroid > 0
        A, B, C = v[a], v[b], v[c]
        u = [B[i] - A[i] for i in range(3)]
        w = [C[i] - A[i] for i in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        out.append((a, b, c) if sum(n[i] * (A[i] + B[i] + C[i]) for i in range(3)) > 0 else (a, c, b))
    return v, out


ICO_V, ICO_F = _icosphere()
ICO2_V, ICO2_F = _icosphere(2)    # 320 faces: round silhouettes (clouds)
FLIP_WINDING = True   # the mirror above flips handedness


def signed_area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))


def ear_clip(poly):
    """triangulate a simple CCW polygon (O(n^2), fine for coastlines of a few dozen points)."""
    pts = list(poly)
    tris = []

    def inside(p, a, b, c):
        def s(p1, p2, p3):
            return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
        d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

    guard = 0
    while len(pts) > 3 and guard < 10000:
        guard += 1
        n = len(pts)
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 0:
                continue                                   # reflex
            if any(inside(p, a, b, c) for p in pts if p not in (a, b, c)):
                continue
            tris.append((a, b, c))
            pts.pop(i)
            break
        else:
            break
    if len(pts) == 3:
        tris.append(tuple(pts))
    return tris
