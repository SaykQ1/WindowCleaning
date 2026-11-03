"""Run build scripts in the editor through the MCP fallback and print a filtered summary.
Usage: python -I Tools/run_build.py 03_panel 05_character ...   (names without .py, from Tools/build)"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = ("False", "clouds ok", "rooms", "baked", "traffic", "vars", "compiled", "toon", "collision", "nyc", "tiles", "imported", "remaining", "distant", "ERR", "WARN Conn", "final", "rpc flags", "mesh", "material", "diag", "city blocks", "level saved", "migrated", "created", "Error", "Traceback")

for name in sys.argv[1:]:
    print(f"=== {name}")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(f'exec(open(r"{ROOT}/Tools/build/{name}.py", encoding="utf-8").read())\n')
        tmp = f.name
    try:
        out = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "Tools", "mcp.py"), "py", tmp],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600).stdout
    except subprocess.TimeoutExpired:
        print("  TIMEOUT (check the editor for a modal dialog)")
        break
    finally:
        os.unlink(tmp)
    try:
        d = json.loads(out)
    except ValueError:
        print("  RAW", out[:1500])
        break
    lines = [l[:300] for l in d.get("output", "").splitlines() if any(k in l for k in KEYS)]
    print("\n".join(lines[-15:]))
    err = d.get("error") or d.get("error_message")
    if err:
        print("  ERROR", err[:1500])
        break
