"""
Films a vertical shot in the open Unreal editor: builds a Level Sequence with a cine camera from a shot spec, renders
it with Movie Render Queue, and encodes the frames to out/<name>.mp4 (1080x1920 @ 60 by default). The editor must be
running with the MCP server up (python -I ../Tools/mcp.py ping) and the level saved (MRQ reloads it in PIE).

    python film.py shots/tower_rise.json            # full render -> out/tower_rise.mp4
    python film.py shots/tower_rise.json --draft    # quarter-size, every 6th frame -> out/draft/tower_rise.png sheet

Shot spec (positions in cm, world space; rot = [pitch, yaw, roll] in degrees):
{
  "name": "tower_rise",
  "map": "/Game/WindowCleaning/Maps/L_P0_Facade",
  "seconds": 6, "fps": 60, "size": [1080, 1920],
  "focal": 18,                                   # mm on a vertical 13.4 x 23.8 mm back (18 = wide, 35 = normal)
  "lookAt": [0, 0, 5000],                        # default target for keys without "rot"; or {"actor": "Gondola", "offset": [0,0,200]}
  "interp": "smart",                             # smart | auto | linear
  "keys": [ {"t": 0, "loc": [-3000, 800, 200]},
            {"t": 6, "loc": [-2500, 600, 9000], "focal": 24} ],
  "orbit": {"center": [0,0,3000], "radius": 2500, "height": 3200, "fromYaw": 200, "toYaw": 250, "steps": 4},
                                                 # instead of keys: a circular move, looking at the center
  "dof": {"aperture": 2.8},                      # optional depth of field, focus follows the lookAt distance
  "temporalSamples": 8,                          # optional: real motion blur / smoother AA (render ~8x slower)
  "warmup": 60,                                  # frames the game runs before recording (streaming glass, clouds)
  "cvars": {"r.ScreenPercentage": 100}
}
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MCP = ROOT / "Tools" / "mcp.py"
FFMPEG = next((Path.home() / "AppData/Local/Microsoft/WinGet/Packages").glob("Gyan.FFmpeg*/*/bin/ffmpeg.exe"))


def expand_orbit(spec):
    o = spec.pop("orbit")
    steps = int(o.get("steps", 4))
    cx, cy, cz = o["center"]
    spec.setdefault("lookAt", o["center"])
    spec["keys"] = []
    for i in range(steps + 1):
        f = i / steps
        yaw = math.radians(o["fromYaw"] + (o["toYaw"] - o["fromYaw"]) * f)
        r = o["radius"] + (o.get("toRadius", o["radius"]) - o["radius"]) * f
        z = o["height"] + (o.get("toHeight", o["height"]) - o["height"]) * f
        spec["keys"].append({"t": spec["seconds"] * f, "loc": [cx + r * math.cos(yaw), cy + r * math.sin(yaw), z]})
    if spec.get("interp", "smart") == "linear":
        print("note: an orbit with linear keys turns in corners; use smart/auto")


def send(spec):
    code = f"SPEC = json.loads({json.dumps(json.dumps(spec))})\n" + (HERE / "ue_film.py").read_text(encoding="utf-8")
    code = "import json\n" + code
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run([sys.executable, "-I", MCP, "py", f.name], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
    finally:
        Path(f.name).unlink()
    out = r.stdout + r.stderr
    try:
        text = json.loads(r.stdout).get("output", out)
    except ValueError:
        text = out
    for line in text.splitlines():
        if "[reels]" in line or "Error" in line or "Traceback" in line or "MCP not reachable" in line:
            print(" ", line[:400])
    if r.returncode or "Traceback" in text or "render started" not in text:
        sys.exit("the editor did not start the render (see above)")


def wait(frames_dir, expected, timeout):
    done = frames_dir / "_done.json"
    start, last = time.time(), -1
    while not done.exists():
        if time.time() - start > timeout:
            sys.exit(f"timed out after {timeout}s (is a dialog open in the editor?)")
        n = len(list(frames_dir.glob("*.png")))
        if n != last:
            print(f"  {n}/{expected} frames", flush=True)
            last = n
        time.sleep(3)
    result = json.loads(done.read_text())
    if not result["success"] or result["frames"] == 0:
        sys.exit(f"MRQ reported a failed render: {result}; check Saved/Logs/WindowCleaning.log")
    return result["frames"]


def main():
    path = Path(sys.argv[1])
    draft = "--draft" in sys.argv
    spec = json.loads((HERE / path if not path.is_absolute() else path).read_text(encoding="utf-8"))
    if "orbit" in spec:
        expand_orbit(spec)
    name, fps = spec["name"], int(spec.get("fps", 60))
    frames_dir = HERE / "out" / "frames" / (name + ("_draft" if draft else ""))
    spec["_frames_dir"] = str(frames_dir)
    if draft:
        w, h = spec.get("size", [1080, 1920])
        spec.update(size=[w // 4, h // 4], temporalSamples=1, spatialSamples=1, warmup=min(spec.get("warmup", 60), 30),
                    _frame_step=6, name=name + "_draft")
    expected = math.ceil(spec["seconds"] * fps / spec.get("_frame_step", 1))
    print(f"filming {name}{' (draft)' if draft else ''}: {expected} frames")
    send(spec)
    n = wait(frames_dir, expected, spec.get("timeout", 120 + expected * 20))

    pngs = sorted(frames_dir.glob("*.png"))
    if draft:
        sheet_dir = HERE / "out" / "draft"
        seqdir = sheet_dir / name
        shutil.rmtree(seqdir, ignore_errors=True)
        seqdir.mkdir(parents=True)
        for i, p in enumerate(pngs):
            shutil.copy(p, seqdir / f"{i:04d}.png")
        cols = min(len(pngs), 8)
        rows = math.ceil(len(pngs) / cols)
        sheet = sheet_dir / f"{name}.png"
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", seqdir / "%04d.png", "-vf",
                        f"tile={cols}x{rows}:padding=4:color=white", "-frames:v", "1", sheet], check=True)
        print(f"contact sheet ({n} frames, one every {6 / fps:.2f}s): {sheet}")
        return

    first = int(pngs[0].stem)
    mp4 = HERE / "out" / f"{name}.mp4"
    mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", str(fps), "-start_number", str(first),
                    "-i", frames_dir / "%05d.png", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], check=True)
    print(f"{mp4}  ({n} frames)")
    if "--keep-frames" not in sys.argv:
        shutil.rmtree(frames_dir)


if __name__ == "__main__":
    main()
