# Lists the signed-in Fab library and finds the UI pack (writes results to Saved/claude_out.txt)
import unreal, json, os
out = []
FS = unreal.FabService
def log(*a):
    out.append(" ".join(str(x) for x in a))
try:
    log("AUTH", FS.auth_status())
    import inspect
    log("METHODS", [m for m in dir(FS) if not m.startswith("_")])
    try:
        r = FS.list_library(refresh=True)
    except TypeError as e:
        log("list_library sig err", e)
        r = FS.list_library()
    log("LIB", str(r)[:6000])
except Exception as e:
    import traceback; log("ERR", traceback.format_exc())
p = os.path.join(unreal.Paths.project_saved_dir(), "claude_out.txt")
open(p, "w", encoding="utf-8").write("\n".join(out))
print("WCLOG wrote", p)
