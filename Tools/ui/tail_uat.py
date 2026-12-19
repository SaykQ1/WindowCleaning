import os, glob, time
root = os.path.expandvars(r"%APPDATA%\Unreal Engine\AutomationTool\Logs")
out = []
for d in glob.glob(root + r"\*"):
    for f in glob.glob(d + r"\*.txt"):
        out.append((os.path.getmtime(f), f))
out.sort()
lines = []
for mt, f in out[-4:]:
    lines.append(f"==== {f} {time.ctime(mt)} {os.path.getsize(f)}")
    try:
        data = open(f, encoding="utf-8", errors="replace").read().splitlines()
        keep = [l for l in data if any(k in l for k in ("Error", "error", "stall", "Stall", "Remain", "Waiting", "shaders", "BUILD", "ExitCode", "Warning: "))]
        lines += keep[-40:] + ["-- tail --"] + data[-25:]
    except Exception as e:
        lines.append(str(e))
open(r"C:/WC/Saved/claude_out.txt", "w", encoding="utf-8").write("\n".join(lines))
