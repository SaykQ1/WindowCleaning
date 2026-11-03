"""Render the OpenSCAD environment parts to STL and convert them to OBJ for Unreal import.
Run with the system Python: python Tools/scad/build_meshes.py   (outputs to Tools/scad/out/)
OBJ is written with flat per-face normals (hard edges) in Unreal's axes (Z up, cm)."""
import os
import struct
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
OPENSCAD = r"C:\Program Files\OpenSCAD\openscad.com"
os.makedirs(OUT, exist_ok=True)

JOBS = [(f"SM_CityBlock_{i}", "city_block.scad", {"seed": i}) for i in range(1, 7)]
JOBS += [("SM_TowerCrown", "tower_parts.scad", {"part": '"crown"'}),
         ("SM_TowerEntrance", "tower_parts.scad", {"part": '"entrance"'})]


def read_stl(path):
    data = open(path, "rb").read()
    tris = []
    if data[:5] == b"solid" and b"facet" in data[:400]:
        verts = []
        for line in data.decode("ascii", "replace").splitlines():
            p = line.split()
            if p and p[0] == "vertex":
                verts.append(tuple(float(x) for x in p[1:4]))
                if len(verts) == 3:
                    tris.append(verts)
                    verts = []
    else:
        n = struct.unpack_from("<I", data, 80)[0]
        for i in range(n):
            v = struct.unpack_from("<12f", data, 84 + i * 50)
            tris.append([v[3:6], v[6:9], v[9:12]])
    return tris


def write_obj(tris, path, flip_y):
    with open(path, "w") as f:
        f.write("# generated from OpenSCAD by build_meshes.py\ns off\n")
        for t in tris:
            if flip_y:   # OpenSCAD is right-handed, Unreal left-handed: mirror Y and swap winding
                t = [(x, -y, z) for x, y, z in t][::-1]
            a, b, c = t
            u = [b[i] - a[i] for i in range(3)]
            w = [c[i] - a[i] for i in range(3)]
            nrm = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            ln = sum(x * x for x in nrm) ** 0.5 or 1.0
            for v in t:
                f.write("v %.3f %.3f %.3f\n" % v)
            f.write("vn %.5f %.5f %.5f\n" % tuple(x / ln for x in nrm))
        for i in range(len(tris)):
            a = i * 3 + 1
            f.write(f"f {a}//{i + 1} {a + 1}//{i + 1} {a + 2}//{i + 1}\n")


if __name__ == "__main__":
    import sys
    flip = "--no-flip" not in sys.argv
    for name, src, defs in JOBS:
        stl = os.path.join(OUT, name + ".stl")
        cmd = [OPENSCAD, "-o", stl] + sum((["-D", f"{k}={v}"] for k, v in defs.items()), []) + [os.path.join(HERE, src)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(name, "FAILED", r.stderr[-800:])
            continue
        tris = read_stl(stl)
        write_obj(tris, os.path.join(OUT, name + ".obj"), flip)
        print(name, len(tris), "triangles")
